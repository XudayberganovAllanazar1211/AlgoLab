import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { UserLink, VerdictBadge } from '../components/common'
import { Container } from '../components/layout'
import { Button, Card, Checkbox, EmptyState, ErrorState, Input, PageHeader, Pagination, Select, Table, TableSkeleton, Td, Th } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { formatDate, formatMemory, formatTime } from '../lib/format'
import { useDebounced, useDocumentTitle, useFetch, useQueryState } from '../lib/hooks'
import { LANGUAGES, VERDICTS, VERDICT_FILTERS, isPending, languageLabel } from '../lib/verdicts'

const DEFAULTS = { problem: '', user: '', language: '', verdict: '', mine: '', page: '1' }

export function SubmissionsTable({ rows, showProblemLabel = false }) {
  return (
    <Table>
      <thead>
        <tr>
          <Th className="w-20">ID</Th>
          <Th className="hidden md:table-cell">Vaqt</Th>
          <Th>Foydalanuvchi</Th>
          <Th>Masala</Th>
          <Th className="hidden sm:table-cell">Til</Th>
          <Th>Natija</Th>
          <Th className="hidden text-right lg:table-cell">Vaqt</Th>
          <Th className="hidden text-right lg:table-cell">Xotira</Th>
        </tr>
      </thead>
      <tbody>
        {rows.map((s) => (
          <tr key={s.id} className="hover:bg-surface-2/60">
            <Td><Link to={`/submissions/${s.id}`} className="font-mono text-accent hover:underline">{s.id}</Link></Td>
            <Td className="hidden whitespace-nowrap text-muted md:table-cell">{formatDate(s.created_at)}</Td>
            <Td><UserLink user={s.user} /></Td>
            <Td>
              <Link to={`/problems/${s.problem.code}`} className="hover:text-accent">
                <span className="font-mono text-muted">{showProblemLabel && s.contest_problem_label ? s.contest_problem_label : s.problem.code}</span>
                <span className="ml-2 hidden xl:inline">{s.problem.title}</span>
              </Link>
            </Td>
            <Td className="hidden text-muted sm:table-cell">{languageLabel(s.language)}</Td>
            <Td><VerdictBadge verdict={s.verdict} failedTest={s.failed_test} /></Td>
            <Td className="hidden text-right tabular-nums text-muted lg:table-cell">{formatTime(s.time_ms)}</Td>
            <Td className="hidden text-right tabular-nums text-muted lg:table-cell">{formatMemory(s.memory_kb)}</Td>
          </tr>
        ))}
      </tbody>
    </Table>
  )
}

export default function SubmissionsPage() {
  useDocumentTitle('Yuborishlar')
  const { user } = useAuth()
  const [query, setQuery] = useQueryState(DEFAULTS)
  const [problem, setProblem] = useState(query.problem)
  const [username, setUsername] = useState(query.user)
  const dp = useDebounced(problem)
  const du = useDebounced(username)
  useEffect(() => { if (dp !== query.problem || du !== query.user) setQuery({ problem: dp.trim(), user: du.trim() }) }, [dp, du]) // eslint-disable-line react-hooks/exhaustive-deps

  const { data, loading, error, reload } = useFetch('/submissions/', { ...query, page_size: 25 })
  const anyPending = data?.results?.some((s) => isPending(s.verdict))
  useEffect(() => {
    if (!anyPending) return undefined
    const id = setTimeout(() => reload(true), 2000)
    return () => clearTimeout(id)
  }, [anyPending, data, reload])

  return (
    <Container>
      <PageHeader title="Yuborishlar" subtitle="Platformadagi barcha yechimlar holati. Davom etayotgan musobaqa yuborishlari tugaguncha yashiriladi." />
      <Card className="mb-4">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <Input placeholder="Masala kodi (AL001)" value={problem} onChange={(e) => setProblem(e.target.value)} aria-label="Masala" />
          <Input placeholder="Foydalanuvchi" value={username} onChange={(e) => setUsername(e.target.value)} aria-label="Foydalanuvchi" />
          <Select value={query.language} onChange={(e) => setQuery({ language: e.target.value })} aria-label="Til">
            <option value="">Barcha tillar</option>
            {LANGUAGES.map((l) => <option key={l.value} value={l.value}>{l.label}</option>)}
          </Select>
          <Select value={query.verdict} onChange={(e) => setQuery({ verdict: e.target.value })} aria-label="Natija">
            <option value="">Barcha natijalar</option>
            {VERDICT_FILTERS.map((v) => <option key={v} value={v}>{VERDICTS[v].label}</option>)}
          </Select>
          <div className="flex items-center justify-between gap-2">
            {user ? <Checkbox label="Faqat meniki" checked={query.mine === '1'} onChange={(e) => setQuery({ mine: e.target.checked ? '1' : '' })} /> : <span />}
            <Button variant="ghost" size="sm" onClick={() => { setProblem(''); setUsername(''); setQuery({ problem: '', user: '', language: '', verdict: '', mine: '' }) }}>Tozalash</Button>
          </div>
        </div>
      </Card>
      <Card padded={false} className="overflow-hidden">
        {loading ? <TableSkeleton cols={6} rows={10} /> : error ? <ErrorState message={error} onRetry={reload} />
          : !data?.results?.length ? <EmptyState icon="send" title="Yuborishlar topilmadi" description="Filtrlarni o'zgartiring yoki birinchi yechimingizni yuboring." action={<Button size="sm" to="/problems">Masalalarga o'tish</Button>} />
            : <SubmissionsTable rows={data.results} />}
      </Card>
      {data && <Pagination page={data.page} numPages={data.num_pages} onChange={(page) => setQuery({ page })} />}
    </Container>
  )
}
