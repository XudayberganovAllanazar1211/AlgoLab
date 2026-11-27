import { Link, useParams } from 'react-router-dom'
import { CodeBlock, UserLink, VerdictBadge } from '../components/common'
import { Container } from '../components/layout'
import { Alert, Card, CardHeader, ErrorState, Loading, Table, Td, Th } from '../components/ui'
import { useToast } from '../context/ToastContext'
import { formatDate, formatMemory, formatTime } from '../lib/format'
import { useDocumentTitle, usePoll } from '../lib/hooks'
import { isPending, languageLabel, VERDICTS } from '../lib/verdicts'

export default function SubmissionDetailPage() {
  const { id } = useParams()
  useDocumentTitle(`Yuborish #${id}`)
  const toast = useToast()
  const { data: s, error } = usePoll(`/submissions/${id}/`, (d) => !isPending(d.verdict), 1500)

  if (error && !s) return <Container><Card><ErrorState message={error.includes('Topilmadi') ? "Yuborish topilmadi yoki uni ko'rishga ruxsatingiz yo'q." : error} /></Card></Container>
  if (!s) return <Loading />

  return (
    <Container className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm text-muted">Yuborish</p>
          <h1 className="font-mono text-2xl font-semibold text-fg">#{s.id}</h1>
        </div>
        <VerdictBadge verdict={s.verdict} failedTest={s.failed_test} />
      </div>

      <Card padded={false} className="overflow-hidden">
        <Table>
          <thead>
            <tr><Th>Foydalanuvchi</Th><Th>Masala</Th><Th>Til</Th><Th>Natija</Th><Th>Vaqt</Th><Th>Xotira</Th><Th>Yuborilgan</Th></tr>
          </thead>
          <tbody>
            <tr>
              <Td><UserLink user={s.user} /></Td>
              <Td><Link className="hover:text-accent" to={s.contest && s.contest_problem_label ? `/contests/${s.contest}/problem/${s.contest_problem_label}` : `/problems/${s.problem.code}`}><span className="font-mono text-muted">{s.problem.code}</span> {s.problem.title}</Link></Td>
              <Td>{languageLabel(s.language)}</Td>
              <Td>{VERDICTS[s.verdict]?.label}{s.verdict !== 'AC' && s.failed_test ? ` (${s.failed_test}-test)` : ''}</Td>
              <Td className="tabular-nums">{formatTime(s.time_ms)}</Td>
              <Td className="tabular-nums">{formatMemory(s.memory_kb)}</Td>
              <Td className="whitespace-nowrap">{formatDate(s.created_at)}</Td>
            </tr>
          </tbody>
        </Table>
      </Card>
      {s.contest && <p className="text-sm text-muted">Bu yechim <Link className="text-accent hover:underline" to={`/contests/${s.contest}`}>musobaqa</Link> doirasida yuborilgan.</p>}

      {s.verdict === 'CE' && s.compile_output && <CodeBlock label="Kompilyator xabari">{s.compile_output}</CodeBlock>}

      {s.results?.length > 0 && (
        <Card padded={false} className="overflow-hidden">
          <CardHeader title="Testlar bo'yicha natijalar" subtitle={`${s.tests_passed} / ${s.tests_total} ta testdan o'tdi. Yashirin testlarning ma'lumotlari ko'rsatilmaydi.`} />
          <Table>
            <thead><tr><Th>Test</Th><Th>Natija</Th><Th className="text-right">Vaqt</Th><Th className="text-right">Xotira</Th></tr></thead>
            <tbody>
              {s.results.map((r) => (
                <tr key={r.test}>
                  <Td className="font-mono">{r.test}</Td>
                  <Td><VerdictBadge verdict={r.verdict} /></Td>
                  <Td className="text-right tabular-nums text-muted">{formatTime(r.time_ms)}</Td>
                  <Td className="text-right tabular-nums text-muted">{formatMemory(r.memory_kb)}</Td>
                </tr>
              ))}
            </tbody>
          </Table>
        </Card>
      )}

      {s.source_visible ? (
        <CodeBlock label={`Manba kodi · ${languageLabel(s.language)}`} onCopy={() => navigator.clipboard?.writeText(s.source_code).then(() => toast.success('Nusxalandi'))}>{s.source_code}</CodeBlock>
      ) : (
        <Alert>Manba kodi faqat muallifga va ushbu masalani yechgan foydalanuvchilarga ko'rinadi.</Alert>
      )}
    </Container>
  )
}
