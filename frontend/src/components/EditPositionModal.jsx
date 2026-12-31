import { useState, useEffect, useMemo } from 'react'
import { X, Check, Loader2, FlaskConical, Search } from 'lucide-react'
import useEscClose from '../hooks/useEscClose'
import useScrollLock from '../hooks/useScrollLock'
import useFocusTrap from '../hooks/useFocusTrap'
import { apiPut, apiDelete, authFetch } from '../hooks/useApi'
import BucketChangeConfirmModal from './BucketChangeConfirmModal'
import { formatCHF, formatNumber } from '../lib/format'
import { INDUSTRY_TO_SECTOR, FINVIZ_SECTORS, SECTORS_WITH_INDUSTRIES, MULTI_SECTOR_INDUSTRIES } from '../lib/sectorMapping'
import backdropClose from '../lib/backdropClose'

const TABS = [
  { key: 'stammdaten', label: 'Stammdaten' },
  { key: 'kursdaten', label: 'Kursdaten' },
  { key: 'historie', label: 'Transaktionen' },
]

const ASSET_TYPES = ['stock', 'etf', 'bond', 'crypto', 'commodity', 'cash', 'pension', 'real_estate']
const PRICING_MODES = ['auto', 'manual']
const PRICE_SOURCES = ['yahoo', 'coingecko', 'gold_org', 'manual']

// Spiegelt die Backend-Heuristik (_looks_like_market_symbol): sieht der Ticker wie
// ein Boersen-Symbol aus? Echtes Cash traegt CASH_/PENSION_/VIAC-Platzhalter.
function looksLikeMarketSymbol(ticker) {
  if (!ticker) return false
  const t = ticker.trim().toUpperCase()
  if (t.includes('_') || /^(CASH|PENSION|VIAC|VORSORGE)/.test(t)) return false
  if (t.length === 3 && /^[A-Z]{3}$/.test(t)) return false
  return /^[A-Z][A-Z0-9.\-]{1,11}$/.test(t)
}

