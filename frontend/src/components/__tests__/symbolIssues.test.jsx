import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'

const toast = vi.fn()
vi.mock('../../hooks/useApi', () => ({
  useApi: vi.fn(), apiPut: vi.fn(), apiPost: vi.fn(), apiPostFormData: vi.fn(), authFetch: vi.fn(),
}))
vi.mock('../Toast', () => ({ useToast: () => toast }))
vi.mock('../StopLossWizard', () => ({ default: () => null }))

import { useApi, apiPut, apiPost, apiPostFormData, authFetch } from '../../hooks/useApi'
import SymbolIssuesCard from '../SymbolIssuesCard'
import ImportWizard from '../ImportWizard'

const ISSUE = {
  position_id: 'p1', ticker: 'ABC.L', name: 'Welt-ETF', symbol: 'ABC.L', isin: 'IE00TEST0001',
  currency: 'CHF', reason: 'currency_mismatch', listing_currency: 'GBP',
}
const OFFER = { symbol: 'ABC.SW', name: 'Welt-ETF', currency: 'CHF', same_security: true }
const json = (body) => ({ ok: true, json: async () => body })

beforeEach(() => {
  vi.clearAllMocks()
  authFetch.mockImplementation(async (url) => json(url.includes('/alternatives') ? { alternatives: [OFFER] } : { buckets: [] }))
})

