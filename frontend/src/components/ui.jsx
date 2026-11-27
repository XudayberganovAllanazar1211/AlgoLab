import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import Icon from './icons'

const cx = (...c) => c.filter(Boolean).join(' ')
export { cx }

/* ---------- Buttons ---------- */
const BTN_VARIANTS = {
  primary: 'bg-accent text-white hover:bg-accent-hover shadow-sm',
  secondary: 'border border-line bg-surface text-fg hover:bg-surface-2',
  ghost: 'text-muted hover:text-fg hover:bg-surface-2',
  danger: 'bg-bad text-white hover:opacity-90',
  success: 'bg-ok text-white hover:opacity-90 dark:text-black',
}
const BTN_SIZES = { sm: 'h-8 px-3 text-sm gap-1.5', md: 'h-9 px-4 text-sm gap-2', lg: 'h-11 px-5 text-base gap-2' }

export function Button({ variant = 'primary', size = 'md', loading = false, icon, to, href, className, children, disabled, ...rest }) {
  const classes = cx(
    'inline-flex items-center justify-center rounded-md font-medium transition-colors duration-150 select-none',
    'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/50 disabled:cursor-not-allowed disabled:opacity-55',
    BTN_VARIANTS[variant], BTN_SIZES[size], className,
  )
  const content = (
    <>
      {loading ? <Spinner className="h-4 w-4" /> : icon && <Icon name={icon} className="h-4 w-4" />}
      {children}
    </>
  )
  if (to) return <Link to={to} className={classes} {...rest}>{content}</Link>
  if (href) return <a href={href} className={classes} {...rest}>{content}</a>
  return <button type="button" className={classes} disabled={disabled || loading} {...rest}>{content}</button>
}

export function IconButton({ icon, label, className, ...rest }) {
  return (
    <button type="button" aria-label={label} title={label}
      className={cx('inline-flex h-9 w-9 items-center justify-center rounded-md text-muted transition-colors hover:bg-surface-2 hover:text-fg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/50', className)} {...rest}>
      <Icon name={icon} className="h-[18px] w-[18px]" />
    </button>
  )
}

/* ---------- Surfaces ---------- */
export function Card({ className, children, padded = true, ...rest }) {
  return <div className={cx('rounded-xl border border-line bg-surface', padded && 'p-5', className)} {...rest}>{children}</div>
}

export function CardHeader({ title, subtitle, action, className }) {
  return (
    <div className={cx('flex items-start justify-between gap-4 border-b border-line px-5 py-4', className)}>
      <div className="min-w-0">
        <h2 className="text-[15px] font-semibold text-fg">{title}</h2>
        {subtitle && <p className="mt-0.5 text-sm text-muted">{subtitle}</p>}
      </div>
      {action}
    </div>
  )
}

export function PageHeader({ title, subtitle, actions }) {
  return (
    <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-fg">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-muted">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  )
}

const BADGE_TONES = {
  neutral: 'bg-surface-2 text-muted border-line',
  info: 'bg-accent-soft text-accent-fg border-accent/20',
  ok: 'bg-ok-soft text-ok border-ok/20',
  bad: 'bg-bad-soft text-bad border-bad/20',
  warn: 'bg-warn-soft text-warn border-warn/20',
}
export function Badge({ tone = 'neutral', className, children, ...rest }) {
  return <span className={cx('inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-xs font-medium whitespace-nowrap', BADGE_TONES[tone], className)} {...rest}>{children}</span>
}

/* ---------- Forms ---------- */
const FIELD = 'w-full rounded-md border border-line bg-surface px-3 text-sm text-fg placeholder:text-subtle transition-colors focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/20 disabled:opacity-60'

export function Field({ label, error, hint, htmlFor, children, className }) {
  return (
    <div className={cx('space-y-1.5', className)}>
      {label && <label htmlFor={htmlFor} className="block text-sm font-medium text-fg">{label}</label>}
      {children}
      {error ? <p className="text-xs text-bad" role="alert">{error}</p> : hint && <p className="text-xs text-subtle">{hint}</p>}
    </div>
  )
}

export function Input({ className, invalid, ...rest }) {
  return <input className={cx(FIELD, 'h-9', invalid && 'border-bad focus:border-bad focus:ring-bad/20', className)} aria-invalid={invalid || undefined} {...rest} />
}

export function Textarea({ className, invalid, ...rest }) {
  return <textarea className={cx(FIELD, 'py-2', invalid && 'border-bad', className)} aria-invalid={invalid || undefined} {...rest} />
}

export function Select({ className, children, ...rest }) {
  return (
    <div className="relative">
      <select className={cx(FIELD, 'h-9 appearance-none pr-8', className)} {...rest}>{children}</select>
      <Icon name="chevronDown" className="pointer-events-none absolute right-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-subtle" />
    </div>
  )
}