export default function EditPositionModal({ position, initialTab = 'stammdaten', onClose, onSaved }) {
  useScrollLock(true)
  const [tab, setTab] = useState(initialTab)
  const [form, setForm] = useState({})
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)
  const [testResult, setTestResult] = useState(null)
  const [testLoading, setTestLoading] = useState(false)
  const [history, setHistory] = useState(null)
  const [historyLoading, setHistoryLoading] = useState(false)
  const [sectorWeights, setSectorWeights] = useState(() =>
    FINVIZ_SECTORS.map((s) => ({ sector: s, weight_pct: 0 }))
  )
  const [buckets, setBuckets] = useState([])
  const [bucketSwitchTarget, setBucketSwitchTarget] = useState(null) // pending bucket-id awaiting confirm

  const isMultiSector = MULTI_SECTOR_INDUSTRIES.includes(form.industry)

  useEffect(() => {
    if (position) {
      setForm({
        ticker: position.ticker || '',
        name: position.name || '',
        type: position.type || 'stock',
        sector: position.sector || '',
        industry: position.industry || '',
        currency: position.currency || 'CHF',
        isin: position.isin || '',
        notes: position.notes || '',
        pricing_mode: position.pricing_mode || 'auto',
        price_source: position.price_source || 'yahoo',
        yfinance_ticker: position.yfinance_ticker || '',
        coingecko_id: position.coingecko_id || '',
        gold_org: position.gold_org || false,
        current_price: position.current_price ?? '',
        shares: position.shares ?? 0,
        cost_basis_chf: position.cost_basis_chf ?? 0,
        count_as_cash: position.count_as_cash || false,
        bank_name: position.bank_name || '',
        iban: position.iban || '',
      })
    }
  }, [position])

  // Load active buckets (for bucket-switcher dropdown)
  useEffect(() => {
    let cancelled = false
    async function load() {
      try {
        const res = await authFetch('/api/portfolio/buckets')
        if (!res.ok) return
        const data = await res.json()
        if (cancelled) return
        const eligible = (data.buckets || []).filter((b) => !b.deleted_at)
        setBuckets(eligible)
      } catch {
        // ignore
      }
    }
    load()
    return () => {
      cancelled = true
    }
  }, [])

  // Load existing ETF sector weights
  useEffect(() => {
    if (!position?.ticker) return
    authFetch(`/api/etf-sectors/${encodeURIComponent(position.ticker)}`)
      .then((r) => r.ok ? r.json() : null)
      .then((data) => {
        if (data?.sectors?.length) {
          const map = {}
          for (const s of data.sectors) map[s.sector] = s.weight_pct
          setSectorWeights(FINVIZ_SECTORS.map((s) => ({ sector: s, weight_pct: map[s] || 0 })))
        }
      })
      .catch(() => {})
  }, [position?.ticker])

  useEffect(() => {
    if (tab === 'historie' && position && !history) {
      setHistoryLoading(true)
      authFetch(`/api/portfolio/positions/${position.id}/history`)
        .then((r) => r.json())
        .then(setHistory)
        .catch(() => setHistory([]))
        .finally(() => setHistoryLoading(false))
    }
  }, [tab, position, history])

  useEscClose(onClose)

  if (!position) return null

  const isCash = position.type === 'cash'
  const isPension = position.type === 'pension'
  const isSimpleType = isCash || isPension

  const set = (key, val) => setForm((f) => ({ ...f, [key]: val }))

  const sectorTotal = sectorWeights.reduce((s, w) => s + w.weight_pct, 0)
  const sectorAllEmpty = sectorWeights.every((w) => w.weight_pct === 0)
  const sectorValid = sectorAllEmpty || (sectorTotal >= 99.9 && sectorTotal <= 100.1)

  const handleSave = async () => {
    if (isMultiSector && !sectorValid) return
    setSaving(true)
    setError(null)
    try {
      const payload = {}
      for (const [k, v] of Object.entries(form)) {
        if (v === '') {
          payload[k] = null
        } else {
          payload[k] = v
        }
      }
      if (payload.shares != null) payload.shares = Number(payload.shares)
      if (payload.cost_basis_chf != null) payload.cost_basis_chf = Number(payload.cost_basis_chf)
      if (payload.current_price != null) payload.current_price = Number(payload.current_price)
      // Eine CoinGecko-ID gilt nur beim Typ Krypto; das Backend lehnt sie sonst
      // mit 422 ab (K019). Das Feld ist bei anderen Typen ausgeblendet.
      if (form.type !== 'crypto') payload.coingecko_id = null
      // For cash/pension: sync current_price with cost_basis (manual pricing)
      if (isSimpleType) {
        payload.current_price = Number(payload.cost_basis_chf) || 0
        payload.bank_name = payload.bank_name || null
        payload.iban = payload.iban || null
      }

      await apiPut(`/portfolio/positions/${position.id}`, payload)

      // Save or delete ETF sector weights for Multi-Sector positions
      if (isMultiSector) {
        if (sectorAllEmpty) {
          await apiDelete(`/etf-sectors/${encodeURIComponent(form.ticker)}`)
        } else {
          await apiPut(`/etf-sectors/${encodeURIComponent(form.ticker)}`, {
            sectors: sectorWeights.filter((w) => w.weight_pct > 0),
          })
        }
      }

      onSaved()
      onClose()
    } catch (e) {
      setError(e.message)
    } finally {
      setSaving(false)
    }
  }

  // Boersengehandelte Anleihen-Fonds gehoeren in die Klasse "Anleihen" — live
  // bepreist, aber ausserhalb der Cash-Quote (count_as_cash bleibt ETF-exklusiv).
  const handleMigrateToBond = async () => {
    setSaving(true)
    setError(null)
    try {
      // Ohne pricing_mode: Die Position bleibt 'manual'. Sie hat keine
      // Kauf-Buchung, und im Modus 'auto' setzte «Neu berechnen» ihren Bestand
      // auf 0. Den Kurs lädt der Worker trotzdem, solange die Preisquelle nicht
      // 'manual' ist; das Backend stellt das beim Typwechsel sicher.
      await apiPut(`/portfolio/positions/${position.id}`, { type: 'bond', count_as_cash: false })
      onSaved()
      onClose()
    } catch (e) {
      setError(e.message)
    } finally {
      setSaving(false)
    }
  }

  const handleTestPrice = async () => {
    const ticker = form.yfinance_ticker || form.ticker
    if (!ticker) return
    setTestLoading(true)
    setTestResult(null)
    try {
      const res = await authFetch(`/api/portfolio/positions/${position.id}/test-price?yfinance_ticker=${encodeURIComponent(ticker)}`)
      const data = await res.json()
      setTestResult(data)
    } catch {
      setTestResult({ ok: false, error: 'Netzwerkfehler' })
    } finally {
      setTestLoading(false)
    }
  }

  return (
    <div className="fixed inset-0 z-[80] flex items-center justify-center bg-[#04070c]/[0.72] backdrop-blur-sm p-4" {...backdropClose(onClose)}>
      <div
        ref={useFocusTrap(true)}
        role="dialog"
        aria-modal="true"
        aria-label={position.name}
        className="bg-modal border border-border-hover rounded-[14px] shadow-2xl w-full max-w-2xl max-h-[85vh] flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-border-2">
          <div className="min-w-0">
            <h2 className="text-sm font-semibold text-text-primary truncate">
              {isSimpleType ? (isCash ? 'Konto bearbeiten' : 'Vorsorge bearbeiten') : position.name}
            </h2>
            {!isSimpleType && <span className="block text-xs text-text-muted font-mono truncate">{position.ticker}</span>}
          </div>
          <button
            onClick={onClose}
            className="w-9 h-9 md:w-[30px] md:h-[30px] ml-3 rounded-lg bg-border-row border border-border-hover flex items-center justify-center text-text-muted hover:text-text-primary transition-colors shrink-0"
            aria-label="Schliessen"
          >
            <X size={16} />
          </button>
        </div>

        {/* Tabs — hidden for cash/pension */}
        {!isSimpleType && (
          <div className="flex border-b border-border-2 px-2 md:px-5 overflow-x-auto">
            {TABS.map((t) => (
              <button
                key={t.key}
                onClick={() => setTab(t.key)}
                className={`px-3 md:px-4 py-3 whitespace-nowrap text-sm font-medium transition-colors border-b-2 -mb-px ${
                  tab === t.key
                    ? 'border-primary text-primary'
                    : 'border-transparent text-text-muted hover:text-text-primary'
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>
        )}

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-4 md:p-6">
          {isSimpleType ? (
            <div className="space-y-4">
              {isCash && looksLikeMarketSymbol(form.ticker) && (
                <div className="rounded-lg border border-warning/30 bg-warning/10 px-3 py-2.5 text-xs text-warning space-y-2">
                  <p>
                    Diese Position trägt einen handelbaren Ticker (<span className="font-mono">{form.ticker}</span>) und wird als
                    Cash-Konto <strong>nicht live bepreist</strong> — ihr CHF-Wert kann dadurch falsch umgerechnet werden.
                    Börsengehandelte Anleihen-Fonds gehören in die Klasse <strong>Anleihen</strong>: live bepreist und
                    ausserhalb der Cash-Quote. Ein reiner Geldmarktfonds bleibt ein ETF mit „Als Cash zählen".
                  </p>
                  <button
                    type="button"
                    onClick={handleMigrateToBond}
                    disabled={saving}
                    className="px-3 py-1.5 rounded-lg bg-warning/20 border border-warning/40 text-warning font-medium hover:bg-warning/30 transition-colors disabled:opacity-50"
                  >
                    Als Anleihe führen (live bepreisen)
                  </button>
                </div>
              )}
              <Field id="edit-name" label={isCash ? 'Kontoname' : 'Name'}>
                <input id="edit-name" className={inputClass} value={form.name} onChange={(e) => set('name', e.target.value)} />
              </Field>
              {isCash && (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <Field id="edit-bank" label="Bank">
                    <input id="edit-bank" className={inputClass} value={form.bank_name} onChange={(e) => set('bank_name', e.target.value)} placeholder="z.B. St. Galler KB" />
                  </Field>
                  <Field id="edit-iban" label="IBAN">
                    <input id="edit-iban" className={inputClass} value={form.iban ? form.iban.replace(/(.{4})(?=.)/g, '$1 ') : ''} onChange={(e) => set('iban', e.target.value.replace(/\s/g, ''))} placeholder="CH00 0000 0000 0000 0" />
                  </Field>
                </div>
              )}
              {isPension && (
                <Field id="edit-provider" label="Anbieter">
                  <input id="edit-provider" className={inputClass} value={form.bank_name} onChange={(e) => set('bank_name', e.target.value)} placeholder="z.B. VIAC, frankly, Swissquote" />
                </Field>
              )}
              <div className="grid grid-cols-2 gap-4">
                <Field id="edit-currency" label="Währung">
                  <select id="edit-currency" className={selectClass} value={form.currency} onChange={(e) => set('currency', e.target.value)}>
                    {['CHF','USD','EUR','CAD','GBP','JPY'].map((c) => <option key={c} value={c}>{c}</option>)}
                  </select>
                </Field>
                <Field id="edit-balance" label={`Kontosaldo ${form.currency || 'CHF'}`}>
                  <input id="edit-balance" type="number" step="any" className={inputClass} value={form.cost_basis_chf} onChange={(e) => set('cost_basis_chf', e.target.value)} />
                </Field>
              </div>
              {!isPension && (
                <Field id="edit-notes" label="Notizen">
                  <textarea id="edit-notes" className={inputClass + ' h-16 resize-none'} value={form.notes} onChange={(e) => set('notes', e.target.value)} />
                </Field>
              )}
            </div>
          ) : (
            <>
              {tab === 'stammdaten' && (
                <StammdatenTab
                  form={form}
                  set={set}
                  isMultiSector={isMultiSector}
                  sectorWeights={sectorWeights}
                  setSectorWeights={setSectorWeights}
                  sectorTotal={sectorTotal}
                  sectorAllEmpty={sectorAllEmpty}
                  buckets={buckets}
                  position={position}
                  onRequestBucketSwitch={setBucketSwitchTarget}
                  onMigrateToBond={handleMigrateToBond}
                  saving={saving}
                />
              )}
              {tab === 'kursdaten' && (
                <KursdatenTab
                  form={form}
                  set={set}
                  onTestPrice={handleTestPrice}
                  testResult={testResult}
                  testLoading={testLoading}
                />
              )}
              {tab === 'historie' && <HistorieTab history={history} loading={historyLoading} />}
            </>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between max-md:flex-col max-md:items-stretch gap-3 px-5 py-4 border-t border-border-2">
          <div className="max-md:empty:hidden">
            {error && <span role="alert" className="text-danger text-sm">{error}</span>}
          </div>
          <div className="flex gap-3 max-md:[&>button]:flex-1 max-md:[&>button]:justify-center">
            <button
              onClick={onClose}
              className="px-4 py-2 max-md:min-h-[40px] text-sm rounded-lg bg-surface border border-border text-text-secondary hover:border-border-hover transition-colors"
            >
              Abbrechen
            </button>
            <button
              onClick={handleSave}
              disabled={saving || (isMultiSector && !sectorValid)}
              className="px-4 py-2 max-md:min-h-[40px] text-sm rounded-lg bg-primary-btn border border-primary-btn-border text-white font-semibold hover:bg-primary-btn-border transition-colors disabled:opacity-50 flex items-center gap-2"
            >
              {saving ? <Loader2 size={14} className="animate-spin" /> : <Check size={14} />}
              Speichern
            </button>
          </div>
        </div>
      </div>
      {bucketSwitchTarget && (
        <BucketChangeConfirmModal
          positionId={position.id}
          ticker={position.ticker}
          targetBucketId={bucketSwitchTarget}
          onClose={() => setBucketSwitchTarget(null)}
          onConfirmed={() => {
            setBucketSwitchTarget(null)
            onSaved()
            onClose()
          }}
        />
      )}
    </div>
  )
}

function Field({ id, label, children, className = '' }) {
  return (
    <div className={className}>
      <label htmlFor={id} className="block text-xs font-medium text-text-secondary mb-1.5">{label}</label>
      {children}
    </div>
  )
}

const inputClass = 'w-full bg-surface border border-border rounded-lg px-3 py-2 text-sm text-text-primary focus:outline-none focus:border-primary focus:ring-1 focus:ring-primary/30 transition-colors'
const selectClass = inputClass

function IndustryDropdown({ value, onChange, legacySector }) {
  const [open, setOpen] = useState(false)
  const [search, setSearch] = useState('')

  const derivedSector = value ? INDUSTRY_TO_SECTOR[value] : null

  const filtered = useMemo(() => {
    if (!search) return SECTORS_WITH_INDUSTRIES
    const q = search.toLowerCase()
    const result = {}
    for (const [sector, industries] of Object.entries(SECTORS_WITH_INDUSTRIES)) {
      const matches = industries.filter((ind) =>
        ind.toLowerCase().includes(q) || sector.toLowerCase().includes(q)
      )
      if (matches.length > 0) result[sector] = matches
    }
    return result
  }, [search])

  const handleSelect = (industry) => {
    onChange(industry)
    setOpen(false)
    setSearch('')
  }

  const handleClear = () => {
    onChange('')
    setOpen(false)
    setSearch('')
  }

  return (
    <div className="relative">
      <button
        type="button"
        aria-expanded={open}
        aria-haspopup="listbox"
        onClick={() => setOpen(!open)}
        className={`${inputClass} text-left flex items-center justify-between`}
      >
        <span className={value ? 'text-text-primary' : 'text-text-muted'}>
          {value || 'Branche wählen...'}
        </span>
        <Search size={14} className="text-text-muted shrink-0" />
      </button>

      {derivedSector && (
        <div className="mt-1.5 flex items-center gap-1.5">
          <span className="text-[11px] text-text-muted">Sektor:</span>
          <span className="text-[11px] font-medium text-primary bg-primary/10 px-2 py-0.5 rounded">{derivedSector}</span>
        </div>
      )}
      {!value && legacySector && (
        <div className="mt-1.5 flex items-center gap-1.5">
          <span className="text-[11px] text-warning">Bisheriger Sektor: {legacySector} — bitte Branche zuweisen</span>
        </div>
      )}

      {open && (
        <div role="listbox" aria-label="Branchen" className="absolute z-50 mt-1 w-full bg-modal border border-border-hover rounded-lg shadow-xl max-h-64 flex flex-col">
          <div className="p-2 border-b border-border-2">
            <input
              autoFocus
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Suchen..."
              aria-label="Branche suchen"
              className="w-full bg-surface border border-border rounded px-2.5 py-1.5 text-xs text-text-primary focus:outline-none focus:border-primary focus:ring-1 focus:ring-primary/30"
            />
          </div>
          <div className="overflow-y-auto flex-1">
            {value && (
              <button
                onClick={handleClear}
                className="w-full text-left px-3 py-1.5 max-md:py-2.5 text-xs text-text-secondary hover:bg-hover italic"
              >
                — Keine Branche —
              </button>
            )}
            {Object.entries(filtered).map(([sector, industries]) => (
              <div key={sector}>
                <div className="px-3 py-1 text-[10px] font-bold text-text-muted uppercase tracking-wider bg-table-head sticky top-0">
                  {sector}
                </div>
                {industries.map((ind) => (
                  <button
                    key={ind}
                    role="option"
                    aria-selected={ind === value}
                    onClick={() => handleSelect(ind)}
                    className={`w-full text-left px-3 py-1.5 max-md:py-2.5 text-xs hover:bg-hover transition-colors ${
                      ind === value ? 'text-primary font-medium bg-primary/5' : 'text-text-secondary'
                    }`}
                  >
                    {ind}
                  </button>
                ))}
              </div>
            ))}
            {Object.keys(filtered).length === 0 && (
              <div className="px-3 py-4 text-xs text-text-secondary text-center">Keine Treffer</div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

function StammdatenTab({ form, set, isMultiSector, sectorWeights, setSectorWeights, sectorTotal, sectorAllEmpty, buckets = [], position, onRequestBucketSwitch, onMigrateToBond, saving }) {
  const handleWeightChange = (index, val) => {
    const num = val === '' ? 0 : parseFloat(val)
    if (isNaN(num) || num < 0 || num > 100) return
    setSectorWeights((prev) => {
      const next = [...prev]
      next[index] = { ...next[index], weight_pct: num }
      return next
    })
  }

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
      <Field id="edit-ticker" label="Ticker">
        <input id="edit-ticker" className={inputClass} value={form.ticker} onChange={(e) => set('ticker', e.target.value)} />
      </Field>
      <Field id="edit-pos-name" label="Name">
        <input id="edit-pos-name" className={inputClass} value={form.name} onChange={(e) => set('name', e.target.value)} />
      </Field>
      <Field id="edit-type" label="Typ">
        <select
          id="edit-type"
          className={selectClass}
          value={form.type}
          onChange={(e) => {
            const next = e.target.value
            set('type', next)
            // count_as_cash ist ETF-exklusiv; ohne das Zuruecksetzen bliebe ein
            // aktives Flag unsichtbar im Formular-State und wuerde mitgespeichert.
            if (next !== 'etf') set('count_as_cash', false)
            // Die CoinGecko-ID bleibt im Formular-State: handleSave sendet sie
            // nur beim Typ Krypto. So kehrt sie zurück, wenn der Typ nur
            // versehentlich verstellt und wieder zurückgestellt wurde.
          }}
        >
          {ASSET_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
        </select>
      </Field>
      <Field label="Branche">
        <IndustryDropdown
          value={form.industry || ''}
          legacySector={!form.industry && form.sector ? form.sector : null}
          onChange={(val) => {
            set('industry', val)
            if (val && INDUSTRY_TO_SECTOR[val]) {
              set('sector', INDUSTRY_TO_SECTOR[val])
            } else if (!val) {
              set('sector', '')
            }
          }}
        />
      </Field>
      {isMultiSector && (
        <Field label="Sektorverteilung" className="sm:col-span-2">
          <div className="flex items-center justify-between mb-2">
            <span className={`text-xs font-bold tabular-nums ${
              sectorAllEmpty ? 'text-text-muted' : (sectorTotal >= 99.9 && sectorTotal <= 100.1) ? 'text-success' : 'text-danger'
            }`}>
              Total: {sectorTotal.toFixed(1)}%
            </span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-6 gap-y-1.5">
            {sectorWeights.map((w, i) => (
              <div key={w.sector} className="flex items-center gap-2">
                <span className="text-xs text-text-secondary w-36 shrink-0 truncate">{w.sector}</span>
                <input
                  type="number"
                  step="0.1"
                  min="0"
                  max="100"
                  aria-label={`${w.sector} Gewichtung`}
                  value={w.weight_pct || ''}
                  onChange={(e) => handleWeightChange(i, e.target.value)}
                  placeholder={'—'}
                  className="w-16 px-2 py-1 max-md:py-2 text-xs text-right bg-surface border border-border rounded text-text-primary tabular-nums focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary/30"
                />
                <span className="text-xs text-text-secondary">%</span>
              </div>
            ))}
          </div>
          <p className="text-[11px] text-text-muted mt-2">Verteilung vom ETF-Anbieter übernehmen (z.B. iShares, Vanguard)</p>
        </Field>
      )}
      <Field id="edit-pos-currency" label="Währung">
        <select id="edit-pos-currency" className={selectClass} value={form.currency} onChange={(e) => set('currency', e.target.value)}>
          {['CHF','USD','EUR','CAD','GBP','JPY'].map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
        {form.currency === 'CAD' && lacksExchangeSuffix(form.ticker) && (
          <p className="mt-1.5 text-[11px] text-warning">
            Kanadische Aktien handeln oft an der TSX. Meinst du {form.ticker}.TO?
          </p>
        )}
        {form.currency === 'GBP' && lacksExchangeSuffix(form.ticker) && (
          <p className="mt-1.5 text-[11px] text-warning">
            Britische Aktien handeln an der LSE. Meinst du {form.ticker}.L?
          </p>
        )}
      </Field>
      {buckets.length > 0 && (
        <Field label="Bucket" className="sm:col-span-2">
          <div className="space-y-1.5">
            <select
              className={selectClass}
              value={position?.bucket_id || ''}
              onChange={(e) => {
                const targetId = e.target.value
                if (targetId && targetId !== position?.bucket_id && onRequestBucketSwitch) {
                  onRequestBucketSwitch(targetId)
                }
              }}
            >
              {!position?.bucket_id && <option value="">— kein Bucket —</option>}
              {buckets.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.name}
                  {b.kind === 'system' ? ' (System)' : ''}
                </option>
              ))}
            </select>
            <p className="text-[11px] text-text-muted">
              Änderung öffnet den Bestätigungs-Dialog mit Risk-Rules-Diff.
              Re-Labeling, kein Verkauf — Cost-Basis bleibt erhalten.
            </p>
          </div>
        </Field>
      )}
      <Field id="edit-isin" label="ISIN">
        <input id="edit-isin" className={inputClass} value={form.isin} onChange={(e) => set('isin', e.target.value)} />
      </Field>
      <Field id="edit-shares" label="Anteile">
        <input id="edit-shares" type="number" step="any" className={inputClass} value={form.shares} onChange={(e) => set('shares', e.target.value)} />
      </Field>
      <Field id="edit-cost-basis" label="Einstandswert">
        <input id="edit-cost-basis" type="number" step="any" className={inputClass} value={form.cost_basis_chf} onChange={(e) => set('cost_basis_chf', e.target.value)} />
      </Field>
      {form.type === 'etf' && (
        <Field label="Cash-Klassifikation" className="sm:col-span-2">
          <label className="flex items-start gap-2 cursor-pointer max-md:py-2">
            <input
              type="checkbox"
              checked={form.count_as_cash || false}
              onChange={(e) => set('count_as_cash', e.target.checked)}
              className="mt-0.5 rounded border-border text-primary focus:ring-primary/50"
            />
            <span className="text-sm text-text-secondary">
              Als Cash zählen (Geldmarkt-/T-Bill-ETF)
              <span className="block text-[11px] text-text-muted">
                Wird live bepreist, in der Allokation und Cash-Quote aber als Cash geführt.
              </span>
            </span>
          </label>
          {form.count_as_cash && onMigrateToBond && (
            <div className="mt-2 rounded-lg border border-border bg-surface px-3 py-2.5 text-xs space-y-2">
              <p className="text-text-secondary">
                Für Anleihen-Fonds gibt es die eigene Klasse <strong className="text-text-primary">Anleihen</strong>:
                weiterhin live bepreist, aber als eigene Anlageklasse geführt und nicht mehr Teil der Cash-Quote.
              </p>
              <button
                type="button"
                onClick={onMigrateToBond}
                disabled={saving}
                className="px-3 py-1.5 rounded-lg bg-card border border-border-hover text-text-primary font-medium hover:bg-hover transition-colors disabled:opacity-50"
              >
                Als Anleihe führen
              </button>
            </div>
          )}
        </Field>
      )}
      <Field id="edit-pos-notes" label="Notizen" className="sm:col-span-2">
        <textarea id="edit-pos-notes" className={inputClass + ' h-20 resize-none'} value={form.notes} onChange={(e) => set('notes', e.target.value)} />
      </Field>
    </div>
  )
}

// Preisquelle, aus der der Worker den Kurs dieses Typs lädt.
function defaultPriceSource(form) {
  if (form.gold_org) return 'gold_org'
  if (form.type === 'crypto') return 'coingecko'
  return 'yahoo'
}

// Nur ein Ticker ohne Endung bekommt einen Vorschlag: Aus SHELL.XC würde sonst
// SHELL.XC.L, und dieses Symbol gibt es nicht.
const lacksExchangeSuffix = (ticker) => !!ticker && !ticker.includes('.')

function KursdatenTab({ form, set, onTestPrice, testResult, testLoading }) {
  // Edelmetall und Krypto mit CoinGecko-ID haben eine eigene Kursquelle. Sie
  // geht einem manuellen Kurs immer vor (Backend: has_own_price_source).
  const ownPriceSource = !!form.gold_org || (form.type === 'crypto' && !!form.coingecko_id)
  // Ein Kurs gilt nur als von Hand gepflegt, wenn Modus und Preisquelle beide
  // 'manual' sind. Die Auswahl des Modus zieht die Preisquelle deshalb mit.
  const setPricingMode = (mode) => {
    set('pricing_mode', mode)
    if (mode === 'manual') {
      if (!ownPriceSource) set('price_source', 'manual')
    } else if (form.price_source === 'manual') {
      set('price_source', defaultPriceSource(form))
    }
  }
  const priceStillLoaded = form.pricing_mode === 'manual' && (ownPriceSource || form.price_source !== 'manual')
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <Field id="edit-pricing-mode" label="Pricing-Modus">
          <select id="edit-pricing-mode" className={selectClass} value={form.pricing_mode} onChange={(e) => setPricingMode(e.target.value)}>
            {PRICING_MODES.map((m) => <option key={m} value={m}>{m}</option>)}
          </select>
        </Field>
        <Field id="edit-price-source" label="Preisquelle">
          <select id="edit-price-source" className={selectClass} value={form.price_source} onChange={(e) => set('price_source', e.target.value)}>
            {PRICE_SOURCES.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </Field>
        <Field id="edit-yfinance-ticker" label="yFinance Ticker" className="sm:col-span-2">
          <div className="flex gap-2">
            <input
              id="edit-yfinance-ticker"
              className={`${inputClass} min-w-0`}
              value={form.yfinance_ticker}
              onChange={(e) => set('yfinance_ticker', e.target.value)}
              placeholder={form.ticker || 'z.B. PAAS.TO'}
            />
            <button
              onClick={onTestPrice}
              disabled={testLoading}
              className="flex items-center gap-1.5 px-3 py-2 max-md:min-h-[40px] text-xs rounded-lg bg-surface border border-border text-text-secondary hover:text-primary hover:border-border-hover transition-colors whitespace-nowrap disabled:opacity-50"
            >
              {testLoading ? <Loader2 size={13} className="animate-spin" /> : <FlaskConical size={13} />}
              Testen
            </button>
          </div>
          {testResult && (
            <div className={`mt-2 text-xs px-3 py-2 rounded-lg border ${
              testResult.ok
                ? 'bg-success/10 border-success/30 text-success'
                : 'bg-danger/10 border-danger/30 text-danger'
            }`}>
              {testResult.ok
                ? `${testResult.currency} ${formatNumber(testResult.price, 4)}`
                : testResult.error}
            </div>
          )}
        </Field>
        {form.type === 'crypto' && (
          <Field id="edit-coingecko-id" label="CoinGecko ID">
            <input id="edit-coingecko-id" className={inputClass} value={form.coingecko_id} onChange={(e) => set('coingecko_id', e.target.value)} placeholder="z.B. bitcoin" />
          </Field>
        )}
        <Field label="Gold.org Preis">
          <label className="flex items-center gap-2 mt-2 cursor-pointer max-md:py-2">
            <input
              type="checkbox"
              checked={form.gold_org || false}
              onChange={(e) => set('gold_org', e.target.checked)}
              className="rounded border-border text-primary focus:ring-primary/50"
            />
            <span className="text-sm text-text-secondary">Gold.org API verwenden</span>
          </label>
        </Field>
      </div>

      {form.pricing_mode === 'manual' && (
        <Field id="edit-manual-price" label="Manueller Kurs">
          <input id="edit-manual-price" type="number" step="any" className={inputClass} value={form.current_price} onChange={(e) => set('current_price', e.target.value)} />
        </Field>
      )}
      {priceStillLoaded && (
        <p className="text-xs text-text-muted">
          Der Kurs wird weiter automatisch geladen und ersetzt den manuellen Kurs.{' '}
          {ownPriceSource
            ? 'Bei Edelmetall und bei Krypto mit CoinGecko-ID gilt immer die eigene Kursquelle. Für einen eigenen Kurs die CoinGecko-ID entfernen.'
            : <>Für einen eigenen Kurs die Preisquelle auf <span className="font-mono">manual</span> stellen.</>}
        </p>
      )}

    </div>
  )
}

function HistorieTab({ history, loading }) {
  if (loading) {
    return (
      <div className="flex items-center justify-center py-12 text-text-muted">
        <Loader2 size={20} className="animate-spin mr-2" /> Lade Transaktionen...
      </div>
    )
  }

  if (!history || history.length === 0) {
    return <div className="text-center py-12 text-text-muted text-sm">Keine Transaktionen vorhanden</div>
  }

  const typeLabels = { buy: 'Kauf', sell: 'Verkauf', dividend: 'Dividende', fee: 'Gebühr', deposit: 'Einzahlung', withdrawal: 'Auszahlung' }
  const typeColors = { buy: 'text-success', sell: 'text-warning', dividend: 'text-primary', fee: 'text-danger' }

  return (
    <>
    {/* Mobil: Zeilenliste statt 5-Spalten-Tabelle */}
    <ul className="md:hidden divide-y divide-border-row">
      {history.map((t) => (
        <li key={t.id} className="py-2.5 min-w-0">
          <div className="flex items-baseline justify-between gap-3">
            <span className={`text-sm font-medium ${typeColors[t.type] || 'text-text-secondary'}`}>{typeLabels[t.type] || t.type}</span>
            <span className="font-mono text-[13px] tabular-nums text-text-primary font-medium">{formatNumber(t.total_chf)}</span>
          </div>
          <div className="flex items-baseline justify-between gap-3 mt-0.5 font-mono text-[11.5px] text-text-muted tabular-nums">
            <span>{t.date}</span>
            <span className="truncate">{formatNumber(t.shares, 4)} × {t.currency} {formatNumber(t.price_per_share, 2)}</span>
          </div>
        </li>
      ))}
    </ul>
    <div className="hidden md:block overflow-x-auto -mx-6 px-6">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-border-2 text-text-faint">
            <th className="text-left py-2 pr-4 font-medium">Datum</th>
            <th className="text-left py-2 pr-4 font-medium">Typ</th>
            <th className="text-right py-2 pr-4 font-medium">Anteile</th>
            <th className="text-right py-2 pr-4 font-medium">Kurs</th>
            <th className="text-right py-2 font-medium">Total CHF</th>
          </tr>
        </thead>
        <tbody>
          {history.map((t) => (
            <tr key={t.id} className="border-b border-border-row">
              <td className="py-2 pr-4 text-text-secondary tabular-nums">{t.date}</td>
              <td className={`py-2 pr-4 font-medium ${typeColors[t.type] || 'text-text-secondary'}`}>
                {typeLabels[t.type] || t.type}
              </td>
              <td className="py-2 pr-4 text-right tabular-nums text-text-secondary">{formatNumber(t.shares, 4)}</td>
              <td className="py-2 pr-4 text-right tabular-nums text-text-secondary">
                {t.currency} {formatNumber(t.price_per_share, 2)}
              </td>
              <td className="py-2 text-right tabular-nums text-text-primary font-medium">{formatNumber(t.total_chf)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
    </>
  )
}
