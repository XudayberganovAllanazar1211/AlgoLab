import { Link, useParams } from 'react-router-dom'
import { Avatar } from '../components/common'
import Icon from '../components/icons'
import { Container } from '../components/layout'
import RatingChart, { RatingTable } from '../components/RatingChart'
import { Badge, Button, Card, CardHeader, EmptyState, ErrorState, Loading, Stat, Table, Td, Th } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { formatDate, formatRelative } from '../lib/format'
import { useDocumentTitle, useFetch } from '../lib/hooks'
import { VERDICTS } from '../lib/verdicts'
import { SubmissionsTable } from './SubmissionsPage'

const BAR = { AC: 'bg-ok', WA: 'bg-bad', TLE: 'bg-warn', MLE: 'bg-warn/70', RE: 'bg-bad/70', CE: 'bg-subtle', SE: 'bg-subtle/60', PENDING: 'bg-accent/50', RUNNING: 'bg-accent' }

function VerdictBreakdown({ byVerdict, total }) {
  const entries = Object.entries(byVerdict).sort((a, b) => b[1] - a[1])
  if (!total) return <p className="text-sm text-subtle">Hali yuborishlar yo'q.</p>
  return (
    <div>
      <div className="flex h-2.5 overflow-hidden rounded-full bg-surface-2">
        {entries.map(([v, n]) => <div key={v} className={BAR[v] || 'bg-subtle'} style={{ width: `${(100 * n) / total}%` }} title={`${VERDICTS[v]?.label}: ${n}`} />)}
      </div>
      <ul className="mt-3 grid grid-cols-2 gap-x-4 gap-y-1.5 text-sm">
        {entries.map(([v, n]) => (
          <li key={v} className="flex items-center justify-between gap-2">
            <span className="flex items-center gap-2 text-muted"><span className={`h-2 w-2 rounded-full ${BAR[v] || 'bg-subtle'}`} />{VERDICTS[v]?.label || v}</span>
            <span className="tabular-nums text-fg">{n}</span>
          </li>
        ))}
      </ul>
    </div>
  )
}

