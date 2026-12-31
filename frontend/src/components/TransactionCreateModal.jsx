import { useState, useEffect } from 'react'
import { X, Check, Loader2, Shield, AlertTriangle } from 'lucide-react'
import useEscClose from '../hooks/useEscClose'
import useScrollLock from '../hooks/useScrollLock'
import useFocusTrap from '../hooks/useFocusTrap'
import { authFetch } from '../hooks/useApi'
import TickerAutocomplete from './TickerAutocomplete'
import SymbolAlternatives from './SymbolAlternatives'
import DateInput from './DateInput'
import backdropClose from '../lib/backdropClose'
import { localDateStr } from '../lib/format'

const STOP_METHODS = [
  { value: 'structural', label: 'Strukturell (Doppelboden)' },
  { value: 'trailing_pct', label: 'Trailing %' },
  { value: 'higher_low', label: 'Higher Low' },
  { value: 'ma_based', label: 'MA-basiert' },
]

// Klassen, die eine per Transaktion auto-erstellte Position annehmen kann
// (Cash/Vorsorge/Immobilien sind hier ausgeschlossen — sie tragen keinen Ticker).
const NEW_POSITION_TYPES = [
  { value: 'stock', label: 'Aktie' },
  { value: 'etf', label: 'ETF' },
  { value: 'bond', label: 'Anleihen' },
  { value: 'crypto', label: 'Krypto' },
  { value: 'commodity', label: 'Rohstoff' },
]

const TYPES = ['buy', 'sell', 'dividend', 'fee_correction', 'capital_gain', 'deposit', 'withdrawal']
const TYPE_LABELS = {
  buy: 'Kauf', sell: 'Verkauf', dividend: 'Dividende', fee: 'Gebühren',
  deposit: 'Einzahlung', withdrawal: 'Auszahlung',
  capital_gain: 'Kapitalgewinn', interest: 'Zinsertrag',
  fx_credit: 'FX Gutschrift', fx_debit: 'FX Belastung',
  fee_correction: 'Gebühren', tax: 'Steuer', tax_refund: 'Steuererstattung',
}
const TYPE_COLORS = {
  buy: 'bg-success/15 text-success border-success/30',
  sell: 'bg-danger/15 text-danger border-danger/30',
  dividend: 'bg-primary/15 text-primary border-primary/30',
  fee: 'bg-warning/15 text-warning border-warning/30',
  deposit: 'bg-surface text-text-secondary border-border',
  withdrawal: 'bg-surface text-text-secondary border-border',
  capital_gain: 'bg-success/15 text-success border-success/30',
  interest: 'bg-primary/15 text-primary border-primary/30',
  fx_credit: 'bg-text-muted/15 text-text-muted border-text-muted/30',
  fx_debit: 'bg-text-muted/15 text-text-muted border-text-muted/30',
  fee_correction: 'bg-warning/15 text-warning border-warning/30',
  tax: 'bg-warning/15 text-warning border-warning/30',
  tax_refund: 'bg-success/15 text-success border-success/30',
}

// Formularfelder einer bestehenden Buchung. Beim Bearbeiten geht nur der
// geänderte Teil davon an den Server.
const EDIT_TEXT_FIELDS = ['type', 'date', 'currency', 'notes']
const EDIT_NUMBER_FIELDS = ['shares', 'price_per_share', 'fx_rate_to_chf', 'fees_chf', 'total_chf']

const toNumber = (value, fallback = 0) => parseFloat(value) || fallback

function numericFields(form) {
  return {
    shares: toNumber(form.shares),
    price_per_share: toNumber(form.price_per_share),
    fx_rate_to_chf: toNumber(form.fx_rate_to_chf, 1),
    fees_chf: toNumber(form.fees_chf),
    total_chf: toNumber(form.total_chf),
  }
}

const INPUT = 'bg-surface border border-border rounded-lg px-3 py-2 text-sm text-text-primary focus:outline-none focus:border-primary focus:ring-1 focus:ring-primary/30 transition-colors'
const LABEL = 'block text-xs font-medium text-text-secondary mb-1'

