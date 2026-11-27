import { Link } from 'react-router-dom'
import { ContestStatusBadge, Countdown } from '../components/common'
import Icon from '../components/icons'
import { Container } from '../components/layout'
import { Badge, Button, Card, CardHeader, EmptyState, ErrorState, PageHeader, Pagination, Table, TableSkeleton, Td, Th } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { formatDate, formatMinutes } from '../lib/format'
import { useDocumentTitle, useFetch, useQueryState } from '../lib/hooks'

function ActiveContestCard({ c }) {
  return (
    <Link to={`/contests/${c.id}`} className="group block rounded-xl border border-line bg-surface p-5 transition-colors hover:border-accent/50">
      <div className="flex items-start justify-between gap-3">
        <h3 className="font-semibold text-fg group-hover:text-accent">{c.title}</h3>
        <ContestStatusBadge status={c.status} />
      </div>
      <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
        <div>
          <p className="text-xs text-subtle">{c.status === 'running' ? 'Tugashiga' : 'Boshlanishiga'}</p>
          <Countdown target={c.status === 'running' ? c.end_time : c.start_time} className="text-lg font-semibold text-fg" />
        </div>
        <div>
          <p className="text-xs text-subtle">Davomiyligi</p>
          <p className="text-fg">{formatMinutes(c.duration_minutes)}</p>
        </div>
      </div>
      <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted">
        <span className="inline-flex items-center gap-1"><Icon name="calendar" className="h-3.5 w-3.5" />{formatDate(c.start_time)}</span>
        <span className="inline-flex items-center gap-1"><Icon name="users" className="h-3.5 w-3.5" />{c.participant_count} ishtirokchi</span>
        {c.is_rated && <Badge tone="info">Reytingli</Badge>}
        {c.is_registered && <Badge tone="ok">Ro'yxatdasiz</Badge>}
      </div>
    </Link>
  )
}

export default function ContestsPage() {
  useDocumentTitle('Musobaqalar')
  const { user } = useAuth()
  const [query, setQuery] = useQueryState({ page: '1' })
  const running = useFetch('/contests/', { status: 'running', page_size: 20 })
  const upcoming = useFetch('/contests/', { status: 'upcoming', page_size: 20 })
  const past = useFetch('/contests/', { status: 'finished', page: query.page, page_size: 15 })
  const active = [...(running.data?.results || []), ...(upcoming.data?.results || [])]

  return (
    <Container className="space-y-8">
      <PageHeader title="Musobaqalar" subtitle="Codeforces uslubidagi ballar: vaqt o'tishi bilan masala qiymati kamayadi, noto'g'ri urinishlar jarimaga olib keladi."
        actions={user?.is_staff && <Button icon="plus" to="/contests/new">Musobaqa yaratish</Button>} />

      <section>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-subtle">Joriy va kelgusi</h2>
        {running.loading || upcoming.loading ? <Card><TableSkeleton rows={3} cols={3} /></Card>
          : running.error ? <Card><ErrorState message={running.error} onRetry={running.reload} /></Card>
            : active.length ? <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">{active.map((c) => <ActiveContestCard key={c.id} c={c} />)}</div>
              : <Card><EmptyState icon="trophy" title="Hozircha rejalashtirilgan musobaqalar yo'q" description="O'tgan musobaqalarda virtual ishtirok etib mashq qilishingiz mumkin." /></Card>}
      </section>

      <Card padded={false} className="overflow-hidden">
        <CardHeader title="O'tgan musobaqalar" subtitle="Natijalarni ko'ring yoki virtual ishtirok eting" />
        {past.loading ? <TableSkeleton cols={4} /> : past.error ? <ErrorState message={past.error} onRetry={past.reload} />
          : !past.data?.results?.length ? <EmptyState icon="flag" title="O'tgan musobaqalar yo'q" /> : (
            <Table>
              <thead><tr><Th>Nomi</Th><Th className="hidden sm:table-cell">Boshlangan</Th><Th className="hidden md:table-cell">Davomiyligi</Th><Th className="text-right">Ishtirokchilar</Th><Th /></tr></thead>
              <tbody>
                {past.data.results.map((c) => (
                  <tr key={c.id} className="hover:bg-surface-2/60">
                    <Td>
                      <Link to={`/contests/${c.id}`} className="font-medium hover:text-accent">{c.title}</Link>
                      {c.is_rated && <Badge tone="info" className="ml-2">Reytingli</Badge>}
                    </Td>
                    <Td className="hidden whitespace-nowrap text-muted sm:table-cell">{formatDate(c.start_time)}</Td>
                    <Td className="hidden text-muted md:table-cell">{formatMinutes(c.duration_minutes)}</Td>
                    <Td className="text-right tabular-nums text-muted">{c.participant_count}</Td>
                    <Td className="text-right"><Link to={`/contests/${c.id}/standings`} className="text-sm text-accent hover:underline">Natijalar</Link></Td>
                  </tr>
                ))}
              </tbody>
            </Table>
          )}
      </Card>
      {past.data && <Pagination page={past.data.page} numPages={past.data.num_pages} onChange={(page) => setQuery({ page })} />}
    </Container>
  )
}
