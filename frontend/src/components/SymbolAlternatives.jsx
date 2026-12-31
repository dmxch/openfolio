import { useEffect, useState } from 'react'
import { Loader2 } from 'lucide-react'
import { authFetch } from '../hooks/useApi'

/**
 * Andere Handelsplätze eines Titels als Knöpfe. Lädt beim Einblenden.
 * Mit `currency` erscheinen nur Symbole in dieser Währung: Die Bewertung rechnet
 * den Kurs mit der Währung der Position um.
 */
export default function SymbolAlternatives({ ticker, isin, currency, name, onPick, disabled = false }) {
  const [state, setState] = useState({ loading: true, failed: false, items: [] })

  useEffect(() => {
    let cancelled = false
    setState({ loading: true, failed: false, items: [] })
    const params = new URLSearchParams()
    if (isin) params.set('isin', isin)
    if (currency) params.set('currency', currency)
    if (name) params.set('name', name.slice(0, 200))
    const load = async () => {
      try {
        const res = await authFetch(`/api/stock/${encodeURIComponent(ticker)}/alternatives?${params}`)
        if (!res.ok) throw new Error(`HTTP ${res.status}`)
        const data = await res.json()
        if (!cancelled) setState({ loading: false, failed: false, items: data.alternatives || [] })
      } catch {
        if (!cancelled) setState({ loading: false, failed: true, items: [] })
      }
    }
    load()
    return () => { cancelled = true }
  }, [ticker, isin, currency, name])

  if (state.loading) {
    return (
      <p className="flex items-center gap-1.5 text-xs text-text-muted">
        <Loader2 size={13} className="animate-spin" aria-hidden="true" /> Andere Handelsplätze werden gesucht …
      </p>
    )
  }
  if (state.failed) {
    return <p className="text-xs text-text-muted">Die Suche ist fehlgeschlagen. Versuche es später noch einmal.</p>
  }
  if (state.items.length === 0) {
    return (
      <p className="text-xs text-text-muted">
        Kein anderer Handelsplatz mit aktuellem Kurs{currency ? ` in ${currency}` : ''} gefunden.
      </p>
    )
  }
  return <AlternativeButtons items={state.items} onPick={onPick} disabled={disabled} />
}

export function AlternativeButtons({ items, onPick, disabled = false }) {
  return (
    <div className="space-y-1.5">
      <div className="flex flex-wrap gap-1.5">
        {items.map((item) => (
          <button
            key={item.symbol}
            type="button"
            disabled={disabled}
            onClick={() => onPick(item)}
            className="inline-flex items-center gap-1.5 max-w-full min-w-0 px-2.5 py-1.5 max-md:min-h-[40px] rounded-lg bg-surface border border-border text-xs text-text-secondary hover:border-border-hover hover:text-text-primary transition-colors disabled:opacity-50"
          >
            <span className="font-mono text-primary font-medium shrink-0">{item.symbol}</span>
            <span className="shrink-0">{item.currency}</span>
            {item.name && <span className="text-text-muted truncate">{item.name}</span>}
          </button>
        ))}
      </div>
      {items.some((item) => !item.same_security) && (
        <p className="text-[11px] text-text-muted">
          Nach Kürzel oder Name gefunden. Prüfe, ob es wirklich derselbe Titel ist.
        </p>
      )}
    </div>
  )
}
