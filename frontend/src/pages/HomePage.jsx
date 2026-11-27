import { Link } from 'react-router-dom'
import { ContestStatusBadge, Countdown, DifficultyTag, UserLink, VerdictBadge } from '../components/common'
import Icon from '../components/icons'
import { Button, Card, CardHeader, EmptyState, ErrorState, Skeleton } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { formatDate, formatNumber, formatRelative } from '../lib/format'
import { useDocumentTitle, useFetch } from '../lib/hooks'
import { languageLabel } from '../lib/verdicts'

function LiveFeed() {
  const { data, loading } = useFetch('/submissions/', { page_size: 6 }, { interval: 15000 })
  const rows = data?.results || []
  return (
    <div className="overflow-hidden rounded-xl border border-line bg-surface shadow-[0_20px_60px_-30px_rgba(37,99,235,0.35)]">
      <div className="flex items-center justify-between border-b border-line px-4 py-3">
        <div className="flex items-center gap-2 text-sm font-medium text-fg">
          <span className="relative flex h-2 w-2"><span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-ok opacity-60" /><span className="relative inline-flex h-2 w-2 rounded-full bg-ok" /></span>
          Jonli tekshiruv navbati
        </div>
        <Link to="/submissions" className="text-xs text-muted hover:text-fg">Barchasi</Link>
      </div>
      <ul className="divide-y divide-line">
        {loading && !rows.length && Array.from({ length: 6 }).map((_, i) => <li key={i} className="px-4 py-3"><Skeleton className="h-4" /></li>)}
        {!loading && !rows.length && <li className="px-4 py-10 text-center text-sm text-muted">Hali yuborishlar yo'q</li>}
        {rows.map((s) => (
          <li key={s.id} className="flex items-center gap-3 px-4 py-2.5 text-sm">
            <Link to={`/submissions/${s.id}`} className="w-12 shrink-0 font-mono text-xs text-subtle hover:text-fg">#{s.id}</Link>
            <div className="min-w-0 flex-1">
              <div className="truncate"><UserLink user={s.user} /> <span className="text-subtle">·</span> <Link to={`/problems/${s.problem.code}`} className="text-muted hover:text-fg">{s.problem.code}</Link></div>
              <div className="text-xs text-subtle">{languageLabel(s.language)} · {formatRelative(s.created_at)}</div>
            </div>
            <VerdictBadge verdict={s.verdict} short />
          </li>
        ))}
      </ul>
    </div>
  )
}

export default function HomePage() {
  useDocumentTitle(null)
  const { user } = useAuth()
  const { data, loading, error, reload } = useFetch('/stats/home/')
  const announcements = useFetch('/announcements/', { global: 1, page_size: 3 })
  const stats = data?.stats

  return (
    <div>
      {/* Hero */}
      <section className="relative overflow-hidden border-b border-line">
        <div className="grid-bg pointer-events-none absolute inset-0 opacity-50 [mask-image:radial-gradient(ellipse_at_top_left,black_20%,transparent_70%)]" />
        <div className="relative mx-auto grid max-w-7xl items-center gap-12 px-4 py-14 sm:px-6 md:py-20 lg:grid-cols-[1.1fr_0.9fr]">
          <div className="animate-fade-in">
            <p className="mb-4 inline-flex items-center gap-2 rounded-full border border-line bg-surface px-3 py-1 text-xs font-medium text-muted">
              <span className="font-mono text-accent">{'>'}_</span> Python 3 va C++17 qo'llab-quvvatlanadi
            </p>
            <h1 className="text-4xl font-semibold leading-[1.1] tracking-tight text-fg sm:text-5xl">
              Algoritmlarni yeching.<br />Raqobatlashing. <span className="text-accent">O'sing.</span>
            </h1>
            <p className="mt-5 max-w-xl text-base leading-relaxed text-muted sm:text-lg">
              AlgoLab — o'zbek tilidagi sport dasturlash platformasi. Original masalalarni yeching, kodingizni izolyatsiyalangan muhitda soniyalar ichida tekshiring va reytingli musobaqalarda kuchingizni sinang.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Button size="lg" to={user ? '/problems' : '/register'} icon="arrowRight">{user ? 'Yechishni davom ettirish' : 'Boshlash'}</Button>
              <Button size="lg" variant="secondary" to="/problems">Masalalarni ko'rish</Button>
            </div>
            <dl className="mt-10 grid max-w-lg grid-cols-3 gap-6">
              {[['Masalalar', stats?.problems], ['Foydalanuvchilar', stats?.users], ['Yuborishlar', stats?.submissions]].map(([label, value]) => (
                <div key={label}>
                  <dt className="text-xs uppercase tracking-wide text-subtle">{label}</dt>
                  <dd className="mt-1 text-2xl font-semibold tabular-nums text-fg">{loading ? <Skeleton className="h-7 w-16" /> : formatNumber(value ?? 0)}</dd>
                </div>
              ))}
            </dl>
          </div>
          <div className="animate-fade-in [animation-delay:80ms]"><LiveFeed /></div>
        </div>
      </section>

      <div className="mx-auto max-w-7xl space-y-8 px-4 py-10 sm:px-6">
        {error && <Card><ErrorState message={error} onRetry={reload} /></Card>}

        <div className="grid gap-6 lg:grid-cols-3">
          {/* Recent problems */}
          <Card padded={false} className="lg:col-span-2">
            <CardHeader title="Yangi masalalar" subtitle="Masalalar to'plamiga so'nggi qo'shilganlar" action={<Button variant="ghost" size="sm" to="/problems">Barchasi</Button>} />
            {loading ? (
              <div className="space-y-3 p-5">{Array.from({ length: 5 }).map((_, i) => <Skeleton key={i} className="h-5" />)}</div>
            ) : data?.recent_problems?.length ? (
              <ul className="divide-y divide-line">
                {data.recent_problems.map((p) => (
                  <li key={p.code}>
                    <Link to={`/problems/${p.code}`} className="flex items-center gap-4 px-5 py-3 transition-colors hover:bg-surface-2">
                      <span className="w-14 font-mono text-sm text-subtle">{p.code}</span>
                      <span className="min-w-0 flex-1">
                        <span className="block truncate font-medium text-fg">{p.title}</span>
                        <span className="block truncate text-xs text-muted">{p.tags.join(' · ')}</span>
                      </span>
                      <DifficultyTag difficulty={p.difficulty} level={p.level} />
                    </Link>
                  </li>
                ))}
              </ul>
            ) : <EmptyState title="Masalalar hali qo'shilmagan" />}
          </Card>

          {/* Upcoming contests */}
          <Card padded={false}>
            <CardHeader title="Musobaqalar" subtitle="Joriy va yaqinlashayotgan" action={<Button variant="ghost" size="sm" to="/contests">Barchasi</Button>} />
            {loading ? (
              <div className="space-y-4 p-5">{Array.from({ length: 3 }).map((_, i) => <Skeleton key={i} className="h-12" />)}</div>
            ) : data?.upcoming_contests?.length ? (
              <ul className="divide-y divide-line">
                {data.upcoming_contests.map((c) => (
                  <li key={c.id}>
                    <Link to={`/contests/${c.id}`} className="block px-5 py-4 transition-colors hover:bg-surface-2">
                      <div className="flex items-center justify-between gap-2">
                        <span className="truncate font-medium text-fg">{c.title}</span>
                        <ContestStatusBadge status={c.status} />
                      </div>
                      <div className="mt-1.5 flex items-center justify-between text-xs text-muted">
                        <span>{formatDate(c.start_time)}</span>
                        <span className="flex shrink-0 items-center gap-1 whitespace-nowrap">
                          <Icon name="clock" className="h-3.5 w-3.5" />
                          {c.status === 'upcoming' ? <Countdown target={c.start_time} /> : <>tugashiga <Countdown target={c.end_time} /></>}
                        </span>
                      </div>
                    </Link>
                  </li>
                ))}
              </ul>
            ) : <EmptyState icon="trophy" title="Rejalashtirilgan musobaqalar yo'q" description="Yangi raundlar e'lon qilinganda shu yerda ko'rinadi." />}
          </Card>
        </div>

        {/* Statistics */}
        <section aria-label="Platforma statistikasi" className="grid grid-cols-2 gap-px overflow-hidden rounded-xl border border-line bg-line sm:grid-cols-5">
          {[
            ['Masalalar', stats?.problems, 'code'],
            ['Foydalanuvchilar', stats?.users, 'users'],
            ['Yuborishlar', stats?.submissions, 'send'],
            ['Qabul qilingan', stats?.accepted, 'check'],
            ['Musobaqalar', stats?.contests, 'trophy'],
          ].map(([label, value, icon]) => (
            <div key={label} className="bg-surface p-5">
              <div className="flex items-center gap-2 text-xs font-medium uppercase tracking-wide text-subtle"><Icon name={icon} className="h-3.5 w-3.5" />{label}</div>
              <div className="mt-2 text-2xl font-semibold tabular-nums text-fg">{loading ? <Skeleton className="h-7 w-14" /> : formatNumber(value ?? 0)}</div>
            </div>
          ))}
        </section>

        <div className="grid gap-6 lg:grid-cols-3">
          {/* Topics */}
          <Card className="lg:col-span-2">
            <h2 className="text-[15px] font-semibold text-fg">Mashhur mavzular</h2>
            <p className="mt-0.5 text-sm text-muted">Mavzu bo'yicha masalalarni tanlang va bilimingizni bosqichma-bosqich mustahkamlang.</p>
            <div className="mt-4 flex flex-wrap gap-2">
              {loading && Array.from({ length: 8 }).map((_, i) => <Skeleton key={i} className="h-8 w-28" />)}
              {data?.popular_tags?.map((t) => (
                <Link key={t.slug} to={`/problems?tags=${t.slug}`} className="group inline-flex items-center gap-2 rounded-lg border border-line bg-surface px-3 py-1.5 text-sm text-fg transition-colors hover:border-accent/50 hover:bg-accent-soft">
                  {t.name}
                  <span className="rounded bg-surface-2 px-1.5 text-xs tabular-nums text-subtle group-hover:bg-surface">{t.count}</span>
                </Link>
              ))}
            </div>
          </Card>

          {/* Top users */}
          <Card padded={false}>
            <CardHeader title="Eng yaxshi ishtirokchilar" action={<Button variant="ghost" size="sm" to="/rankings">Reyting</Button>} />
            {data?.top_users?.length ? (
              <ol className="divide-y divide-line">
                {data.top_users.map((u, i) => (
                  <li key={u.username} className="flex items-center gap-3 px-5 py-2.5 text-sm">
                    <span className="w-5 text-right font-mono text-subtle">{i + 1}</span>
                    <UserLink user={u} className="flex-1 truncate" />
                    <span className="font-mono tabular-nums text-muted">{u.rating}</span>
                  </li>
                ))}
              </ol>
            ) : !loading && <EmptyState icon="chart" title="Reytingli foydalanuvchilar hali yo'q" description="Birinchi reytingli musobaqadan so'ng jadval to'ladi." />}
          </Card>
        </div>

        {announcements.data?.results?.length > 0 && (
          <Card padded={false}>
            <CardHeader title="E'lonlar" />
            <ul className="divide-y divide-line">
              {announcements.data.results.map((a) => (
                <li key={a.id} className="px-5 py-4">
                  <div className="flex items-baseline justify-between gap-4">
                    <p className="font-medium text-fg">{a.title}</p>
                    <span className="shrink-0 text-xs text-subtle">{formatDate(a.created_at, { time: false })}</span>
                  </div>
                  <p className="mt-1 text-sm leading-relaxed text-muted">{a.body}</p>
                </li>
              ))}
            </ul>
          </Card>
        )}

        {!user && (
          <section className="flex flex-col items-start justify-between gap-6 rounded-xl border border-line bg-surface p-8 md:flex-row md:items-center">
            <div>
              <h2 className="text-xl font-semibold text-fg">Birinchi masalangizni bugun yeching</h2>
              <p className="mt-1 text-sm text-muted">Ro'yxatdan o'tish bepul. Yechimlaringiz tarixi, reyting va statistika profilingizda saqlanadi.</p>
            </div>
            <div className="flex gap-3">
              <Button to="/register">Hisob yaratish</Button>
              <Button variant="secondary" to="/login">Kirish</Button>
            </div>
          </section>
        )}
      </div>
    </div>
  )
}
