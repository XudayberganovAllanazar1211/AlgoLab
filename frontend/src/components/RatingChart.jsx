import { useState } from 'react'
import { Link } from 'react-router-dom'
import { formatDate } from '../lib/format'

const BANDS = [
  [0, 1200, 'newbie'], [1200, 1400, 'pupil'], [1400, 1600, 'specialist'], [1600, 1900, 'expert'],
  [1900, 2100, 'candidate'], [2100, 2400, 'master'], [2400, 4000, 'grandmaster'],
]

/** Rating history line chart drawn with plain SVG. */
export default function RatingChart({ history }) {
  const [hover, setHover] = useState(null)
  if (!history?.length) return null
  const W = 720
  const H = 220
  const P = { l: 44, r: 16, t: 12, b: 24 }
  const values = history.flatMap((h) => [h.old_rating, h.new_rating])
  const lo = Math.floor((Math.min(...values) - 100) / 100) * 100
  const hi = Math.ceil((Math.max(...values) + 100) / 100) * 100
  const points = [{ rating: history[0].old_rating, label: 'Boshlang\'ich' }, ...history.map((h) => ({ rating: h.new_rating, h }))]
  const x = (i) => P.l + (i * (W - P.l - P.r)) / Math.max(1, points.length - 1)
  const y = (r) => P.t + ((hi - r) * (H - P.t - P.b)) / (hi - lo)
  const ticks = []
  for (let r = lo; r <= hi; r += Math.max(100, Math.ceil((hi - lo) / 5 / 100) * 100)) ticks.push(r)
  const path = points.map((p, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(p.rating).toFixed(1)}`).join(' ')
  const active = hover !== null ? points[hover] : null

  return (
    <div className="relative">
      <svg viewBox={`0 0 ${W} ${H}`} className="h-auto w-full" role="img" aria-label="Reyting o'zgarishi grafigi">
        {BANDS.map(([a, b, key]) => {
          const top = Math.min(hi, b)
          const bottom = Math.max(lo, a)
          if (top <= bottom) return null
          return <rect key={key} x={P.l} width={W - P.l - P.r} y={y(top)} height={y(bottom) - y(top)} className={`rank-${key}`} fill="currentColor" opacity="0.07" />
        })}
        {ticks.map((t) => (
          <g key={t}>
            <line x1={P.l} x2={W - P.r} y1={y(t)} y2={y(t)} stroke="var(--line)" strokeDasharray="3 4" />
            <text x={P.l - 8} y={y(t) + 4} textAnchor="end" fontSize="11" fill="var(--subtle)">{t}</text>
          </g>
        ))}
        <path d={path} fill="none" stroke="var(--accent)" strokeWidth="2" strokeLinejoin="round" />
        {points.map((p, i) => (
          <circle key={i} cx={x(i)} cy={y(p.rating)} r={hover === i ? 5.5 : 3.5} fill="var(--surface)" stroke="var(--accent)" strokeWidth="2"
            onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)} onFocus={() => setHover(i)} onBlur={() => setHover(null)} tabIndex={0} style={{ cursor: 'pointer', outline: 'none' }} />
        ))}
      </svg>
      {active && (
        <div className="pointer-events-none absolute left-1/2 top-2 -translate-x-1/2 rounded-lg border border-line bg-surface px-3 py-2 text-xs shadow-lg">
          {active.h ? (
            <>
              <p className="font-medium text-fg">{active.h.contest_title}</p>
              <p className="text-muted">{formatDate(active.h.date, { time: false })} · {active.h.rank}-o'rin</p>
              <p className="mt-1 tabular-nums text-fg">{active.h.old_rating} → <b>{active.h.new_rating}</b> <span className={active.h.delta >= 0 ? 'text-ok' : 'text-bad'}>({active.h.delta >= 0 ? '+' : ''}{active.h.delta})</span></p>
            </>
          ) : <p className="text-fg">Boshlang'ich reyting: <b>{active.rating}</b></p>}
        </div>
      )}
    </div>
  )
}

export function RatingTable({ history }) {
  return (
    <ul className="divide-y divide-line text-sm">
      {[...history].reverse().map((h) => (
        <li key={h.contest_id} className="flex items-center justify-between gap-3 px-5 py-2.5">
          <Link to={`/contests/${h.contest_id}/standings`} className="truncate hover:text-accent">{h.contest_title}</Link>
          <span className="shrink-0 tabular-nums text-muted">{h.rank}-o'rin · {h.new_rating} <span className={h.delta >= 0 ? 'text-ok' : 'text-bad'}>{h.delta >= 0 ? '+' : ''}{h.delta}</span></span>
        </li>
      ))}
    </ul>
  )
}
