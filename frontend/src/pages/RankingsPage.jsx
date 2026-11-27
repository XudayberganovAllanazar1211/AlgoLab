import { useEffect, useState } from 'react'
import { Avatar, UserLink } from '../components/common'
import Icon from '../components/icons'
import { Container } from '../components/layout'
import { Card, Checkbox, EmptyState, ErrorState, Input, PageHeader, Pagination, Table, TableSkeleton, Td, Th } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { useDebounced, useDocumentTitle, useFetch, useQueryState } from '../lib/hooks'

const LADDER = [
  ['grandmaster', 'Grossmeyster', '2400+'], ['master', 'Usta', '2100–2399'], ['candidate', 'Nomzod usta', '1900–2099'],
  ['expert', 'Mutaxassis', '1600–1899'], ['specialist', 'Tajribali', '1400–1599'], ['pupil', "O'quvchi", '1200–1399'], ['newbie', 'Yangi boshlovchi', '< 1200'],
]

export default function RankingsPage() {
  useDocumentTitle('Reyting')
  const { user } = useAuth()
  const [query, setQuery] = useQueryState({ q: '', rated: '', page: '1' })
  const [search, setSearch] = useState(query.q)
  const debounced = useDebounced(search)
  useEffect(() => { if (debounced !== query.q) setQuery({ q: debounced.trim() }) }, [debounced]) // eslint-disable-line react-hooks/exhaustive-deps
  const { data, loading, error, reload } = useFetch('/rankings/', { ...query, page_size: 50 })

  return (
    <Container>
      <PageHeader title="Reyting jadvali" subtitle="Reyting faqat reytingli musobaqalar natijasida, Elo asosidagi formula bilan o'zgaradi." />
      <div className="grid gap-6 lg:grid-cols-[1fr_240px]">
        <div className="min-w-0">
          <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center">
            <div className="relative flex-1">
              <Icon name="search" className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-subtle" />
              <Input className="pl-9" placeholder="Foydalanuvchini qidirish..." value={search} onChange={(e) => setSearch(e.target.value)} aria-label="Foydalanuvchini qidirish" />
            </div>
            <Checkbox label="Faqat reytinglilar" checked={query.rated === '1'} onChange={(e) => setQuery({ rated: e.target.checked ? '1' : '' })} />
          </div>
          <Card padded={false} className="overflow-hidden">
            {loading ? <TableSkeleton cols={5} rows={10} /> : error ? <ErrorState message={error} onRetry={reload} /> : !data.results.length ? (
              <EmptyState icon="users" title="Foydalanuvchi topilmadi" />
            ) : (
              <Table>
                <thead><tr><Th className="w-16 text-center">#</Th><Th>Foydalanuvchi</Th><Th className="hidden md:table-cell">Unvon</Th><Th className="text-right">Reyting</Th><Th className="hidden text-right sm:table-cell">Musobaqalar</Th><Th className="text-right">Yechilgan</Th></tr></thead>
                <tbody>
                  {data.results.map((u) => (
                    <tr key={u.username} className={user?.username === u.username ? 'bg-accent-soft/60' : 'hover:bg-surface-2/60'}>
                      <Td className="text-center font-mono tabular-nums text-muted">{u.position}</Td>
                      <Td>
                        <div className="flex items-center gap-3">
                          <Avatar user={u} size={28} />
                          <div className="min-w-0">
                            <UserLink user={u} />
                            {u.full_name && <p className="truncate text-xs text-subtle">{u.full_name}</p>}
                          </div>
                        </div>
                      </Td>
                      <Td className={`hidden md:table-cell rank-${u.rank_key}`}>{u.rank}</Td>
                      <Td className="text-right font-semibold tabular-nums">{u.rating ?? <span className="font-normal text-subtle">—</span>}</Td>
                      <Td className="hidden text-right tabular-nums text-muted sm:table-cell">{u.contests}</Td>
                      <Td className="text-right tabular-nums text-muted">{u.solved}</Td>
                    </tr>
                  ))}
                </tbody>
              </Table>
            )}
          </Card>
          {data && <Pagination page={data.page} numPages={data.num_pages} onChange={(page) => setQuery({ page })} />}
        </div>
        <aside>
          <Card>
            <h2 className="text-sm font-semibold text-fg">Unvonlar</h2>
            <ul className="mt-3 space-y-2 text-sm">
              {LADDER.map(([key, title, range]) => (
                <li key={key} className="flex justify-between gap-2"><span className={`font-medium rank-${key}`}>{title}</span><span className="tabular-nums text-subtle">{range}</span></li>
              ))}
            </ul>
            <p className="mt-4 border-t border-line pt-3 text-xs leading-relaxed text-muted">Boshlang'ich reyting — 1400. Birinchi reytingli musobaqagacha foydalanuvchi "Reytingsiz" hisoblanadi.</p>
          </Card>
        </aside>
      </div>
    </Container>
  )
}
