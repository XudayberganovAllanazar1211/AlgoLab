import '../lib/monaco'
import Editor from '@monaco-editor/react'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import api, { errorMessage } from '../api/client'
import { CodeBlock, Countdown, DifficultyTag, VerdictBadge } from '../components/common'
import Icon from '../components/icons'
import { Alert, Badge, Button, Card, ErrorState, IconButton, Loading, Select, Tabs, Textarea, cx } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'
import { useToast } from '../context/ToastContext'
import { formatMemory, formatRelative, formatTime } from '../lib/format'
import { useDocumentTitle, useFetch, usePoll } from '../lib/hooks'
import { Markdown } from '../lib/markdown'
import { load, save, TEMPLATES } from '../lib/storage'
import { LANGUAGES, VERDICTS, isPending } from '../lib/verdicts'

function copy(text, toast) {
  navigator.clipboard?.writeText(text).then(() => toast.success('Nusxalandi'), () => toast.error("Nusxalab bo'lmadi"))
}

function Statement({ problem, contest }) {
  const toast = useToast()
  return (
    <article className="space-y-6">
      <header>
        <div className="flex flex-wrap items-center gap-2 text-sm text-muted">
          <span className="font-mono">{contest ? `${problem.label} · ${problem.code}` : problem.code}</span>
          <span>·</span>
          <DifficultyTag difficulty={problem.difficulty} level={problem.level} />
          {contest && <Badge tone="info">{problem.points} ball</Badge>}
        </div>
        <h1 className="mt-1.5 text-2xl font-semibold tracking-tight text-fg">{problem.title}</h1>
        <div className="mt-3 flex flex-wrap gap-x-5 gap-y-1 text-sm text-muted">
          <span className="inline-flex items-center gap-1.5"><Icon name="clock" className="h-4 w-4" />Vaqt: {problem.time_limit_ms / 1000} s</span>
          <span className="inline-flex items-center gap-1.5"><Icon name="cpu" className="h-4 w-4" />Xotira: {problem.memory_limit_mb} MB</span>
          {problem.checker === 'float' && <span>Aniqlik: 10⁻⁶</span>}
        </div>
        {problem.tags?.length > 0 && !contest && (
          <div className="mt-3 flex flex-wrap gap-1.5">
            {problem.tags.map((t) => <Link key={t.slug} to={`/problems?tags=${t.slug}`} className="rounded bg-surface-2 px-2 py-0.5 text-xs text-muted hover:text-fg">{t.name}</Link>)}
          </div>
        )}
      </header>

      <Markdown text={problem.statement} className="text-[15px] text-fg" />

      <section>
        <h2 className="mb-2 text-base font-semibold text-fg">Kiruvchi ma'lumotlar</h2>
        <Markdown text={problem.input_spec} className="text-[15px] text-fg" />
      </section>
      <section>
        <h2 className="mb-2 text-base font-semibold text-fg">Chiquvchi ma'lumotlar</h2>
        <Markdown text={problem.output_spec} className="text-[15px] text-fg" />
      </section>
      {problem.constraints && (
        <section>
          <h2 className="mb-2 text-base font-semibold text-fg">Cheklovlar</h2>
          <Markdown text={problem.constraints} className="text-[15px] text-fg" />
        </section>
      )}

      <section>
        <h2 className="mb-3 text-base font-semibold text-fg">Namunalar</h2>
        <div className="space-y-4">
          {problem.samples.map((s, i) => (
            <div key={i} className="grid gap-3 sm:grid-cols-2">
              <CodeBlock label={`Kirish ${i + 1}`} onCopy={() => copy(s.input, toast)}>{s.input}</CodeBlock>
              <CodeBlock label={`Chiqish ${i + 1}`} onCopy={() => copy(s.output, toast)}>{s.output}</CodeBlock>
            </div>
          ))}
        </div>
      </section>

      {problem.notes && (
        <section>
          <h2 className="mb-2 text-base font-semibold text-fg">Izoh</h2>
          <Markdown text={problem.notes} className="text-[15px] text-fg" />
        </section>
      )}

      <footer className="border-t border-line pt-4 text-xs text-subtle">
        {problem.author && <>Muallif: <Link to={`/users/${problem.author}`} className="hover:text-fg">{problem.author}</Link> · </>}
        Yechganlar: {problem.solved_count} · {problem.acceptance_rate !== null ? `Qabul: ${problem.acceptance_rate}%` : 'Hali yuborishlar yo\'q'}
      </footer>
    </article>
  )
}