describe('SymbolIssuesCard', () => {
  it('bleibt ohne Befund unsichtbar', () => {
    useApi.mockReturnValue({ data: { issues: [] } })
    const { container } = render(<SymbolIssuesCard />)
    expect(container.innerHTML).toBe('')
  })

  it('sucht erst auf Klick und nur in der Währung der Position', async () => {
    useApi.mockReturnValue({ data: { issues: [ISSUE] } })
    const onChanged = vi.fn()
    apiPut.mockResolvedValue({})
    render(<SymbolIssuesCard onChanged={onChanged} onEditPrice={vi.fn()} />)
    expect(screen.getByText(/in GBP, die Position in CHF/)).toBeTruthy()
    expect(authFetch).not.toHaveBeenCalled()

    fireEvent.click(screen.getByRole('button', { name: 'Vorschläge anzeigen' }))
    fireEvent.click(await screen.findByRole('button', { name: /ABC\.SW/ }))

    expect(authFetch.mock.calls[0][0]).toBe('/api/stock/ABC.L/alternatives?isin=IE00TEST0001&currency=CHF&name=Welt-ETF')
    await waitFor(() => expect(onChanged).toHaveBeenCalledTimes(1))
    expect(apiPut).toHaveBeenCalledWith('/portfolio/positions/p1', { yfinance_ticker: 'ABC.SW' })
    expect(screen.queryByText('Welt-ETF')).toBeNull()
  })

  it('lässt den Hinweis stehen, wenn das Speichern scheitert', async () => {
    useApi.mockReturnValue({ data: { issues: [ISSUE] } })
    apiPut.mockRejectedValue(new Error('kaputt'))
    render(<SymbolIssuesCard onChanged={vi.fn()} onEditPrice={vi.fn()} />)
    fireEvent.click(screen.getByRole('button', { name: 'Vorschläge anzeigen' }))
    fireEvent.click(await screen.findByRole('button', { name: /ABC\.SW/ }))
    await waitFor(() => expect(toast).toHaveBeenCalledWith('kaputt', 'error'))
    expect(screen.getByText('1 Position ohne passenden Kurs')).toBeTruthy()
  })

  it('führt zum Kurs von Hand, auch wenn nichts gefunden wird', async () => {
    useApi.mockReturnValue({ data: { issues: [{ ...ISSUE, reason: 'no_price', listing_currency: null }] } })
    authFetch.mockResolvedValue(json({ alternatives: [] }))
    const onEditPrice = vi.fn()
    render(<SymbolIssuesCard onEditPrice={onEditPrice} />)
    fireEvent.click(screen.getByRole('button', { name: 'Vorschläge anzeigen' }))
    expect(await screen.findByText('Kein anderer Handelsplatz mit aktuellem Kurs in CHF gefunden.')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Kurs selbst pflegen' }))
    expect(onEditPrice).toHaveBeenCalledWith('p1')
  })
})

describe('Symbolprüfung in der Import-Vorschau', () => {
  const position = (key, isin, ticker) => ({
    key, isin, ticker, yfinance_ticker: ticker, name: ticker, currency: 'CHF', suggested_type: 'etf',
  })
  const txn = (isin, ticker, assetType = 'etf') => ({
    date: '2026-01-05', type: 'buy', ticker, isin, name: ticker, shares: 1, price_per_share: 10, currency: 'CHF',
    fx_rate_to_chf: 1, fees_chf: 0, taxes_chf: 0, total_chf: 10, suggested_asset_type: assetType, confidence: 1,
    is_new_position: true,
  })

  const PREVIEW = {
    transactions: [txn('IE00TEST0001', 'ABC.L'), txn(null, 'XYZ')],
    new_positions: [position('IE00TEST0001', 'IE00TEST0001', 'ABC.L'), position('XYZ', null, 'XYZ')],
  }

  async function openPreview(resolve, preview = PREVIEW) {
    apiPostFormData.mockImplementation(async (url) => (url === '/import/analyze'
      ? { detected_broker: 'swissquote' }
      : { source_type: 'csv', total_rows: 2, warnings: [], ...preview }))
    apiPost.mockImplementation(async (url) => (url === '/import/resolve-symbols'
      ? resolve()
      : { created_transactions: 2, created_positions: 2 }))
    const { container } = render(<ImportWizard onClose={vi.fn()} onSuccess={vi.fn()} />)
    fireEvent.change(container.querySelector('input[type="file"]'), {
      target: { files: [new File(['a;b'], 'export.csv', { type: 'text/csv' })] },
    })
    await screen.findByText(/Neue Positionen werden erstellt/)
  }

  const rowTickers = () => screen.getAllByLabelText('Ticker').map((input) => input.value)

  async function confirmedPositions() {
    fireEvent.click(screen.getByRole('button', { name: /Transaktionen importieren/ }))
    await waitFor(() => expect(apiPost.mock.calls.some(([url]) => url === '/import/confirm')).toBe(true))
    const [, body] = apiPost.mock.calls.find(([url]) => url === '/import/confirm')
    return body.new_positions
  }

  const confirmed = async () => (await confirmedPositions()).map((np) => [np.ticker, np.yfinance_ticker])

  it('übernimmt den Treffer zur ISIN und die Wahl des Nutzers', async () => {
    await openPreview(async () => [
      { key: 'IE00TEST0001', status: 'replaced', symbol: 'ABC.SW', currency: 'CHF', alternatives: [] },
      { key: 'XYZ', status: 'no_price', symbol: 'XYZ', currency: null, alternatives: [{ ...OFFER, symbol: 'XYZ.SW', same_security: false }] },
    ])
    expect(await screen.findByText(/ABC\.L → ABC\.SW/)).toBeTruthy()
    // Die Tabelle zeigt dasselbe Symbol wie die Liste der neuen Positionen.
    expect(rowTickers()).toEqual(['ABC.SW', 'XYZ'])
    fireEvent.click(screen.getByRole('button', { name: /XYZ\.SW/ }))
    expect(screen.queryByText(/keinen aktuellen Kurs/)).toBeNull()
    // Ohne ISIN hält der Ticker die Verbindung zur Buchung, darum bleibt er.
    expect(rowTickers()).toEqual(['ABC.SW', 'XYZ'])
    expect(await confirmed()).toEqual([['ABC.SW', 'ABC.SW'], ['XYZ', 'XYZ.SW']])
  })

  it('nimmt den Typ aus der eigenen Buchung, auch wenn zwei Positionen denselben Ticker tragen', async () => {
    await openPreview(
      async () => [{ key: 'IE00TEST0001', status: 'replaced', symbol: 'XYZ.SW', currency: 'CHF', alternatives: [] }],
      {
        transactions: [txn('IE00TEST0001', 'ABC.L', 'etf'), txn(null, 'XYZ.SW', 'stock')],
        new_positions: [
          position('IE00TEST0001', 'IE00TEST0001', 'ABC.L'),
          { ...position('XYZ.SW', null, 'XYZ.SW'), suggested_type: 'stock' },
        ],
      },
    )
    expect(await screen.findByText(/ABC\.L → XYZ\.SW/)).toBeTruthy()
    expect((await confirmedPositions()).map((np) => [np.key, np.suggested_type]))
      .toEqual([['IE00TEST0001', 'etf'], ['XYZ.SW', 'stock']])
  })

  it('importiert auch, wenn die Prüfung ausfällt', async () => {
    await openPreview(async () => { throw new Error('down') })
    expect(await screen.findByText(/2 Titel konnten nicht geprüft werden/)).toBeTruthy()
    expect(await confirmed()).toEqual([['ABC.L', 'ABC.L'], ['XYZ', 'XYZ']])
  })
})
