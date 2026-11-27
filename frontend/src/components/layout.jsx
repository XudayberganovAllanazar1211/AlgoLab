import { useEffect, useState } from 'react'
import { Link, Navigate, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import api from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'
import { Avatar } from './common'
import Icon from './icons'
import { Button, Dropdown, DropdownItem, IconButton, Loading, cx } from './ui'

const NAV = [
  { to: '/problems', label: 'Masalalar' },
  { to: '/contests', label: 'Musobaqalar' },
  { to: '/submissions', label: 'Yuborishlar' },
  { to: '/rankings', label: 'Reyting' },
]

export function Logo({ className }) {
  return (
    <Link to="/" className={cx('flex items-center gap-2 font-semibold tracking-tight text-fg', className)} aria-label="AlgoLab bosh sahifa">
      <span className="flex h-7 w-7 items-center justify-center rounded-md bg-accent font-mono text-[13px] font-bold text-white">A/</span>
      <span className="text-[17px]">Algo<span className="text-accent">Lab</span></span>
    </Link>
  )
}

function NotificationBell() {
  const [count, setCount] = useState(0)
  const location = useLocation()
  useEffect(() => {
    let alive = true
    const load = () => api.get('/notifications/unread-count/').then(({ data }) => alive && setCount(data.unread)).catch(() => {})
    load()
    const id = setInterval(load, 60000)
    return () => { alive = false; clearInterval(id) }
  }, [location.pathname])
  return (
    <Link to="/notifications" className="relative inline-flex h-9 w-9 items-center justify-center rounded-md text-muted hover:bg-surface-2 hover:text-fg" aria-label={`Bildirishnomalar${count ? `: ${count} ta yangi` : ''}`}>
      <Icon name="bell" className="h-[18px] w-[18px]" />
      {count > 0 && <span className="absolute right-1.5 top-1.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-bad px-1 text-[10px] font-semibold text-white">{count > 9 ? '9+' : count}</span>}
    </Link>
  )
}

export function Navbar() {
  const { user, logout } = useAuth()
  const { theme, toggle } = useTheme()
  const [open, setOpen] = useState(false)
  const navigate = useNavigate()
  const location = useLocation()
  useEffect(() => setOpen(false), [location.pathname])

  const linkClass = ({ isActive }) => cx('rounded-md px-3 py-1.5 text-sm font-medium transition-colors', isActive ? 'bg-surface-2 text-fg' : 'text-muted hover:text-fg')

  return (
    <header className="sticky top-0 z-40 border-b border-line bg-surface/85 backdrop-blur-md">
      <div className="mx-auto flex h-14 max-w-7xl items-center gap-6 px-4 sm:px-6">
        <Logo />
        <nav className="hidden items-center gap-1 md:flex" aria-label="Asosiy menyu">
          {NAV.map((item) => <NavLink key={item.to} to={item.to} className={linkClass}>{item.label}</NavLink>)}
        </nav>
        <div className="ml-auto flex items-center gap-1">
          <IconButton icon={theme === 'dark' ? 'sun' : 'moon'} label={theme === 'dark' ? "Yorug' mavzu" : "Qorong'i mavzu"} onClick={toggle} />
          {user ? (
            <>
              <NotificationBell />
              <Dropdown trigger={({ toggle: t, open: o }) => (
                <button type="button" onClick={t} aria-expanded={o} className="ml-1 flex items-center gap-2 rounded-md py-1 pl-1 pr-2 hover:bg-surface-2">
                  <Avatar user={user} size={28} />
                  <span className={cx('hidden text-sm font-medium sm:block', `rank-${user.rank_key}`)}>{user.username}</span>
                  <Icon name="chevronDown" className="h-4 w-4 text-subtle" />
                </button>
              )}>
                <div className="border-b border-line px-3 py-2">
                  <p className="text-sm font-medium text-fg">{user.username}</p>
                  <p className="text-xs text-muted">{user.rank} · {user.rating}</p>
                </div>
                <DropdownItem icon="user" to={`/users/${user.username}`}>Profil</DropdownItem>
                <DropdownItem icon="list" to={`/submissions?mine=1`}>Mening yuborishlarim</DropdownItem>
                <DropdownItem icon="settings" to="/settings">Sozlamalar</DropdownItem>
                {user.is_staff && <DropdownItem icon="plus" to="/contests/new">Musobaqa yaratish</DropdownItem>}
                {user.is_staff && <a href="/admin/" className="flex items-center gap-2.5 px-3 py-2 text-sm text-fg hover:bg-surface-2"><Icon name="shield" className="h-4 w-4 text-subtle" />Admin panel</a>}
                <div className="my-1 border-t border-line" />
                <DropdownItem icon="logout" danger onClick={async () => { await logout(); navigate('/') }}>Chiqish</DropdownItem>
              </Dropdown>
            </>
          ) : (
            <div className="hidden items-center gap-2 sm:flex">
              <Button variant="ghost" size="sm" to="/login">Kirish</Button>
              <Button size="sm" to="/register">Ro'yxatdan o'tish</Button>
            </div>
          )}
          <IconButton icon={open ? 'close' : 'menu'} label="Menyu" className="md:hidden" onClick={() => setOpen((o) => !o)} />
        </div>
      </div>
      {open && (
        <nav className="animate-fade-in border-t border-line bg-surface px-4 py-3 md:hidden" aria-label="Mobil menyu">
          <div className="flex flex-col gap-1">
            {NAV.map((item) => <NavLink key={item.to} to={item.to} className={linkClass}>{item.label}</NavLink>)}
            {!user && (
              <div className="mt-2 flex gap-2 border-t border-line pt-3">
                <Button variant="secondary" size="sm" to="/login" className="flex-1">Kirish</Button>
                <Button size="sm" to="/register" className="flex-1">Ro'yxatdan o'tish</Button>
              </div>
            )}
          </div>
        </nav>
      )}
    </header>
  )
}

export function Footer() {
  return (
    <footer className="mt-16 border-t border-line bg-surface">
      <div className="mx-auto grid max-w-7xl gap-8 px-4 py-10 sm:px-6 md:grid-cols-4">
        <div className="md:col-span-2">
          <Logo />
          <p className="mt-3 max-w-sm text-sm leading-relaxed text-muted">
            Algoritmik fikrlashni rivojlantirish uchun platforma: original masalalar, adolatli avtomatik tekshiruv va muntazam musobaqalar.
          </p>
        </div>
        <div>
          <p className="text-sm font-semibold text-fg">Platforma</p>
          <ul className="mt-3 space-y-2 text-sm text-muted">
            <li><Link className="hover:text-fg" to="/problems">Masalalar to'plami</Link></li>
            <li><Link className="hover:text-fg" to="/contests">Musobaqalar</Link></li>
            <li><Link className="hover:text-fg" to="/rankings">Reyting jadvali</Link></li>
            <li><Link className="hover:text-fg" to="/submissions">So'nggi yuborishlar</Link></li>
          </ul>
        </div>
        <div>
          <p className="text-sm font-semibold text-fg">Ma'lumot</p>
          <ul className="mt-3 space-y-2 text-sm text-muted">
            <li><Link className="hover:text-fg" to="/help">Qo'llanma va qoidalar</Link></li>
            <li><Link className="hover:text-fg" to="/help#verdicts">Natijalar izohi</Link></li>
            <li><Link className="hover:text-fg" to="/help#rating">Reyting tizimi</Link></li>
            <li><Link className="hover:text-fg" to="/register">Hisob yaratish</Link></li>
          </ul>
        </div>
      </div>
      <div className="border-t border-line">
        <div className="mx-auto flex max-w-7xl flex-col gap-2 px-4 py-4 text-xs text-subtle sm:flex-row sm:justify-between sm:px-6">
          <p>© {new Date().getFullYear()} AlgoLab. Barcha huquqlar himoyalangan.</p>
          <p>Python 3 · C++17 · Docker asosidagi izolyatsiyalangan tekshiruv</p>
        </div>
      </div>
    </footer>
  )
}

export function Layout() {
  return (
    <div className="flex min-h-screen flex-col">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded focus:bg-surface focus:px-3 focus:py-2">Asosiy kontentga o'tish</a>
      <Navbar />
      <main id="main" className="flex-1">
        <Outlet />
      </main>
      <Footer />
    </div>
  )
}

export function Container({ children, className }) {
  return <div className={cx('mx-auto w-full max-w-7xl px-4 py-8 sm:px-6', className)}>{children}</div>
}

export function RequireAuth({ children, staff = false }) {
  const { user, loading } = useAuth()
  const location = useLocation()
  if (loading) return <Loading />
  if (!user) return <Navigate to={`/login?next=${encodeURIComponent(location.pathname + location.search)}`} replace />
  if (staff && !user.is_staff) return <Navigate to="/" replace />
  return children
}