function SubmissionResult({ submission }) {
  if (!submission) return null
  const info = VERDICTS[submission.verdict]
  const tone = { ok: 'border-ok/30 bg-ok-soft', bad: 'border-bad/30 bg-bad-soft', warn: 'border-warn/30 bg-warn-soft' }[info?.tone] || 'border-line bg-surface-2'
  return (
    <div className="space-y-3">
      <div className={cx('rounded-lg border px-4 py-3', tone)}>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <VerdictBadge verdict={submission.verdict} failedTest={submission.failed_test} />
            <Link to={`/submissions/${submission.id}`} className="font-mono text-xs text-muted hover:text-fg">#{submission.id}</Link>
          </div>
          {!isPending(submission.verdict) && submission.verdict !== 'CE' && (
            <div className="flex gap-4 text-xs text-muted">
              <span>{formatTime(submission.time_ms)}</span>
              <span>{formatMemory(submission.memory_kb)}</span>
              <span>{submission.tests_passed}/{submission.tests_total} test</span>
            </div>
          )}
        </div>
        {isPending(submission.verdict) && <p className="mt-2 text-xs text-muted">Yechimingiz izolyatsiyalangan konteynerda tekshirilmoqda...</p>}
        {submission.verdict === 'AC' && <p className="mt-2 text-sm text-ok">Tabriklaymiz! Barcha testlardan muvaffaqiyatli o'tdi.</p>}
      </div>
      {submission.verdict === 'CE' && submission.compile_output && <CodeBlock label="Kompilyator xabari">{submission.compile_output}</CodeBlock>}
      {submission.results?.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          {submission.results.map((r) => (
            <span key={r.test} title={`${r.test}-test: ${VERDICTS[r.verdict]?.label} · ${r.time_ms} ms`}
              className={cx('inline-flex h-7 min-w-7 items-center justify-center rounded px-1.5 font-mono text-xs',
                r.verdict === 'AC' ? 'bg-ok-soft text-ok' : 'bg-bad-soft text-bad')}>{r.test}</span>
          ))}
        </div>
      )}
    </div>
  )
}

function RunResult({ run }) {
  if (!run) return <p className="text-sm text-subtle">Kodni o'z kiritmangiz bilan sinab ko'rish uchun "Ishga tushirish" tugmasini bosing (Ctrl+Enter).</p>
  if (isPending(run.status)) return <div className="flex items-center gap-2 text-sm text-muted"><VerdictBadge verdict={run.status} /> Bajarilmoqda...</div>
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-3 text-xs text-muted">
        <VerdictBadge verdict={run.status} />
        <span>Vaqt: {formatTime(run.time_ms)}</span>
        <span>Xotira: {formatMemory(run.memory_kb)}</span>
        {run.exit_code !== null && run.exit_code !== undefined && <span>Chiqish kodi: {run.exit_code}</span>}
      </div>
      {run.status === 'CE' ? <CodeBlock label="Kompilyator xabari">{run.compile_output}</CodeBlock> : (
        <>
          <CodeBlock label="Standart chiqish (stdout)">{run.stdout}</CodeBlock>
          {run.stderr && <CodeBlock label="Xatolar oqimi (stderr)">{run.stderr}</CodeBlock>}
        </>
      )}
    </div>
  )
}

