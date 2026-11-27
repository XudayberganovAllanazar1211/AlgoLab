import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { formatDuration } from '../lib/format'
import { LEVELS, VERDICTS, isPending } from '../lib/verdicts'
import { Badge, Spinner, cx } from './ui'

export function VerdictBadge({ verdict, failedTest, short = false }) {
  const info = VERDICTS[verdict] || { label: verdict, short: verdict, tone: 'neutral' }
  return (
    <Badge tone={info.tone} title={info.label}>
      {isPending(verdict) && <Spinner className="h-3 w-3" />}
      {short ? info.short : info.label}
      {failedTest && verdict !== 'AC' && verdict !== 'CE' ? <span className="opacity-75">· {failedTest}-test</span> : null}
    </Badge>
  )
}

export function UserLink({ user, showRating = false, className }) {
  if (!user) return <span className="text-subtle">—</span>
  return (
    <Link to={`/users/${user.username}`} className={cx('font-medium hover:underline', `rank-${user.rank_key || 'unrated'}`, className)} title={user.rank}>
      {user.username}
      {showRating && user.rating !== null && user.rating !== undefined && <span className="ml-1.5 text-xs font-normal text-subtle">{user.rating}</span>}
    </Link>
  )
}

export function Avatar({ user, size = 40, className }) {
  const letter = (user?.username || '?')[0].toUpperCase()
  if (user?.avatar) {
    return <img src={user.avatar} alt={user.username} width={size} height={size} className={cx('rounded-full object-cover', className)} style={{ width: size, height: size }} />
  }
  return (
    <span className={cx('inline-flex items-center justify-center rounded-full bg-accent-soft font-semibold text-accent-fg', className)}
      style={{ width: size, height: size, fontSize: size * 0.42 }} aria-hidden="true">{letter}</span>
  )
}

export function DifficultyTag({ difficulty, level }) {
  const info = LEVELS[level] || LEVELS.easy
  return (
    <span className={cx('inline-flex items-center gap-1.5 text-sm tabular-nums', info.className)} title={info.label}>
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {difficulty}
    </span>
  )
}

export function ContestStatusBadge({ status }) {
  if (status === 'running') return <Badge tone="ok"><span className="h-1.5 w-1.5 animate-pulse rounded-full bg-current" />Davom etmoqda</Badge>
  if (status === 'upcoming') return <Badge tone="info">Kutilmoqda</Badge>
  return <Badge>Tugagan</Badge>
}

/** Live countdown to ``target``; ``offsetMs`` corrects client clock using server time. */
export function Countdown({ target, offsetMs = 0, onDone, className }) {
  const [now, setNow] = useState(() => Date.now() + offsetMs)
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now() + offsetMs), 1000)
    return () => clearInterval(id)
  }, [offsetMs])
  const left = Math.max(0, Math.floor((new Date(target).getTime() - now) / 1000))
  useEffect(() => { if (left === 0) onDone?.() }, [left, onDone])
  return <span className={cx('font-mono tabular-nums', className)}>{formatDuration(left)}</span>
}

export function CodeBlock({ children, label, onCopy }) {
  return (
    <div className="overflow-hidden rounded-lg border border-line">
      {label && (
        <div className="flex items-center justify-between border-b border-line bg-surface-2 px-3 py-1.5 text-xs font-medium text-muted">
          {label}
          {onCopy && <button type="button" onClick={onCopy} className="text-subtle hover:text-fg">Nusxalash</button>}
        </div>
      )}
      <pre className="max-h-80 overflow-auto bg-code p-3 font-mono text-[13px] leading-relaxed text-fg">{children || ' '}</pre>
    </div>
  )
}
