import { useMemo } from 'react'
import {
  AreaChart, Area, LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, ReferenceLine,
} from 'recharts'
import { TrendingDown, Loader2 } from 'lucide-react'
import { useApi } from '../hooks/useApi'
import { localDateStr } from '../lib/format'
import { CHART_COLORS, AXIS_TICK_SM } from '../lib/chartColors'

const MS_PER_YEAR = 365 * 24 * 60 * 60 * 1000

/** Compact x-axis label: mm.yyyy (über mehrjährige Range gut lesbar). */
function fmtAxisDate(s) {
  if (!s) return ''
  const [y, m] = s.split('-')
  return `${m}.${y}`
}

/** Volles Datum für den Tooltip: dd.mm.yyyy (wie PerformanceChart). */
function fmtFullDate(s) {
  if (!s) return ''
  const [y, m, d] = s.split('-')
  return `${d}.${m}.${y}`
}

function fmtPct(v) {
  if (v == null || !Number.isFinite(v)) return '–'
  const sign = v > 0 ? '+' : ''
  return `${sign}${v.toFixed(2)}%`
}

function fmtPctAxis(v) {
  return `${Math.round(v)}%`
}

/**
 * Leitet aus der cash-flow-adjustierten portfolio_indexed-Reihe zwei Reihen ab:
 *  - drawdown: Underwater-Drawdown ggü. laufendem Hochpunkt (immer <= 0).
 *  - rolling:  rollierende 12-Monats-Rendite (Anker ~1 Jahr zurück).
 */
function computeSeries(rawData) {
  const data = (rawData || [])
    // portfolio_indexed > 0: ein cash-flow-bereinigter Wealth-Index ist immer > 0
    // (Start 100 × positive Faktoren). 0/negativ = Kollaps-Artefakt -> rauswerfen.
    .filter((d) => d && d.date != null && Number.isFinite(d.portfolio_indexed) && d.portfolio_indexed > 0)
    .map((d) => ({ date: d.date, t: Date.parse(d.date), v: d.portfolio_indexed }))
    .filter((d) => Number.isFinite(d.t))
    .sort((a, b) => a.t - b.t)

  // 1) Underwater-Drawdown ggü. laufendem Peak
  let peak = -Infinity
  const drawdown = data.map((d) => {
    if (d.v > peak) peak = d.v
    const dd = peak > 0 ? (d.v / peak - 1) * 100 : 0
    return { date: d.date, drawdown_pct: dd }
  })

  // 2) Rollierende 12-Monats-Rendite. Anker = jüngster Punkt, der noch >= 365
  //    Tage vor D liegt (höchstes t <= cutoff).
  const rolling = []
  let j = 0
  for (let i = 0; i < data.length; i++) {
    const cutoff = data[i].t - MS_PER_YEAR
    while (j + 1 < data.length && data[j + 1].t <= cutoff) j++
    if (data[j].t <= cutoff) {
      const back = data[j].v
      if (Number.isFinite(back) && back !== 0) {
        rolling.push({ date: data[i].date, rolling_pct: (data[i].v / back - 1) * 100 })
      }
    }
  }

  // "Flach": die Index-Reihe bewegt sich nicht (statisch bewertete Positionen wie
  // physisches Gold/Cash ohne Kurshistorie -> Wert konstant). Dann sind Drawdown
  // (immer 0) und Rolling (immer 0) nicht aussagekraeftig -> eigener Hinweis statt
  // einer irrefuehrenden Null-Linie.
  let mn = Infinity, mx = -Infinity
  for (const d of data) {
    if (d.v < mn) mn = d.v
    if (d.v > mx) mx = d.v
  }
  const flat = data.length >= 2 && mx - mn < 0.01

  return { drawdown, rolling, points: data.length, flat }
}

function PctTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  const p = payload[0]
  return (
    <div className="bg-modal border border-border-hover rounded-lg px-3 py-2 shadow-xl text-xs">
      <div className="font-mono text-text-muted mb-1">{fmtFullDate(label)}</div>
      <div className="flex items-center gap-2">
        <span className="text-text-secondary">{p.name}:</span>
        <span className="font-mono font-medium tabular-nums" style={{ color: p.color }}>
          {fmtPct(p.value)}
        </span>
      </div>
    </div>
  )
}

function CardShell({ children }) {
  return (
    <div className="rounded-card border border-border bg-card overflow-hidden">
      <div className="px-[18px] py-4 border-b border-border-2 flex items-center gap-2.5">
        <TrendingDown size={16} className="text-primary shrink-0" />
        <h3 className="min-w-0 text-sm font-semibold text-text-primary">Rendite-Verlauf & Drawdown</h3>
      </div>
      {children}
    </div>
  )
}

