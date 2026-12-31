import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, cleanup } from '@testing-library/react'

vi.mock('../../hooks/useApi', () => ({ useApi: vi.fn(), apiPost: vi.fn(), authFetch: vi.fn() }))
vi.mock('../../contexts/DataContext', () => ({ usePortfolioData: vi.fn() }))
vi.mock('../../hooks/useScrollLock', () => ({ default: () => {} }))
vi.mock('../TradingViewMiniChart', () => ({ default: () => null }))

import { useApi, authFetch } from '../../hooks/useApi'
import { usePortfolioData } from '../../contexts/DataContext'
import ConfirmDividendModal from '../ConfirmDividendModal'
import FundamentalCharts from '../FundamentalCharts'
import RollingDrawdownCard from '../RollingDrawdownCard'
import SmartMoneyDetailModal from '../SmartMoneyDetailModal'

beforeEach(() => {
  vi.resetAllMocks()
  useApi.mockReturnValue({ data: null, loading: false, error: null, refetch: vi.fn() })
  usePortfolioData.mockReturnValue({ data: { positions: [] } })
})
afterEach(cleanup)

describe('FundamentalCharts', () => {
  it('zeigt die Dividendenrendite so, wie yfinance sie liefert: in Prozent', () => {
    useApi.mockReturnValue({ data: { dividendYield: 0.32 }, loading: false, error: null })
    render(<FundamentalCharts ticker="AAPL" />)

    expect(screen.getByText('0.32%')).toBeTruthy()
  })
})

describe('SmartMoneyDetailModal', () => {
  it('nennt die Fonds eines 13F-Signals beim Namen', async () => {
    const funds = ['Fonds A', 'Fonds B'].map((fund) => ({ fund, action: 'added', filing_date: '2026-11-14' }))
    authFetch.mockResolvedValue({
      ok: true,
      json: async () => ({ ticker: 'AAPL', score: 40, signals: { superinvestor_13f_single: { funds } } }),
    })
    const { container } = render(<SmartMoneyDetailModal ticker="AAPL" onClose={() => {}} />)

    expect(await screen.findByText('Fonds A, Fonds B')).toBeTruthy()
    expect(container.textContent).not.toContain('[object Object]')
  })
})

describe('RollingDrawdownCard', () => {
  it('lädt die volle Tagesreihe, damit der Tiefpunkt zur Kennzahl Max Drawdown passt', () => {
    render(<RollingDrawdownCard />)

    const query = new URLSearchParams(useApi.mock.calls[0][0].split('?')[1])
    expect(query.get('raw')).toBe('true')
    expect(query.get('liquid')).toBe('true')
  })
})

describe('ConfirmDividendModal', () => {
  const pending = {
    id: 'pd1', ticker: 'ABC', position_name: 'ABC', ex_date: '2026-10-01', currency: 'USD',
    shares_at_ex_date: 10, dividend_per_share: 3, expected_gross_chf: 30,
  }

  it.each([[true, 1], [false, 0]])('weist einen geschätzten Steuersatz aus (%s)', (estimated, count) => {
    render(
      <ConfirmDividendModal
        pendingDividend={{ ...pending, withholding_estimated: estimated }}
        withholdingResolved={0.15} onClose={() => {}} onSuccess={() => {}}
      />
    )

    expect(document.getElementById('confirm-div-wh').value).toBe('15')
    expect(screen.queryAllByText(/^Geschätzt\./)).toHaveLength(count)
  })
})
