import { Link } from 'react-router-dom'
import api from '../api/client'
import Icon from '../components/icons'
import { Container } from '../components/layout'
import { Button, Card, EmptyState, ErrorState, PageHeader, Pagination, TableSkeleton, cx } from '../components/ui'
import { formatRelative } from '../lib/format'
import { useDocumentTitle, useFetch, useQueryState } from '../lib/hooks'

const ICONS = { contest: 'trophy', rating: 'chart', announcement: 'bell', system: 'shield' }

export default function NotificationsPage() {
  useDocumentTitle('Bildirishnomalar')
  const [query, setQuery] = useQueryState({ page: '1' })
  const { data, loading, error, reload } = useFetch('/notifications/', { page: query.page })
  const markAll = async () => { await api.post('/notifications/read-all/'); reload(true) }
  const markOne = async (id) => { await api.post(`/notifications/${id}/read/`); reload(true) }

  return (
    <Container className="max-w-3xl">
      <PageHeader title="Bildirishnomalar" actions={data?.results?.some((n) => !n.is_read) && <Button variant="secondary" size="sm" icon="check" onClick={markAll}>Barchasini o'qilgan deb belgilash</Button>} />
      <Card padded={false} className="overflow-hidden">
        {loading ? <TableSkeleton cols={1} rows={5} /> : error ? <ErrorState message={error} onRetry={reload} /> : !data.results.length ? (
          <EmptyState icon="bell" title="Bildirishnomalar yo'q" description="Musobaqa va reyting yangiliklari shu yerda paydo bo'ladi." />
        ) : (
          <ul className="divide-y divide-line">
            {data.results.map((n) => (
              <li key={n.id} className={cx('flex gap-4 px-5 py-4', !n.is_read && 'bg-accent-soft/40')}>
                <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-surface-2 text-muted"><Icon name={ICONS[n.kind] || 'bell'} /></div>
                <div className="min-w-0 flex-1">
                  <div className="flex items-start justify-between gap-3">
                    <p className="font-medium text-fg">{n.link ? <Link to={n.link} onClick={() => !n.is_read && markOne(n.id)} className="hover:text-accent">{n.title}</Link> : n.title}</p>
                    <span className="shrink-0 text-xs text-subtle">{formatRelative(n.created_at)}</span>
                  </div>
                  {n.message && <p className="mt-0.5 text-sm text-muted">{n.message}</p>}
                  {!n.is_read && <button type="button" onClick={() => markOne(n.id)} className="mt-1 text-xs text-accent hover:underline">O'qilgan deb belgilash</button>}
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>
      {data && <Pagination page={data.page} numPages={data.num_pages} onChange={(page) => setQuery({ page })} />}
    </Container>
  )
}