export default function RollingDrawdownCard({ bucketId = null }) {
  const endpoint = useMemo(() => {
    const now = new Date()
    const endDate = localDateStr(now)
    const startObj = new Date(now)
    startObj.setFullYear(startObj.getFullYear() - 5)
    const startDate = localDateStr(startObj)
    // liquid=true: gleiche Reihe (Rendite-Risikobuch) wie die Risiko-Kennzahlen,
    // damit der Underwater-Drawdown-Tiefpunkt zur Max-Drawdown-Zahl passt.
    // raw=true: volle Tagesreihe. Im 5-Tage-Raster fehlt der Tiefpunkt eines
    // Rückgangs meistens, die Kurve endet dann zu weit oben.
    let url = `/portfolio/history?benchmark=${encodeURIComponent('^GSPC')}&start=${startDate}&end=${endDate}&liquid=true&raw=true`
    if (bucketId) url += `&bucket_id=${bucketId}`
    return url
  }, [bucketId])

  const { data, loading, error } = useApi(endpoint)

  const { drawdown, rolling, points, flat } = useMemo(
    () => computeSeries(data?.data),
    [data]
  )

  if (loading) {
    return (
      <CardShell>
        <div className="p-6 flex items-center justify-center h-48">
          <Loader2 size={20} className="animate-spin text-text-muted" />
        </div>
      </CardShell>
    )
  }

  if (error || points < 2) {
    return (
      <CardShell>
        <div className="p-6 text-sm text-text-muted">
          {error ? 'Verlaufsdaten momentan nicht abrufbar.' : 'Zu wenig Historie für Rolling-Kennzahlen.'}
        </div>
      </CardShell>
    )
  }

  if (flat) {
    return (
      <CardShell>
        <div className="p-6 text-sm text-text-muted">
          Keine Kursbewegung in dieser Reihe — die Positionen werden statisch zum Einstandswert bewertet
          (z. B. physisches Gold oder Cash ohne Kurshistorie). Drawdown und rollierende 12-Monats-Rendite
          sind hier nicht aussagekräftig.
        </div>
      </CardShell>
    )
  }

  return (
    <CardShell>
      <div className="p-[18px] space-y-6">
        {/* Underwater-Drawdown */}
        <div>
          <p className="font-mono text-[10.5px] tracking-[0.06em] uppercase text-text-label mb-2">Underwater-Drawdown</p>
          <ResponsiveContainer width="100%" height={200}>
            <AreaChart data={drawdown} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id="rddDrawdownFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={CHART_COLORS.danger} stopOpacity={0.05} />
                  <stop offset="100%" stopColor={CHART_COLORS.danger} stopOpacity={0.45} />
                </linearGradient>
              </defs>
              <CartesianGrid stroke={CHART_COLORS.grid} strokeDasharray="3 3" vertical={false} />
              <XAxis
                dataKey="date"
                tick={AXIS_TICK_SM}
                axisLine={{ stroke: CHART_COLORS.grid }}
                tickLine={false}
                tickFormatter={fmtAxisDate}
                interval="preserveStartEnd"
                minTickGap={48}
              />
              <YAxis
                tick={AXIS_TICK_SM}
                axisLine={false}
                tickLine={false}
                domain={['auto', 0]}
                tickFormatter={fmtPctAxis}
                width={44}
              />
              <Tooltip content={<PctTooltip />} />
              <ReferenceLine y={0} stroke={CHART_COLORS.grid} />
              <Area
                type="monotone"
                dataKey="drawdown_pct"
                name="Drawdown"
                stroke={CHART_COLORS.danger}
                strokeWidth={1.5}
                fill="url(#rddDrawdownFill)"
                baseValue={0}
                dot={false}
                activeDot={{ r: 3 }}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        {/* Rollierende 12-Monats-Rendite */}
        <div>
          <p className="font-mono text-[10.5px] tracking-[0.06em] uppercase text-text-label mb-2">Rollierende 12-Monats-Rendite</p>
          {rolling.length < 2 ? (
            <div className="h-[200px] flex items-center justify-center text-sm text-text-muted">
              Noch keine vollen 12 Monate Historie.
            </div>
          ) : (
            <ResponsiveContainer width="100%" height={200}>
              <LineChart data={rolling} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
                <CartesianGrid stroke={CHART_COLORS.grid} strokeDasharray="3 3" vertical={false} />
                <XAxis
                  dataKey="date"
                  tick={AXIS_TICK_SM}
                  axisLine={{ stroke: CHART_COLORS.grid }}
                  tickLine={false}
                  tickFormatter={fmtAxisDate}
                  interval="preserveStartEnd"
                  minTickGap={48}
                />
                <YAxis
                  tick={AXIS_TICK_SM}
                  axisLine={false}
                  tickLine={false}
                  domain={['auto', 'auto']}
                  tickFormatter={fmtPctAxis}
                  width={44}
                />
                <Tooltip content={<PctTooltip />} />
                <ReferenceLine y={0} stroke={CHART_COLORS.grid} />
                <Line
                  type="monotone"
                  dataKey="rolling_pct"
                  name="12M-Rendite"
                  stroke={CHART_COLORS.primary}
                  strokeWidth={2}
                  dot={false}
                  activeDot={{ r: 4 }}
                />
              </LineChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>
    </CardShell>
  )
}