export default function ProfilePage() {
  const { username } = useParams()
  const { user } = useAuth()
  const { data: p, loading, error, status, reload } = useFetch(`/users/${username}/`)
  useDocumentTitle(p?.username || username)

  if (loading) return <Loading />
  if (error) return <Container><Card>{status === 404 ? <ErrorState message="Bunday foydalanuvchi mavjud emas." /> : <ErrorState message={error} onRetry={reload} />}</Card></Container>
  const own = user?.username === p.username
  const s = p.stats

  return (
    <Container className="space-y-6">
      <Card className="flex flex-col gap-6 md:flex-row md:items-center">
        <Avatar user={p} size={88} className="shrink-0" />
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className={`text-2xl font-semibold rank-${p.rank_key}`}>{p.username}</h1>
            <Badge className={`rank-${p.rank_key}`}>{p.rank}</Badge>
            {p.is_staff && <Badge tone="info">Administrator</Badge>}
          </div>
          {p.full_name && <p className="mt-0.5 text-fg">{p.full_name}</p>}
          <div className="mt-2 flex flex-wrap gap-x-5 gap-y-1 text-sm text-muted">
            {(p.city || p.country) && <span>{[p.city, p.country].filter(Boolean).join(', ')}</span>}
            {p.organization && <span>{p.organization}</span>}
            <span className="inline-flex items-center gap-1"><Icon name="calendar" className="h-3.5 w-3.5" />Ro'yxatdan o'tgan: {formatDate(p.date_joined, { time: false })}</span>
            {p.last_login && <span>Oxirgi faollik: {formatRelative(p.last_login)}</span>}
          </div>
          {p.bio && <p className="mt-3 max-w-2xl text-sm leading-relaxed text-muted">{p.bio}</p>}
        </div>
        <div className="flex gap-8 md:border-l md:border-line md:pl-8">
          <Stat label="Reyting" value={p.rated_contests ? p.rating : '—'} hint={p.rated_contests ? `eng yuqori: ${p.max_rating}` : 'reytingsiz'} />
          {own && <div className="self-center"><Button variant="secondary" size="sm" icon="settings" to="/settings">Tahrirlash</Button></div>}
        </div>
      </Card>

      <div className="grid grid-cols-2 gap-px overflow-hidden rounded-xl border border-line bg-line md:grid-cols-5">
        {[['Yechilgan', s.solved], ['Urinilgan', s.attempted], ['Yuborishlar', s.submissions], ['Qabul qilingan', s.accepted], ['Musobaqalar', s.contests]].map(([l, v]) => (
          <div key={l} className="bg-surface p-5"><Stat label={l} value={v} /></div>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card padded={false} className="lg:col-span-2">
          <CardHeader title="Reyting tarixi" subtitle={p.rating_history.length ? `${p.rating_history.length} ta reytingli musobaqa` : undefined} />
          {p.rating_history.length ? <div className="p-4"><RatingChart history={p.rating_history} /></div>
            : <EmptyState icon="chart" title="Reytingli musobaqalarda qatnashmagan" description="Birinchi reytingli raunddan so'ng grafik shu yerda paydo bo'ladi." />}
          {p.rating_history.length > 0 && <div className="border-t border-line"><RatingTable history={p.rating_history} /></div>}
        </Card>
        <div className="space-y-6">
          <Card>
            <h2 className="mb-4 text-[15px] font-semibold text-fg">Yuborishlar statistikasi</h2>
            <VerdictBreakdown byVerdict={s.by_verdict} total={s.submissions} />
            {Object.keys(s.by_language).length > 0 && (
              <div className="mt-5 border-t border-line pt-4">
                <p className="mb-2 text-xs font-medium uppercase tracking-wide text-subtle">Tillar</p>
                <ul className="space-y-1 text-sm">
                  {Object.entries(s.by_language).map(([lang, n]) => <li key={lang} className="flex justify-between"><span className="text-muted">{lang}</span><span className="tabular-nums">{n}</span></li>)}
                </ul>
              </div>
            )}
          </Card>
          <Card>
            <h2 className="mb-3 text-[15px] font-semibold text-fg">Yechilgan masalalar</h2>
            {p.solved_problems.length ? (
              <div className="flex flex-wrap gap-1.5">
                {p.solved_problems.map((code) => <Link key={code} to={`/problems/${code}`} className="rounded bg-ok-soft px-2 py-0.5 font-mono text-xs text-ok hover:underline">{code}</Link>)}
              </div>
            ) : <p className="text-sm text-subtle">Hali yechilgan masalalar yo'q.</p>}
          </Card>
        </div>
      </div>

      <Card padded={false} className="overflow-hidden">
        <CardHeader title="Musobaqalardagi ishtirok" />
        {p.contests.length ? (
          <Table>
            <thead><tr><Th>Musobaqa</Th><Th className="hidden sm:table-cell">Sana</Th><Th className="text-right">O'rin</Th><Th className="text-right">Ball</Th><Th className="text-right">Yechilgan</Th></tr></thead>
            <tbody>
              {p.contests.map((c) => (
                <tr key={`${c.contest_id}-${c.is_virtual}`}>
                  <Td><Link to={`/contests/${c.contest_id}/standings`} className="hover:text-accent">{c.title}</Link>{c.is_virtual && <Badge className="ml-2">virtual</Badge>}</Td>
                  <Td className="hidden text-muted sm:table-cell">{formatDate(c.start_time, { time: false })}</Td>
                  <Td className="text-right tabular-nums">{c.rank ?? '—'}</Td>
                  <Td className="text-right tabular-nums">{c.score ?? '—'}</Td>
                  <Td className="text-right tabular-nums text-muted">{c.solved ?? '—'}</Td>
                </tr>
              ))}
            </tbody>
          </Table>
        ) : <EmptyState icon="trophy" title="Musobaqalarda qatnashmagan" />}
      </Card>

      <Card padded={false} className="overflow-hidden">
        <CardHeader title="So'nggi yuborishlar" action={<Button variant="ghost" size="sm" to={`/submissions?user=${p.username}`}>Barchasi</Button>} />
        {p.recent_submissions.length ? <SubmissionsTable rows={p.recent_submissions} /> : <EmptyState icon="send" title="Yuborishlar yo'q" />}
      </Card>
    </Container>
  )
}
