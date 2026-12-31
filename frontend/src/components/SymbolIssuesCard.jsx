import { useState } from 'react'
import { AlertTriangle } from 'lucide-react'
import { apiPut, useApi } from '../hooks/useApi'
import { useToast } from './Toast'
import Button from './ui/Button'
import SymbolAlternatives from './SymbolAlternatives'

function reasonText(issue) {
  if (issue.reason === 'currency_mismatch') {
    return `Der Kurs von ${issue.symbol} ist in ${issue.listing_currency}, die Position in ${issue.currency}. Ihr Wert ist deshalb falsch.`
  }
  return `Für ${issue.symbol} gibt es keinen aktuellen Kurs. Die Position zeigt ihren Einstandswert oder einen alten Kurs.`
}

/** Positionen ohne brauchbaren Kurs, mit Vorschlägen zum Übernehmen. Unsichtbar, wenn alles stimmt. */
export default function SymbolIssuesCard({ onChanged, onEditPrice }) {
  const { data } = useApi('/portfolio/symbol-issues')
  const toast = useToast()
  const [openId, setOpenId] = useState(null)
  const [savingId, setSavingId] = useState(null)
  const [fixedIds, setFixedIds] = useState(() => new Set())

  const issues = (data?.issues || []).filter((i) => !fixedIds.has(i.position_id))
  if (issues.length === 0) return null

  const adopt = async (issue, item) => {
    setSavingId(issue.position_id)
    try {
      await apiPut(`/portfolio/positions/${issue.position_id}`, { yfinance_ticker: item.symbol })
      setFixedIds((prev) => new Set(prev).add(issue.position_id))
      toast(`${issue.ticker}: Kurs kommt jetzt von ${item.symbol}`, 'success')
      onChanged?.()
    } catch (e) {
      toast(e.message || 'Speichern fehlgeschlagen', 'error')
    } finally {
      setSavingId(null)
    }
  }

  return (
    <section aria-label="Positionen ohne passenden Kurs" className="rounded-card border border-warning/30 bg-warning/10 p-4 space-y-3">
      <div className="flex items-start gap-2">
        <AlertTriangle size={16} className="text-warning shrink-0 mt-0.5" aria-hidden="true" />
        <div className="min-w-0">
          <h2 className="text-sm font-semibold text-text-primary">
            {issues.length === 1 ? '1 Position ohne passenden Kurs' : `${issues.length} Positionen ohne passenden Kurs`}
          </h2>
          <p className="text-xs text-text-secondary mt-0.5">
            Wähle einen anderen Handelsplatz. OpenFolio rechnet danach Depotwert und Verlauf neu.
          </p>
        </div>
      </div>
      <ul className="divide-y divide-border-row">
        {issues.map((issue) => {
          const open = openId === issue.position_id
          return (
            <li key={issue.position_id} className="py-3 first:pt-0 last:pb-0 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-2">
                <div className="min-w-0 flex-1 basis-60">
                  <div className="text-xs text-text-primary break-words">
                    <span className="font-mono font-medium">{issue.ticker}</span>
                    {issue.name && issue.name !== issue.ticker && <span className="text-text-secondary"> · {issue.name}</span>}
                  </div>
                  <p className="text-xs text-text-muted mt-0.5 break-words">{reasonText(issue)}</p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button type="button" aria-expanded={open} onClick={() => setOpenId(open ? null : issue.position_id)}>
                    {open ? 'Vorschläge ausblenden' : 'Vorschläge anzeigen'}
                  </Button>
                  <Button type="button" variant="ghost" onClick={() => onEditPrice(issue.position_id)}>
                    Kurs selbst pflegen
                  </Button>
                </div>
              </div>
              {open && (
                <SymbolAlternatives
                  ticker={issue.symbol}
                  isin={issue.isin}
                  currency={issue.currency}
                  name={issue.name}
                  disabled={savingId === issue.position_id}
                  onPick={(item) => adopt(issue, item)}
                />
              )}
            </li>
          )
        })}
      </ul>
    </section>
  )
}