export function Checkbox({ label, ...rest }) {
  return (
    <label className="inline-flex cursor-pointer items-center gap-2 text-sm text-fg">
      <input type="checkbox" className="h-4 w-4 rounded border-line accent-[var(--accent)]" {...rest} />
      {label}
    </label>
  )
}

/* ---------- Feedback ---------- */
export function Spinner({ className = 'h-5 w-5' }) {
  return (
    <svg className={cx('animate-spin', className)} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="12" r="9" stroke="currentColor" strokeOpacity="0.25" strokeWidth="3" />
      <path d="M21 12a9 9 0 0 0-9-9" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
    </svg>
  )
}

export function Loading({ label = 'Yuklanmoqda...', className }) {
  return (
    <div className={cx('flex items-center justify-center gap-3 py-16 text-sm text-muted', className)} role="status">
      <Spinner /> {label}
    </div>
  )
}

export function Skeleton({ className }) {
  return <div className={cx('skeleton', className)} />
}

export function TableSkeleton({ rows = 6, cols = 4 }) {
  return (
    <div className="space-y-3 p-5" role="status" aria-label="Yuklanmoqda">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="flex gap-4">
          {Array.from({ length: cols }).map((__, j) => <Skeleton key={j} className={cx('h-4', j === 1 ? 'flex-[3]' : 'flex-1')} />)}
        </div>
      ))}
    </div>
  )
}