function Workspace({ problem, contestId, canSubmit }) {
  const { user } = useAuth()
  const { theme } = useTheme()
  const toast = useToast()
  const draftKey = `draft:${problem.code}`
  const [language, setLanguage] = useState(() => load('lang', 'python'))
  const [code, setCode] = useState(() => load(`${draftKey}:${load('lang', 'python')}`, null) ?? TEMPLATES[load('lang', 'python')])
  const [fontSize, setFontSize] = useState(() => load('fontSize', 14))
  const [input, setInput] = useState(() => problem.samples?.[0]?.input || '')
  const [tab, setTab] = useState('run')
  const [runId, setRunId] = useState(null)
  const [submissionId, setSubmissionId] = useState(null)
  const [busy, setBusy] = useState(null)
  const editorRef = useRef(null)
  const actions = useRef({})

  const run = usePoll(runId ? `/runs/${runId}/` : null, (d) => !isPending(d.status))
  const sub = usePoll(submissionId ? `/submissions/${submissionId}/` : null, (d) => !isPending(d.verdict))
  const mine = useFetch(user ? '/submissions/' : null, { problem: problem.code, mine: 1, page_size: 5, ...(contestId ? { contest: contestId } : {}) })
  const subDone = sub.data && !isPending(sub.data.verdict)
  useEffect(() => { if (subDone) mine.reload(true) }, [subDone]) // eslint-disable-line react-hooks/exhaustive-deps

  // Persist the draft (debounced) per problem and language.
  useEffect(() => {
    const id = setTimeout(() => save(`${draftKey}:${language}`, code), 400)
    return () => clearTimeout(id)
  }, [code, language, draftKey])

  const changeLanguage = (lang) => {
    save(`${draftKey}:${language}`, code)
    setLanguage(lang)
    save('lang', lang)
    setCode(load(`${draftKey}:${lang}`, null) ?? TEMPLATES[lang])
  }
  const changeFont = (delta) => setFontSize((s) => { const n = Math.min(24, Math.max(11, s + delta)); save('fontSize', n); return n })
  const reset = () => {
    if (!window.confirm("Kod boshlang'ich shablonga qaytarilsinmi? Joriy o'zgarishlar o'chadi.")) return
    setCode(TEMPLATES[language])
    save(`${draftKey}:${language}`, null)
  }

  const doRun = useCallback(async () => {
    if (!user) { toast.info('Kodni ishga tushirish uchun tizimga kiring.'); return }
    setTab('run')
    setBusy('run')
    try {
      const { data } = await api.post('/runs/', { language, source_code: code, input_data: input, problem: problem.code })
      setRunId(data.id)
    } catch (e) {
      toast.error(errorMessage(e))
    } finally {
      setBusy(null)
    }
  }, [user, language, code, input, problem.code, toast])

  const doSubmit = useCallback(async () => {
    if (!user) { toast.info('Yechim yuborish uchun tizimga kiring.'); return }
    setTab('result')
    setBusy('submit')
    try {
      const { data } = await api.post('/submissions/', { problem: problem.code, language, source_code: code, ...(contestId ? { contest: contestId } : {}) })
      setSubmissionId(data.id)
      toast.success(`Yechim #${data.id} navbatga qo'yildi`)
    } catch (e) {
      toast.error(errorMessage(e))
    } finally {
      setBusy(null)
    }
  }, [user, language, code, problem.code, contestId, toast])

  actions.current = { doRun, doSubmit }
  const onMount = (editor, monaco) => {
    editorRef.current = editor
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, () => actions.current.doRun())
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyMod.Shift | monaco.KeyCode.Enter, () => actions.current.doSubmit())
  }

  const monacoLang = LANGUAGES.find((l) => l.value === language)?.monaco
  const options = useMemo(() => ({
    fontSize, fontFamily: "'JetBrains Mono', ui-monospace, Consolas, monospace", fontLigatures: false,
    minimap: { enabled: false }, scrollBeyondLastLine: false, tabSize: 4, insertSpaces: true, automaticLayout: true,
    bracketPairColorization: { enabled: true }, matchBrackets: 'always', autoClosingBrackets: 'always',
    renderLineHighlight: 'line', smoothScrolling: true, padding: { top: 12 }, wordBasedSuggestions: 'currentDocument',
    quickSuggestions: { other: true, comments: false, strings: false }, suggestOnTriggerCharacters: true,
  }), [fontSize])

  return (
    <div className="flex h-full min-h-0 flex-col overflow-hidden rounded-xl border border-line bg-surface">
      <div className="flex flex-wrap items-center gap-2 border-b border-line px-3 py-2">
        <div className="w-40"><Select value={language} onChange={(e) => changeLanguage(e.target.value)} aria-label="Dasturlash tili">
          {LANGUAGES.map((l) => <option key={l.value} value={l.value}>{l.label}</option>)}
        </Select></div>
        <div className="flex items-center rounded-md border border-line">
          <IconButton icon="minus" label="Shriftni kichraytirish" className="h-8 w-8" onClick={() => changeFont(-1)} />
          <span className="w-8 text-center text-xs tabular-nums text-muted">{fontSize}</span>
          <IconButton icon="plus" label="Shriftni kattalashtirish" className="h-8 w-8" onClick={() => changeFont(1)} />
        </div>
        <IconButton icon="reset" label="Kodni tiklash" onClick={reset} />
        <div className="ml-auto flex gap-2">
          <Button variant="secondary" size="sm" icon="play" loading={busy === 'run'} onClick={doRun} title="Ctrl+Enter">Ishga tushirish</Button>
          <Button size="sm" icon="send" loading={busy === 'submit'} onClick={doSubmit} disabled={!canSubmit} title="Ctrl+Shift+Enter">Yuborish</Button>
        </div>
      </div>
      <div className="min-h-[320px] flex-1">
        <Editor language={monacoLang} value={code} onChange={(v) => setCode(v ?? '')} onMount={onMount}
          theme={theme === 'dark' ? 'algolab-dark' : 'algolab-light'} options={options}
          loading={<Loading label="Muharrir yuklanmoqda..." />} />
      </div>
      <div className="flex max-h-[45%] min-h-[200px] flex-col border-t border-line">
        <Tabs className="px-3" value={tab} onChange={setTab} tabs={[
          { value: 'run', label: 'Maxsus test' },
          { value: 'result', label: 'Natija' },
          { value: 'history', label: 'Mening yuborishlarim' },
        ]} />
        <div className="flex-1 overflow-auto p-3">
          {tab === 'run' && (
            <div className="grid gap-3 lg:grid-cols-2">
              <div>
                <label htmlFor="custom-input" className="mb-1.5 block text-xs font-medium text-muted">Kirish ma'lumotlari (stdin)</label>
                <Textarea id="custom-input" rows={6} value={input} onChange={(e) => setInput(e.target.value)} className="font-mono text-[13px]" spellCheck={false} />
              </div>
              <div><RunResult run={run.data} /></div>
            </div>
          )}
          {tab === 'result' && (sub.data ? <SubmissionResult submission={sub.data} /> : (
            <p className="text-sm text-subtle">{canSubmit ? 'Yechimni yuborganingizdan so\'ng natija shu yerda paydo bo\'ladi. Yuborishlar reytingga va tarixga ta\'sir qiladi.' : 'Bu masalaga hozir yechim yuborib bo\'lmaydi.'}</p>
          ))}
          {tab === 'history' && (!user ? <p className="text-sm text-subtle">Tizimga kiring.</p> : mine.data?.results?.length ? (
            <ul className="divide-y divide-line text-sm">
              {mine.data.results.map((s) => (
                <li key={s.id} className="flex items-center justify-between gap-3 py-2">
                  <Link to={`/submissions/${s.id}`} className="font-mono text-xs text-muted hover:text-fg">#{s.id}</Link>
                  <span className="text-xs text-subtle">{formatRelative(s.created_at)}</span>
                  <VerdictBadge verdict={s.verdict} failedTest={s.failed_test} short />
                </li>
              ))}
            </ul>
          ) : <p className="text-sm text-subtle">Bu masala bo'yicha yuborishlaringiz yo'q.</p>)}
        </div>
      </div>
    </div>
  )
}

