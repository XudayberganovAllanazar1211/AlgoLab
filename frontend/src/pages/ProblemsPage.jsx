import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Container } from '../components/layout'
import { DifficultyTag } from '../components/common'
import Icon from '../components/icons'
import { Button, Card, EmptyState, ErrorState, Input, PageHeader, Pagination, Select, Table, TableSkeleton, Td, Th, cx } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { formatNumber } from '../lib/format'
import { useDebounced, useDocumentTitle, useFetch, useQueryState } from '../lib/hooks'

const DEFAULTS = { q: '', level: '', tags: '', status: '', ordering: 'code', page: '1' }

function StatusIcon({ status }) {
  if (status === 'solved') return <span className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-ok-soft text-ok" title="Yechilgan"><Icon name="check" className="h-3.5 w-3.5" strokeWidth={2.5} /></span>
  if (status === 'attempted') return <span className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-warn-soft text-warn" title="Urinilgan"><Icon name="minus" className="h-3.5 w-3.5" strokeWidth={2.5} /></span>
  return <span className="inline-block h-5 w-5" />
}

export default function ProblemsPage() {
  useDocumentTitle('Masalalar')
  const { user } = useAuth()
  const [query, setQuery] = useQueryState(DEFAULTS)
  const [search, setSearch] = useState(query.q)
  const debounced = useDebounced(search)
  useEffect(() => { if (debounced !== query.q) setQuery({ q: debounced }) }, [debounced]) // eslint-disable-line react-hooks/exhaustive-deps

  const tagsData = useFetch('/tags/')
  const params = { ...query, page_size: 20 }
  const { data, loading, error, reload } = useFetch('/problems/', params)
  const selectedTags = query.tags ? query.tags.split(',') : []

  const toggleTag = (slug) => {
    const next = selectedTags.includes(slug) ? selectedTags.filter((t) => t !== slug) : [...selectedTags, slug]
    setQuery({ tags: next.join(',') })
  }
  const hasFilters = query.q || query.level || query.tags || query.status

  return (
    <Container>
      <PageHeader title="Masalalar to'plami" subtitle="Qiyinlik, mavzu va holat bo'yicha saralang. Yashirin testlar orqali avtomatik tekshiriladi." />
      <div className="grid gap-6 lg:grid-cols-[1fr_260px]">
        <div className="min-w-0 space-y-4">
          <div className="flex flex-col gap-3 sm:flex-row">
            <div className="relative flex-1">
              <Icon name="search" className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-subtle" />
              <Input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Kod yoki nom bo'yicha qidirish..." className="pl-9" aria-label="Masalalarni qidirish" />
            </div>
            <div className="grid grid-cols-1 gap-2 sm:flex">
              <Select value={query.level} onChange={(e) => setQuery({ level: e.target.value })} aria-label="Qiyinlik">
                <option value="">Barcha darajalar</option>
                <option value="easy">Oson (≤1200)</option>
                <option value="medium">O'rta (1300–1900)</option>
                <option value="hard">Qiyin (2000+)</option>
              </Select>
              <Select value={query.status} onChange={(e) => setQuery({ status: e.target.value })} disabled={!user} aria-label="Holat" title={user ? undefined : 'Tizimga kiring'}>
                <option value="">Har qanday holat</option>
                <option value="solved">Yechilgan</option>
                <option value="attempted">Urinilgan</option>
                <option value="unsolved">Yechilmagan</option>
              </Select>
              <Select value={query.ordering} onChange={(e) => setQuery({ ordering: e.target.value })} aria-label="Saralash">
                <option value="code">ID bo'yicha</option>
                <option value="difficulty">Qiyinlik ↑</option>
                <option value="-difficulty">Qiyinlik ↓</option>
                <option value="popularity">Mashhurlik</option>
                <option value="newest">Eng yangi</option>
              </Select>
            </div>
          </div>

          <Card padded={false} className="overflow-hidden">
            {loading ? <TableSkeleton cols={5} rows={8} /> : error ? <ErrorState message={error} onRetry={reload} /> : !data?.results?.length ? (
              <EmptyState icon="search" title="Masala topilmadi" description="Filtrlarni o'zgartirib ko'ring."
                action={hasFilters && <Button variant="secondary" size="sm" onClick={() => { setSearch(''); setQuery({ q: '', level: '', tags: '', status: '' }) }}>Filtrlarni tozalash</Button>} />
            ) : (
              <Table>
                <thead>
                  <tr>
                    <Th className="w-10" aria-label="Holat" />
                    <Th className="w-20">ID</Th>
                    <Th>Nomi</Th>
                    <Th className="hidden md:table-cell">Teglar</Th>
                    <Th className="text-right">Qiyinlik</Th>
                    <Th className="hidden text-right sm:table-cell">Yechgan</Th>
                    <Th className="hidden text-right sm:table-cell">Qabul %</Th>
                  </tr>
                </thead>
                <tbody>
                  {data.results.map((p) => (
                    <tr key={p.code} className="transition-colors hover:bg-surface-2/60">
                      <Td><StatusIcon status={p.user_status} /></Td>
                      <Td className="font-mono text-muted">{p.code}</Td>
                      <Td><Link to={`/problems/${p.code}`} className="font-medium text-fg hover:text-accent">{p.title}</Link></Td>
                      <Td className="hidden md:table-cell">
                        <div className="flex flex-wrap gap-1">
                          {p.tags.map((t) => (
                            <button key={t.slug} type="button" onClick={() => toggleTag(t.slug)} className="rounded bg-surface-2 px-1.5 py-0.5 text-xs text-muted hover:text-fg">{t.name}</button>
                          ))}
                        </div>
                      </Td>
                      <Td className="text-right"><DifficultyTag difficulty={p.difficulty} level={p.level} /></Td>
                      <Td className="hidden text-right tabular-nums text-muted sm:table-cell">
                        <span className="inline-flex items-center gap-1"><Icon name="user" className="h-3.5 w-3.5" />{formatNumber(p.solved_count)}</span>
                      </Td>
                      <Td className="hidden text-right tabular-nums text-muted sm:table-cell">{p.acceptance_rate === null ? '—' : `${p.acceptance_rate}%`}</Td>
                    </tr>
                  ))}
                </tbody>
              </Table>
            )}
          </Card>
          {data && <Pagination page={data.page} numPages={data.num_pages} onChange={(page) => setQuery({ page })} />}
        </div>

        <aside className="space-y-4">
          <Card>
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-fg">Mavzular</h2>
              {selectedTags.length > 0 && <button type="button" onClick={() => setQuery({ tags: '' })} className="text-xs text-accent hover:underline">Tozalash</button>}
            </div>
            <div className="mt-3 flex flex-wrap gap-1.5">
              {tagsData.data?.filter((t) => t.problem_count > 0).map((t) => {
                const active = selectedTags.includes(t.slug)
                return (
                  <button key={t.slug} type="button" onClick={() => toggleTag(t.slug)} aria-pressed={active}
                    className={cx('rounded-md border px-2 py-1 text-xs transition-colors', active ? 'border-accent bg-accent text-white' : 'border-line text-muted hover:border-line-strong hover:text-fg')}>
                    {t.name} <span className="opacity-70">{t.problem_count}</span>
                  </button>
                )
              })}
            </div>
          </Card>
          {!user && (
            <Card className="text-sm text-muted">
              <p className="font-medium text-fg">Yutuqlaringizni kuzating</p>
              <p className="mt-1">Tizimga kirsangiz, yechilgan masalalar belgilanadi va holat bo'yicha saralash ochiladi.</p>
              <Button size="sm" className="mt-3 w-full" to="/login?next=/problems">Kirish</Button>
            </Card>
          )}
        </aside>
      </div>
    </Container>
  )
}