export function EmptyState({ icon = 'list', title, description, action }) {
  return (
    <div className="flex flex-col items-center justify-center px-6 py-14 text-center">
      <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-full bg-surface-2 text-subtle">
        <Icon name={icon} className="h-5 w-5" />
      </div>
      <p className="font-medium text-fg">{title}</p>
      {description && <p className="mt-1 max-w-sm text-sm text-muted">{description}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  )
}

export function ErrorState({ message, onRetry }) {
  return (
    <div className="flex flex-col items-center justify-center px-6 py-14 text-center" role="alert">
      <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-full bg-bad-soft text-bad">
        <Icon name="x" className="h-5 w-5" />
      </div>
      <p className="font-medium text-fg">Ma'lumotni yuklab bo'lmadi</p>
      <p className="mt-1 max-w-sm text-sm text-muted">{message}</p>
      {onRetry && <Button variant="secondary" size="sm" className="mt-4" icon="reset" onClick={onRetry}>Qayta urinish</Button>}
    </div>
  )
}

export function Alert({ tone = 'info', children, className }) {
  const tones = { info: 'border-accent/25 bg-accent-soft text-accent-fg', bad: 'border-bad/25 bg-bad-soft text-bad', ok: 'border-ok/25 bg-ok-soft text-ok', warn: 'border-warn/25 bg-warn-soft text-warn' }
  return <div className={cx('rounded-lg border px-4 py-3 text-sm', tones[tone], className)} role={tone === 'bad' ? 'alert' : undefined}>{children}</div>
}

/* ---------- Table ---------- */
export function Table({ children, className }) {
  return (
    <div className="overflow-x-auto">
      <table className={cx('w-full border-collapse text-sm', className)}>{children}</table>
    </div>
  )
}
export function Th({ className, children, ...rest }) {
  return <th className={cx('border-b border-line bg-surface-2/60 px-4 py-2.5 text-left text-xs font-medium uppercase tracking-wide text-subtle whitespace-nowrap', className)} {...rest}>{children}</th>
}
export function Td({ className, children, ...rest }) {
  return <td className={cx('border-b border-line px-4 py-2.5 align-middle text-fg', className)} {...rest}>{children}</td>
}

/* ---------- Pagination ---------- */
export function Pagination({ page, numPages, onChange }) {
  if (!numPages || numPages <= 1) return null
  const pages = []
  const add = (p) => pages.push(p)
  for (let p = 1; p <= numPages; p++) {
    if (p === 1 || p === numPages || Math.abs(p - page) <= 1) add(p)
    else if (pages[pages.length - 1] !== '…') add('…')
  }
  const base = 'inline-flex h-8 min-w-8 items-center justify-center rounded-md px-2 text-sm transition-colors'
  return (
    <nav className="flex items-center justify-center gap-1 py-4" aria-label="Sahifalar">
      <button type="button" className={cx(base, 'text-muted hover:bg-surface-2 disabled:opacity-40')} disabled={page <= 1} onClick={() => onChange(page - 1)} aria-label="Oldingi sahifa">
        <Icon name="chevronLeft" />
      </button>
      {pages.map((p, i) => p === '…'
        ? <span key={`e${i}`} className="px-1 text-subtle">…</span>
        : <button type="button" key={p} onClick={() => onChange(p)} aria-current={p === page ? 'page' : undefined}
          className={cx(base, p === page ? 'bg-accent text-white' : 'text-muted hover:bg-surface-2 hover:text-fg')}>{p}</button>)}
      <button type="button" className={cx(base, 'text-muted hover:bg-surface-2 disabled:opacity-40')} disabled={page >= numPages} onClick={() => onChange(page + 1)} aria-label="Keyingi sahifa">
        <Icon name="chevronRight" />
      </button>
    </nav>
  )
}

/* ---------- Tabs ---------- */
export function Tabs({ tabs, value, onChange, className }) {
  return (
    <div className={cx('flex gap-1 overflow-x-auto border-b border-line', className)} role="tablist">
      {tabs.map((t) => (
        <button key={t.value} type="button" role="tab" aria-selected={value === t.value} onClick={() => onChange(t.value)}
          className={cx('-mb-px whitespace-nowrap border-b-2 px-3 py-2.5 text-sm font-medium transition-colors',
            value === t.value ? 'border-accent text-fg' : 'border-transparent text-muted hover:text-fg')}>
          {t.label}
          {t.count !== undefined && <span className="ml-1.5 rounded bg-surface-2 px-1.5 text-xs text-subtle">{t.count}</span>}
        </button>
      ))}
    </div>
  )
}

/* ---------- Modal ---------- */
export function Modal({ open, onClose, title, children, footer, size = 'md' }) {
  const ref = useRef(null)
  useEffect(() => {
    if (!open) return undefined
    const onKey = (e) => { if (e.key === 'Escape') onClose?.() }
    document.addEventListener('keydown', onKey)
    ref.current?.focus()
    return () => document.removeEventListener('keydown', onKey)
  }, [open, onClose])
  if (!open) return null
  const widths = { sm: 'max-w-sm', md: 'max-w-lg', lg: 'max-w-2xl' }
  return (
    <div className="fixed inset-0 z-[90] flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/40 backdrop-blur-[1px]" onClick={onClose} aria-hidden="true" />
      <div ref={ref} tabIndex={-1} role="dialog" aria-modal="true" aria-label={title}
        className={cx('animate-fade-in relative w-full rounded-xl border border-line bg-surface shadow-2xl outline-none', widths[size])}>
        <div className="flex items-center justify-between border-b border-line px-5 py-3.5">
          <h2 className="font-semibold text-fg">{title}</h2>
          <IconButton icon="close" label="Yopish" onClick={onClose} className="-mr-2 h-8 w-8" />
        </div>
        <div className="px-5 py-4">{children}</div>
        {footer && <div className="flex justify-end gap-2 border-t border-line px-5 py-3">{footer}</div>}
      </div>
    </div>
  )
}

/* ---------- Dropdown ---------- */
export function Dropdown({ trigger, children, align = 'right', className }) {
  const [open, setOpen] = useState(false)
  const ref = useRef(null)
  useEffect(() => {
    if (!open) return undefined
    const onDoc = (e) => { if (!ref.current?.contains(e.target)) setOpen(false) }
    const onKey = (e) => { if (e.key === 'Escape') setOpen(false) }
    document.addEventListener('mousedown', onDoc)
    document.addEventListener('keydown', onKey)
    return () => { document.removeEventListener('mousedown', onDoc); document.removeEventListener('keydown', onKey) }
  }, [open])
  return (
    <div className="relative" ref={ref}>
      {trigger({ open, toggle: () => setOpen((o) => !o) })}
      {open && (
        <div role="menu" onClick={() => setOpen(false)}
          className={cx('animate-fade-in absolute z-50 mt-2 min-w-48 overflow-hidden rounded-lg border border-line bg-surface py-1 shadow-xl', align === 'right' ? 'right-0' : 'left-0', className)}>
          {children}
        </div>
      )}
    </div>
  )
}

export function DropdownItem({ icon, to, onClick, children, danger }) {
  const classes = cx('flex w-full items-center gap-2.5 px-3 py-2 text-left text-sm transition-colors hover:bg-surface-2', danger ? 'text-bad' : 'text-fg')
  const content = <>{icon && <Icon name={icon} className="h-4 w-4 text-subtle" />}{children}</>
  if (to) return <Link role="menuitem" to={to} className={classes}>{content}</Link>
  return <button role="menuitem" type="button" onClick={onClick} className={classes}>{content}</button>
}

/* ---------- Misc ---------- */
export function Stat({ label, value, hint }) {
  return (
    <div>
      <p className="text-xs font-medium uppercase tracking-wide text-subtle">{label}</p>
      <p className="mt-1 text-2xl font-semibold tabular-nums text-fg">{value}</p>
      {hint && <p className="mt-0.5 text-xs text-muted">{hint}</p>}
    </div>
  )
}