export default function ProblemPage() {
  const { code, id: contestId, label } = useParams()
  const isContest = Boolean(contestId)
  const { data: problem, loading, error, status, reload } = useFetch(isContest ? `/contests/${contestId}/problems/${label}/` : `/problems/${code}/`)
  const contest = useFetch(isContest ? `/contests/${contestId}/` : null)
  useDocumentTitle(problem ? `${problem.code}. ${problem.title}` : 'Masala')

  if (loading) return <Loading />
  if (error) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-16">
        <Card>{status === 404 ? <ErrorState message="Bunday masala mavjud emas yoki u hali ochilmagan." /> : <ErrorState message={error} onRetry={reload} />}</Card>
      </div>
    )
  }

  const c = contest.data
  const offset = c ? new Date(c.server_time).getTime() - Date.now() : 0
  const part = c?.participation
  const contestActive = Boolean(part?.is_active)
  const canSubmit = !isContest || contestActive

  return (
    <div className="mx-auto max-w-[1600px] px-4 py-4 sm:px-6">
      {isContest && c && (
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-line bg-surface px-4 py-2.5">
          <div className="flex items-center gap-3 text-sm">
            <Link to={`/contests/${contestId}`} className="inline-flex items-center gap-1 text-muted hover:text-fg"><Icon name="chevronLeft" />{c.title}</Link>
            <div className="hidden gap-1 sm:flex">
              {c.problems?.map((p) => (
                <Link key={p.label} to={`/contests/${contestId}/problem/${p.label}`}
                  className={cx('inline-flex h-7 w-7 items-center justify-center rounded-md text-xs font-semibold',
                    p.label === label?.toUpperCase() ? 'bg-accent text-white' : p.user_status === 'solved' ? 'bg-ok-soft text-ok' : 'bg-surface-2 text-muted hover:text-fg')}>{p.label}</Link>
              ))}
            </div>
          </div>
          <div className="text-sm text-muted">
            {contestActive ? <>Qolgan vaqt: <Countdown target={part.end_time} offsetMs={offset} className="font-semibold text-fg" /></>
              : c.status === 'finished' ? 'Musobaqa tugagan — yechimlarni amaliyot rejimida yuborishingiz mumkin.'
                : part ? 'Ishtirok vaqtingiz tugagan.' : 'Yuborish uchun musobaqada ro\'yxatdan o\'ting.'}
          </div>
        </div>
      )}
      {isContest && c && !contestActive && c.status === 'finished' && (
        <Alert className="mb-4">Bu masalaga amaliyot uchun <Link className="font-medium underline" to={`/problems/${problem.code}`}>masalalar to'plami orqali</Link> yechim yuborishingiz mumkin.</Alert>
      )}
      <div className="grid gap-4 lg:h-[calc(100vh-7rem)] lg:grid-cols-2">
        <div className="overflow-y-auto rounded-xl border border-line bg-surface p-5 sm:p-7 lg:min-h-0">
          <Statement problem={problem} contest={isContest} />
        </div>
        <div className="h-[760px] lg:h-auto lg:min-h-0">
          <Workspace key={problem.code} problem={problem} contestId={isContest ? Number(contestId) : null} canSubmit={canSubmit} />
        </div>
      </div>
    </div>
  )
}
