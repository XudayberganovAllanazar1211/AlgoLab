import { useCallback, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import api, { errorMessage } from '../api/client'
import { ContestStatusBadge, Countdown, UserLink } from '../components/common'
import Icon from '../components/icons'
import { Container } from '../components/layout'
import { Alert, Badge, Button, Card, Checkbox, EmptyState, ErrorState, Loading, Modal, Table, TableSkeleton, Tabs, Td, Th, cx } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { formatDate, formatMinutes } from '../lib/format'
import { useDocumentTitle, useFetch } from '../lib/hooks'
import { Markdown } from '../lib/markdown'
import { SubmissionsTable } from './SubmissionsPage'

function ProblemsTab({ contest }) {
  if (!contest.problems) {
    return <EmptyState icon="clock" title="Masalalar musobaqa boshlanganda ochiladi" description={`Boshlanish: ${formatDate(contest.start_time)}`} />
  }
  if (!contest.problems.length) return <EmptyState title="Masalalar hali qo'shilmagan" />
  return (
    <Table>
      <thead><tr><Th className="w-14">#</Th><Th>Masala</Th><Th className="hidden sm:table-cell">Cheklovlar</Th><Th className="text-right">Ball</Th><Th className="text-right">Yechgan</Th></tr></thead>
      <tbody>
        {contest.problems.map((p) => (
          <tr key={p.label} className={cx('hover:bg-surface-2/60', p.user_status === 'solved' && 'bg-ok-soft/40')}>
            <Td className="font-mono font-semibold">{p.label}</Td>
            <Td>
              <Link to={`/contests/${contest.id}/problem/${p.label}`} className="font-medium hover:text-accent">{p.title}</Link>
              {p.user_status === 'solved' && <Badge tone="ok" className="ml-2">Yechildi</Badge>}
              {p.user_status === 'attempted' && <Badge tone="warn" className="ml-2">Urinildi</Badge>}
            </Td>
            <Td className="hidden text-xs text-muted sm:table-cell">{p.time_limit_ms / 1000} s · {p.memory_limit_mb} MB</Td>
            <Td className="text-right tabular-nums">{p.points}</Td>
            <Td className="text-right tabular-nums text-muted"><span className="inline-flex items-center gap-1"><Icon name="user" className="h-3.5 w-3.5" />{p.solved_count}</span></Td>
          </tr>
        ))}
      </tbody>
    </Table>
  )
}

function StandingsCell({ cell }) {
  if (!cell) return <span className="text-subtle">·</span>
  if (cell.accepted) {
    return (
      <div className="leading-tight">
        <div className="font-semibold text-ok">{cell.points}</div>
        <div className="text-[11px] text-subtle">{String(Math.floor(cell.minute / 60)).padStart(2, '0')}:{String(cell.minute % 60).padStart(2, '0')}</div>
      </div>
    )
  }
  if (cell.pending) return <span className="font-semibold text-accent" title="Tekshirilmoqda">?</span>
  if (cell.attempts) return <span className="font-semibold text-bad">−{cell.attempts}</span>
  return <span className="text-subtle">·</span>
}

function StandingsTab({ contest }) {
  const { user } = useAuth()
  const [virtual, setVirtual] = useState(false)
  const { data, loading, error, reload } = useFetch(`/contests/${contest.id}/standings/`, { virtual: virtual ? 1 : 0 },
    { interval: contest.status === 'running' ? 15000 : 0 })
  if (contest.status === 'upcoming') return <EmptyState icon="chart" title="Natijalar musobaqa boshlangandan keyin ko'rinadi" />
  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-3 px-5 py-3">
        <p className="text-xs text-muted">{contest.status === 'running' ? 'Jadval har 15 soniyada avtomatik yangilanadi.' : 'Yakuniy natijalar.'} Ballar server tomonida hisoblanadi.</p>
        <Checkbox label="Virtual ishtirokchilarni ko'rsatish" checked={virtual} onChange={(e) => setVirtual(e.target.checked)} />
      </div>
      {loading && !data ? <TableSkeleton cols={6} /> : error ? <ErrorState message={error} onRetry={reload} /> : !data.rows.length ? (
        <EmptyState icon="users" title="Hali ishtirokchilar yo'q" />
      ) : (
        <Table>
          <thead>
            <tr>
              <Th className="w-14 text-center">O'rin</Th>
              <Th>Ishtirokchi</Th>
              <Th className="text-right">Ball</Th>
              <Th className="hidden text-right sm:table-cell">Jarima</Th>
              {data.problems.map((p) => <Th key={p.label} className="w-20 text-center">{p.label}<div className="text-[10px] font-normal normal-case text-subtle">{p.points}</div></Th>)}
            </tr>
          </thead>
          <tbody>
            {data.rows.map((r) => (
              <tr key={`${r.user.username}-${r.is_virtual}`} className={cx(user?.username === r.user.username && 'bg-accent-soft/60')}>
                <Td className="text-center font-mono tabular-nums">{r.is_virtual ? <span className="text-subtle" title="Virtual">#{r.rank}</span> : r.rank}</Td>
                <Td><UserLink user={r.user} />{r.is_virtual && <Badge className="ml-2">virtual</Badge>}</Td>
                <Td className="text-right font-semibold tabular-nums">{r.score}</Td>
                <Td className="hidden text-right tabular-nums text-muted sm:table-cell">{r.penalty}</Td>
                {data.problems.map((p) => <Td key={p.label} className="text-center tabular-nums"><StandingsCell cell={r.problems[p.label]} /></Td>)}
              </tr>
            ))}
          </tbody>
        </Table>
      )}
    </div>
  )
}

function MySubmissionsTab({ contest }) {
  const { user } = useAuth()
  const { data, loading, error, reload } = useFetch(user ? '/submissions/' : null, { contest: contest.id, mine: 1, page_size: 50 }, { interval: contest.status === 'running' ? 5000 : 0 })
  if (!user) return <EmptyState icon="user" title="Yuborishlaringizni ko'rish uchun tizimga kiring" action={<Button size="sm" to={`/login?next=/contests/${contest.id}/submissions`}>Kirish</Button>} />
  if (loading) return <TableSkeleton />
  if (error) return <ErrorState message={error} onRetry={reload} />
  if (!data.results.length) return <EmptyState icon="send" title="Bu musobaqada yuborishlaringiz yo'q" />
  return <SubmissionsTable rows={data.results} showProblemLabel />
}

function AnnouncementsTab({ contest }) {
  const { data, loading } = useFetch('/announcements/', { contest: contest.id })
  if (loading) return <TableSkeleton rows={2} cols={1} />
  if (!data?.results?.length) return <EmptyState icon="bell" title="E'lonlar yo'q" />
  return (
    <ul className="divide-y divide-line">
      {data.results.map((a) => (
        <li key={a.id} className="px-5 py-4">
          <div className="flex justify-between gap-3"><p className="font-medium text-fg">{a.title}</p><span className="text-xs text-subtle">{formatDate(a.created_at)}</span></div>
          <p className="mt-1 text-sm text-muted">{a.body}</p>
        </li>
      ))}
    </ul>
  )
}

export default function ContestPage() {
  const { id, tab = 'problems' } = useParams()
  const navigate = useNavigate()
  const { user } = useAuth()
  const toast = useToast()
  const { data: contest, loading, error, status, reload } = useFetch(`/contests/${id}/`)
  const [busy, setBusy] = useState(false)
  const [confirm, setConfirm] = useState(null)
  useDocumentTitle(contest?.title || 'Musobaqa')
  const onPhaseChange = useCallback(() => setTimeout(() => reload(true), 1200), [reload])

  if (loading) return <Loading />
  if (error) return <Container><Card>{status === 404 ? <ErrorState message="Musobaqa topilmadi." /> : <ErrorState message={error} onRetry={reload} />}</Card></Container>

  const offset = new Date(contest.server_time).getTime() - Date.now()
  const part = contest.participation
  const act = async (action, success) => {
    setBusy(true)
    try {
      await api.post(`/contests/${id}/${action}/`)
      toast.success(success)
      await reload(true)
    } catch (e) {
      toast.error(errorMessage(e))
    } finally {
      setBusy(false)
      setConfirm(null)
    }
  }

  let action = null
  if (!user) action = <Button to={`/login?next=/contests/${id}`}>Qatnashish uchun kiring</Button>
  else if (contest.status !== 'finished' && !contest.is_registered) action = <Button icon="check" loading={busy} onClick={() => act('join', "Ro'yxatdan o'tdingiz")}>Ro'yxatdan o'tish</Button>
  else if (contest.status === 'upcoming' && contest.is_registered) action = <Button variant="secondary" loading={busy} onClick={() => act('leave', "Ro'yxatdan chiqdingiz")}>Ro'yxatdan chiqish</Button>
  else if (contest.status === 'finished' && !part) action = <Button variant="secondary" icon="play" onClick={() => setConfirm('virtual')}>Virtual ishtirok</Button>

  const tabs = [
    { value: 'problems', label: 'Masalalar' },
    { value: 'standings', label: 'Natijalar jadvali' },
    { value: 'submissions', label: 'Mening yuborishlarim' },
    { value: 'announcements', label: "E'lonlar" },
  ]

  return (
    <Container className="space-y-6">
      <div className="rounded-xl border border-line bg-surface p-6">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-start lg:justify-between">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <ContestStatusBadge status={contest.status} />
              {contest.is_rated && <Badge tone="info">Reytingli</Badge>}
              {contest.rating_applied && <Badge>Reyting hisoblangan</Badge>}
            </div>
            <h1 className="mt-2 text-2xl font-semibold tracking-tight text-fg">{contest.title}</h1>
            <div className="mt-2 flex flex-wrap gap-x-5 gap-y-1 text-sm text-muted">
              <span className="inline-flex items-center gap-1.5"><Icon name="calendar" className="h-4 w-4" />{formatDate(contest.start_time)}</span>
              <span className="inline-flex items-center gap-1.5"><Icon name="clock" className="h-4 w-4" />{formatMinutes(contest.duration_minutes)}</span>
              <span className="inline-flex items-center gap-1.5"><Icon name="users" className="h-4 w-4" />{contest.participant_count} ishtirokchi</span>
            </div>
            {contest.description && <Markdown text={contest.description} className="mt-4 max-w-3xl text-sm text-muted" />}
          </div>
          <div className="flex shrink-0 flex-col items-start gap-3 lg:items-end">
            {contest.status !== 'finished' && (
              <div className="lg:text-right">
                <p className="text-xs uppercase tracking-wide text-subtle">{contest.status === 'upcoming' ? 'Boshlanishiga' : 'Tugashiga'}</p>
                <Countdown target={contest.status === 'upcoming' ? contest.start_time : contest.end_time} offsetMs={offset} onDone={onPhaseChange} className="text-3xl font-semibold text-fg" />
              </div>
            )}
            {part?.is_virtual && part.is_active && (
              <div className="lg:text-right">
                <p className="text-xs uppercase tracking-wide text-subtle">Virtual ishtirok tugashiga</p>
                <Countdown target={part.end_time} offsetMs={offset} onDone={onPhaseChange} className="text-3xl font-semibold text-fg" />
              </div>
            )}
            <div className="flex flex-wrap gap-2">
              {action}
              {user?.is_staff && <Button variant="secondary" icon="edit" to={`/contests/${id}/edit`}>Tahrirlash</Button>}
            </div>
          </div>
        </div>
        {contest.is_registered && contest.status === 'upcoming' && <Alert tone="ok" className="mt-5">Siz ro'yxatdan o'tgansiz. Musobaqa boshlanganda masalalar shu sahifada ochiladi.</Alert>}
        {contest.status === 'running' && user && !contest.is_registered && <Alert tone="warn" className="mt-5">Yechim yuborish uchun ro'yxatdan o'ting — musobaqa davomida ham qo'shilish mumkin.</Alert>}
      </div>

      <Card padded={false} className="overflow-hidden">
        <Tabs className="px-3" value={tab} onChange={(t) => navigate(t === 'problems' ? `/contests/${id}` : `/contests/${id}/${t}`)} tabs={tabs} />
        {tab === 'problems' && <ProblemsTab contest={contest} />}
        {tab === 'standings' && <StandingsTab contest={contest} />}
        {tab === 'submissions' && <MySubmissionsTab contest={contest} />}
        {tab === 'announcements' && <AnnouncementsTab contest={contest} />}
      </Card>

      <Modal open={confirm === 'virtual'} onClose={() => setConfirm(null)} title="Virtual ishtirokni boshlash"
        footer={<><Button variant="secondary" onClick={() => setConfirm(null)}>Bekor qilish</Button><Button loading={busy} onClick={() => act('virtual', 'Virtual ishtirok boshlandi')}>Boshlash</Button></>}>
        <p className="text-sm leading-relaxed text-muted">
          Siz musobaqani xuddi haqiqiy vaqtdagidek {formatMinutes(contest.duration_minutes)} davomida yechasiz. Natijangiz jadvalda "virtual" belgisi bilan ko'rsatiladi va reytingga ta'sir qilmaydi. Boshlangan virtual ishtirokni to'xtatib bo'lmaydi.
        </p>
      </Modal>
    </Container>
  )
}