export default function TransactionCreateModal({ positions, initial, onSave, onClose }) {
  const isEdit = !!initial
  useEscClose(onClose)
  useScrollLock(true)
  const trapRef = useFocusTrap(true)

  // Selected ticker item from autocomplete (null = nothing selected yet)
  const [selectedItem, setSelectedItem] = useState(
    isEdit && initial?.position_id
      ? { ticker: initial.ticker || '', name: initial.position_name || '', position_id: initial.position_id, is_existing: true }
      : null
  )

  // Stand beim Öffnen. Im Edit-Modus ist er die gespeicherte Buchung: FX-Kurs
  // und Total CHF sind historische Werte (Total samt Gebühren) und bleiben
  // stehen, bis der Nutzer Stück, Preis, Währung oder FX ändert.
  const [initialForm] = useState(() => ({
    type: initial?.type || 'buy',
    date: initial?.date || localDateStr(),
    shares: initial?.shares?.toString() || '',
    price_per_share: initial?.price_per_share?.toString() || '',
    currency: initial?.currency || 'CHF',
    fx_rate_to_chf: initial?.fx_rate_to_chf?.toString() || '1',
    fees_chf: initial?.fees_chf?.toString() || '0',
    total_chf: initial?.total_chf?.toString() || '',
    notes: initial?.notes || '',
    stop_loss_price: '',
    stop_loss_method: '',
    stop_loss_confirmed: false,
    bucket_id: '',
    asset_type: 'stock',
  }))
  const [form, setForm] = useState(initialForm)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)
  const [fxLoading, setFxLoading] = useState(false)
  const [buckets, setBuckets] = useState([])
  const [noPriceTicker, setNoPriceTicker] = useState(null)
  // Das Suchfeld führt seinen Text selbst. Ein neuer key übernimmt einen Vorschlag.
  const [pickCount, setPickCount] = useState(0)

  // Buckets laden — fuer Auto-Create einer neuen Position bei unbekanntem Ticker.
  useEffect(() => {
    let cancelled = false
    async function loadBuckets() {
      try {
        const res = await authFetch('/api/portfolio/buckets')
        if (!res.ok) return
        const data = await res.json()
        if (cancelled) return
        const eligible = (data.buckets || []).filter(
          (b) => !b.deleted_at && (b.kind === 'user' || b.system_role === 'liquid_default'),
        )
        setBuckets(eligible)
        const defaultBucket = eligible.find((b) => b.system_role === 'liquid_default')
        if (defaultBucket) {
          setForm((f) => ({ ...f, bucket_id: f.bucket_id || defaultBucket.id }))
        }
      } catch { /* ignore */ }
    }
    loadBuckets()
    return () => { cancelled = true }
  }, [])

  // Bucket-Selector nur sichtbar wenn eine neue Position auto-erstellt wird
  // (Ticker existiert noch nicht) und mehr als ein Bucket waehlbar ist.
  const isNewPosition = !!selectedItem && !selectedItem.is_existing
  const showBucketSelector = isNewPosition && buckets.length > 1

  // Phase 3 (v0.40): Stop-Loss-Pflicht kommt vom Backend (alert_service via
  // bucket.risk_rules). Frontend zeigt das Feld immer für Käufe an.
  const showStopLoss = form.type === 'buy' && selectedItem?.is_existing

  // Auto-fill currency when selecting a position/ticker
  useEffect(() => {
    if (selectedItem?.currency && !isEdit) {
      setForm((f) => ({ ...f, currency: selectedItem.currency }))
    }
  }, [selectedItem, isEdit])

  // Erkannte Klasse aus der Ticker-Suche uebernehmen, aber korrigierbar halten:
  // yfinance kennt keine Anleihen-Klasse und meldet Bond-ETFs als "etf".
  // Zusammen mit der Auswahl setzen: Ein Effekt käme einen Render zu spät, und die
  // Kursprüfung liefe für Krypto noch mit der alten Klasse.
  const handleSelectItem = (item) => {
    setSelectedItem(item)
    if (item && !item.is_existing) {
      const known = NEW_POSITION_TYPES.some((t) => t.value === item.type)
      setForm((f) => ({ ...f, asset_type: known ? item.type : 'stock' }))
    }
  }

  const handlePickAlternative = (alternative) => {
    handleSelectItem({
      ...selectedItem,
      ticker: alternative.symbol,
      name: alternative.name || selectedItem.name,
      type: form.asset_type,
      currency: alternative.currency,
    })
    setPickCount((n) => n + 1)
  }

  // Die Suche bietet auch Handelsplätze ohne aktuelle Kurse an. Vor dem Anlegen
  // prüfen und warnen, aber nicht sperren. Krypto läuft nicht über das Symbol.
  const tickerToCheck = isNewPosition && form.asset_type !== 'crypto' ? selectedItem.ticker : null
  useEffect(() => {
    setNoPriceTicker(null)
    if (!tickerToCheck) return
    let cancelled = false
    const checkPrice = async () => {
      try {
        const res = await authFetch(`/api/stock/${encodeURIComponent(tickerToCheck)}/price-check`)
        if (!res.ok || cancelled) return
        const data = await res.json()
        // null heisst «unbekannt»: dann keine Warnung.
        if (!cancelled && data.has_recent_price === false) setNoPriceTicker(tickerToCheck)
      } catch { /* Prüfung ist nur ein Hinweis */ }
    }
    checkPrice()
    return () => { cancelled = true }
  }, [tickerToCheck])

  // Auto-fetch FX rate when currency changes
  useEffect(() => {
    // Edit: Der Tageskurs darf den gespeicherten Kurs nicht ersetzen. Geladen
    // wird erst, wenn der Nutzer die Währung wechselt; wechselt er zurück,
    // gilt wieder der gespeicherte Kurs.
    if (isEdit && form.currency === initialForm.currency) {
      setForm((f) => (
        f.fx_rate_to_chf === initialForm.fx_rate_to_chf ? f : { ...f, fx_rate_to_chf: initialForm.fx_rate_to_chf }
      ))
      return
    }
    if (form.currency === 'CHF') {
      setForm((f) => ({ ...f, fx_rate_to_chf: '1' }))
      return
    }
    let cancelled = false
    const fetchFx = async () => {
      setFxLoading(true)
      try {
        const res = await authFetch(`/api/market/fx/${form.currency}`)
        if (res.ok && !cancelled) {
          const data = await res.json()
          setForm((f) => ({ ...f, fx_rate_to_chf: data.rate.toString() }))
        }
      } catch { /* ignore */ } finally {
        if (!cancelled) setFxLoading(false)
      }
    }
    fetchFx()
    return () => { cancelled = true }
  }, [form.currency, isEdit, initialForm])

  // Auto-calculate total CHF
  useEffect(() => {
    const shares = parseFloat(form.shares) || 0
    const price = parseFloat(form.price_per_share) || 0
    const fx = parseFloat(form.fx_rate_to_chf) || 1
    if (isEdit) {
      // Edit: Stehen Stück, Preis und FX auf dem gespeicherten Stand, gilt das
      // gespeicherte Total. Die Formel unten kennt keine Gebühren und würde
      // sie beim blossen Öffnen aus dem Total rechnen.
      const saved = numericFields(initialForm)
      if (shares === saved.shares && price === saved.price_per_share && fx === saved.fx_rate_to_chf) {
        setForm((f) => (f.total_chf === initialForm.total_chf ? f : { ...f, total_chf: initialForm.total_chf }))
        return
      }
    }
    if (shares > 0 && price > 0) {
      setForm((f) => ({ ...f, total_chf: (shares * price * fx).toFixed(2) }))
    }
  }, [form.shares, form.price_per_share, form.fx_rate_to_chf, isEdit, initialForm])

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!selectedItem) return

    const price = parseFloat(form.price_per_share) || 0
    const slPrice = parseFloat(form.stop_loss_price)
    if (showStopLoss && slPrice > 0 && price > 0 && slPrice >= price) {
      setError('Stop-Loss muss unter dem Kaufkurs liegen')
      return
    }

    setSaving(true)
    setError(null)
    try {
      const { stop_loss_price, stop_loss_method, stop_loss_confirmed, bucket_id, asset_type, ...rest } = form
      let payload
      if (isEdit) {
        // Nur geänderte Felder senden: Der Server übernimmt jedes gesendete
        // Feld und rechnet Einstandswert und Snapshots neu. Position und
        // Ticker einer Buchung sind nicht änderbar.
        const current = numericFields(form)
        const saved = numericFields(initialForm)
        payload = {}
        for (const key of EDIT_TEXT_FIELDS) {
          if (form[key] !== initialForm[key]) payload[key] = form[key]
        }
        for (const key of EDIT_NUMBER_FIELDS) {
          if (current[key] !== saved[key]) payload[key] = current[key]
        }
      } else {
        payload = { ...rest, ...numericFields(form) }
        if (selectedItem.is_existing && selectedItem.position_id) {
          payload.position_id = selectedItem.position_id
        } else {
          payload.ticker = selectedItem.ticker
          payload.asset_type = asset_type || selectedItem.type || 'stock'
          if (form.bucket_id) {
            payload.bucket_id = form.bucket_id
          }
        }
      }
      if (showStopLoss && slPrice > 0) {
        payload.stop_loss_price = slPrice
        payload.stop_loss_method = stop_loss_method || null
        payload.stop_loss_confirmed_at_broker = stop_loss_confirmed
      }
      if (isEdit && Object.keys(payload).length === 0) {
        onClose()
        return
      }
      await onSave(payload)
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="fixed inset-0 z-[80] flex items-center justify-center bg-[#04070c]/[0.72] backdrop-blur-sm p-4" {...backdropClose(onClose)}>
      <div ref={trapRef} role="dialog" aria-modal="true" aria-label={isEdit ? 'Transaktion bearbeiten' : 'Neue Transaktion'} className="bg-modal border border-border-hover rounded-[14px] shadow-2xl w-full max-w-xl" onClick={(e) => e.stopPropagation()}>
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-border-2">
          <h3 className="text-sm font-semibold text-text-primary">
            {isEdit ? 'Transaktion bearbeiten' : 'Neue Transaktion'}
          </h3>
          <button
            onClick={onClose}
            className="w-9 h-9 md:w-[30px] md:h-[30px] rounded-lg bg-border-row border border-border-hover flex items-center justify-center text-text-muted hover:text-text-primary transition-colors shrink-0"
            aria-label="Schliessen"
          >
            <X size={16} />
          </button>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="px-5 py-4 space-y-4">
          {/* Row 1: Ticker Autocomplete + Type */}
          <div className="grid grid-cols-2 gap-4">
            <div className="col-span-2 sm:col-span-1">
              <TickerAutocomplete
                key={pickCount}
                positions={positions}
                value={selectedItem}
                onChange={handleSelectItem}
                disabled={isEdit}
              />
              {/* Direkt beim Ticker: Am Ende des Formulars läge die Warnung auf dem Handy ausser Sicht. */}
              <div aria-live="polite">
                {noPriceTicker && noPriceTicker === tickerToCheck && (
                  <div className="mt-2 flex items-start gap-2 text-xs text-warning bg-warning/10 border border-warning/30 rounded-lg px-3 py-2">
                    <AlertTriangle size={14} className="shrink-0 mt-0.5" aria-hidden="true" />
                    <div className="min-w-0 break-words space-y-2">
                      <p>
                        Für {noPriceTicker} gibt es zurzeit keinen aktuellen Kurs. Die Position zeigt dann nur den
                        Einstandswert. Wähle wenn möglich den Handelsplatz, an dem du gekauft hast:
                      </p>
                      <SymbolAlternatives ticker={noPriceTicker} name={selectedItem.name} onPick={handlePickAlternative} />
                    </div>
                  </div>
                )}
              </div>
              {isNewPosition && (
                <p className="text-[11px] text-primary mt-1">Neue Position wird automatisch erstellt</p>
              )}
              {isNewPosition && (
                <div className="mt-2">
                  <label htmlFor="txnpage-asset-type" className={LABEL}>Anlageklasse</label>
                  <select
                    id="txnpage-asset-type"
                    value={form.asset_type}
                    onChange={(e) => setForm({ ...form, asset_type: e.target.value })}
                    className={`${INPUT} w-full`}
                  >
                    {NEW_POSITION_TYPES.map((t) => (
                      <option key={t.value} value={t.value}>{t.label}</option>
                    ))}
                  </select>
                </div>
              )}
              {showBucketSelector && (
                <div className="mt-2">
                  <label htmlFor="txnpage-bucket" className={LABEL}>Bucket</label>
                  <select
                    id="txnpage-bucket"
                    value={form.bucket_id}
                    onChange={(e) => setForm({ ...form, bucket_id: e.target.value })}
                    className={`${INPUT} w-full`}
                  >
                    {buckets.map((b) => (
                      <option key={b.id} value={b.id}>{b.name}</option>
                    ))}
                  </select>
                </div>
              )}
            </div>
            <div className="col-span-2 sm:col-span-1">
              <label className={LABEL}>Typ *</label>
              <div className="flex gap-1 flex-wrap">
                {TYPES.map((t) => (
                  <button
                    key={t}
                    type="button"
                    onClick={() => setForm({ ...form, type: t })}
                    className={`px-2 py-1 max-md:min-h-[36px] max-md:px-3 rounded text-[11px] font-semibold border transition-colors ${
                      form.type === t ? TYPE_COLORS[t] : 'border-border text-text-muted hover:text-text-primary'
                    }`}
                  >
                    {TYPE_LABELS[t]}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Row 2: Date + Shares + Price */}
          <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
            <div className="col-span-2 md:col-span-1">
              <label htmlFor="txnpage-date" className={LABEL}>Datum *</label>
              <DateInput
                id="txnpage-date"
                value={form.date}
                onChange={(v) => setForm({ ...form, date: v })}
                className={`${INPUT} w-full`}
                required
              />
            </div>
            <div>
              <label htmlFor="txnpage-shares" className={LABEL}>Anzahl</label>
              <input
                id="txnpage-shares"
                type="number"
                step="any"
                min="0"
                value={form.shares}
                onChange={(e) => setForm({ ...form, shares: e.target.value })}
                className={`${INPUT} w-full tabular-nums`}
              />
            </div>
            <div>
              <label htmlFor="txnpage-price" className={LABEL}>Preis/Stück</label>
              <input
                id="txnpage-price"
                type="number"
                step="any"
                min="0"
                value={form.price_per_share}
                onChange={(e) => setForm({ ...form, price_per_share: e.target.value })}
                className={`${INPUT} w-full tabular-nums`}
              />
            </div>
          </div>

          {/* Row 3: Currency + FX + Fees + Total */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div>
              <label htmlFor="txnpage-ccy" className={LABEL}>Währung</label>
              <select
                id="txnpage-ccy"
                value={form.currency}
                onChange={(e) => setForm({ ...form, currency: e.target.value })}
                className={`${INPUT} w-full`}
              >
                {['CHF', 'USD', 'EUR', 'GBP', 'CAD', 'GBX'].map((c) => <option key={c}>{c}</option>)}
              </select>
            </div>
            <div>
              <label htmlFor="txnpage-fx" className={LABEL}>
                FX → CHF {fxLoading && <Loader2 size={10} className="inline animate-spin ml-1" />}
              </label>
              <input
                id="txnpage-fx"
                type="number"
                step="any"
                value={form.fx_rate_to_chf}
                onChange={(e) => setForm({ ...form, fx_rate_to_chf: e.target.value })}
                className={`${INPUT} w-full tabular-nums`}
              />
            </div>
            <div>
              <label htmlFor="txnpage-fees" className={LABEL}>Gebühren CHF</label>
              <input
                id="txnpage-fees"
                type="number"
                step="any"
                min="0"
                value={form.fees_chf}
                onChange={(e) => setForm({ ...form, fees_chf: e.target.value })}
                className={`${INPUT} w-full tabular-nums`}
              />
            </div>
            <div>
              <label htmlFor="txnpage-total" className={LABEL}>Total CHF</label>
              <input
                id="txnpage-total"
                type="number"
                step="any"
                value={form.total_chf}
                onChange={(e) => setForm({ ...form, total_chf: e.target.value })}
                className={`${INPUT} w-full font-medium`}
              />
            </div>
          </div>

          {/* Row 4: Notes */}
          <div>
            <label htmlFor="txnpage-notes" className={LABEL}>Notizen</label>
            <input
              id="txnpage-notes"
              value={form.notes}
              onChange={(e) => setForm({ ...form, notes: e.target.value })}
              placeholder="Optional"
              className={`${INPUT} w-full`}
            />
          </div>

          {/* Stop-Loss (Buy on existing position) */}
          {showStopLoss && (
            <div className="rounded-lg border border-border-2 bg-card-2 p-3 space-y-3">
              <div className="flex items-center gap-2 text-xs font-medium text-text-secondary">
                <Shield size={14} />
                Stop-Loss (Pflicht hängt vom Bucket ab)
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label htmlFor="txnpage-sl-price" className={LABEL}>
                    Stop-Loss Kurs ({form.currency})
                  </label>
                  <input
                    id="txnpage-sl-price"
                    type="number"
                    step="any"
                    min="0"
                    value={form.stop_loss_price}
                    onChange={(e) => setForm({ ...form, stop_loss_price: e.target.value })}
                    className={`${INPUT} w-full tabular-nums`}
                    placeholder="0.00"
                  />
                </div>
                <div>
                  <label htmlFor="txnpage-sl-method" className={LABEL}>Methode</label>
                  <select
                    id="txnpage-sl-method"
                    value={form.stop_loss_method}
                    onChange={(e) => setForm({ ...form, stop_loss_method: e.target.value })}
                    className={`${INPUT} w-full`}
                  >
                    <option value="">Keine Angabe</option>
                    {STOP_METHODS.map((m) => (
                      <option key={m.value} value={m.value}>{m.label}</option>
                    ))}
                  </select>
                </div>
              </div>
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={form.stop_loss_confirmed}
                  onChange={(e) => setForm({ ...form, stop_loss_confirmed: e.target.checked })}
                  className="accent-success w-4 h-4"
                />
                <span className="text-xs text-text-secondary">Stop-Loss bei Broker gesetzt</span>
              </label>
            </div>
          )}

          {/* Error */}
          {error && (
            <div role="alert" className="text-sm text-danger bg-danger/10 border border-danger/30 rounded-lg px-3 py-2">
              {error}
            </div>
          )}

          {/* Actions */}
          <div className="flex justify-end gap-3 pt-2">
            <button type="button" onClick={onClose} className="px-4 py-2 max-md:min-h-[40px] text-sm rounded-lg bg-surface border border-border text-text-secondary hover:border-border-hover transition-colors">
              Abbrechen
            </button>
            <button
              type="submit"
              disabled={saving || !selectedItem || !form.date}
              className="flex items-center gap-2 bg-primary-btn border border-primary-btn-border text-white rounded-lg px-5 py-2 max-md:min-h-[40px] text-sm font-semibold hover:bg-primary-btn-border transition-colors disabled:opacity-40"
            >
              {saving ? <Loader2 size={14} className="animate-spin" /> : <Check size={14} />}
              {isEdit ? 'Speichern' : 'Erstellen'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
