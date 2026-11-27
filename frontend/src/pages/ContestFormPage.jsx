import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import api, { errorMessage, fieldErrors } from '../api/client'
import { Container } from '../components/layout'
import { Alert, Button, Card, Checkbox, Field, IconButton, Input, Loading, PageHeader, Textarea } from '../components/ui'
import { useToast } from '../context/ToastContext'
import { useDocumentTitle } from '../lib/hooks'

const LABELS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
const pad = (n) => String(n).padStart(2, '0')
function toLocalInput(value) {
  const d = new Date(value)
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

export function validateContest(v) {
  const e = {}
  if (!v.title.trim()) e.title = 'Musobaqa nomini kiriting.'
  if (!v.start) e.start_time = 'Boshlanish vaqtini kiriting.'
  const minutes = Number(v.duration)
  if (!Number.isInteger(minutes) || minutes < 5) e.end_time = "Davomiylik kamida 5 daqiqa bo'lishi kerak."
  else if (minutes > 14 * 24 * 60) e.end_time = 'Davomiylik 14 kundan oshmasligi kerak.'
  const codes = v.problems.map((p) => p.problem.trim().toUpperCase()).filter(Boolean)
  if (new Set(codes).size !== codes.length) e.problems = 'Bitta masala ikki marta qo\'shilgan.'
  if (v.problems.some((p) => !p.problem.trim())) e.problems = 'Barcha qatorlarda masala kodini kiriting.'
  if (v.problems.some((p) => !(Number(p.points) >= 100 && Number(p.points) <= 5000))) e.problems = "Ball 100 dan 5000 gacha bo'lishi kerak."
  return e
}

export default function ContestFormPage() {
  const { id } = useParams()
  const editing = Boolean(id)
  useDocumentTitle(editing ? 'Musobaqani tahrirlash' : 'Musobaqa yaratish')
  const navigate = useNavigate()
  const toast = useToast()
  const [loading, setLoading] = useState(editing)
  const [saving, setSaving] = useState(false)
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [values, setValues] = useState(() => {
    const start = new Date(Date.now() + 24 * 3600 * 1000)
    start.setMinutes(0, 0, 0)
    return { title: '', description: '', start: toLocalInput(start), duration: '120', is_rated: true, is_public: true, problems: [{ problem: '', points: 500 }] }
  })

  useEffect(() => {
    if (!editing) return
    api.get(`/contests/${id}/`).then(({ data }) => {
      setValues({
        title: data.title, description: data.description, start: toLocalInput(data.start_time),
        duration: String(data.duration_minutes), is_rated: data.is_rated, is_public: data.is_public,
        problems: (data.problems || []).map((p) => ({ problem: p.code, points: p.points })),
      })
    }).catch((e) => setFormError(errorMessage(e))).finally(() => setLoading(false))
  }, [editing, id])

  const set = (patch) => setValues((v) => ({ ...v, ...patch }))
  const setProblem = (i, patch) => set({ problems: values.problems.map((p, j) => (j === i ? { ...p, ...patch } : p)) })

  const onSubmit = async (e) => {
    e.preventDefault()
    const errs = validateContest(values)
    setErrors(errs)
    setFormError('')
    if (Object.keys(errs).length) return
    const start = new Date(values.start)
    const payload = {
      title: values.title.trim(), description: values.description, is_rated: values.is_rated, is_public: values.is_public,
      start_time: start.toISOString(), end_time: new Date(start.getTime() + Number(values.duration) * 60000).toISOString(),
      problems: values.problems.map((p, i) => ({ problem: p.problem.trim().toUpperCase(), label: LABELS[i], points: Number(p.points) })),
    }
    setSaving(true)
    try {
      const { data } = editing ? await api.patch(`/contests/${id}/`, payload) : await api.post('/contests/', payload)
      toast.success(editing ? 'Musobaqa saqlandi' : 'Musobaqa yaratildi')
      navigate(`/contests/${data.id}`)
    } catch (err) {
      setErrors(fieldErrors(err))
      setFormError(errorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <Loading />
  return (
    <Container className="max-w-3xl">
      <PageHeader title={editing ? 'Musobaqani tahrirlash' : 'Yangi musobaqa'} subtitle="Masalalar admin panelida yaratiladi; bu yerda ularni kodi orqali qo'shasiz." />
      <form onSubmit={onSubmit} noValidate>
        <Card className="space-y-5">
          {formError && <Alert tone="bad">{formError}</Alert>}
          <Field label="Nomi" htmlFor="title" error={errors.title}>
            <Input id="title" value={values.title} onChange={(e) => set({ title: e.target.value })} invalid={!!errors.title} />
          </Field>
          <Field label="Tavsif" htmlFor="description">
            <Textarea id="description" rows={4} value={values.description} onChange={(e) => set({ description: e.target.value })} />
          </Field>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Boshlanish vaqti" htmlFor="start" error={errors.start_time}>
              <Input id="start" type="datetime-local" value={values.start} onChange={(e) => set({ start: e.target.value })} invalid={!!errors.start_time} />
            </Field>
            <Field label="Davomiyligi (daqiqa)" htmlFor="duration" error={errors.end_time}>
              <Input id="duration" type="number" min={5} value={values.duration} onChange={(e) => set({ duration: e.target.value })} invalid={!!errors.end_time} />
            </Field>
          </div>
          <div className="flex flex-wrap gap-6">
            <Checkbox label="Reytingli" checked={values.is_rated} onChange={(e) => set({ is_rated: e.target.checked })} />
            <Checkbox label="Ommaviy (ro'yxatda ko'rinadi)" checked={values.is_public} onChange={(e) => set({ is_public: e.target.checked })} />
          </div>

          <div>
            <p className="mb-2 text-sm font-medium text-fg">Masalalar</p>
            <div className="space-y-2">
              {values.problems.map((p, i) => (
                <div key={i} className="flex items-center gap-2">
                  <span className="w-8 text-center font-mono font-semibold text-muted">{LABELS[i]}</span>
                  <Input placeholder="AL001" value={p.problem} onChange={(e) => setProblem(i, { problem: e.target.value })} aria-label={`${LABELS[i]} masala kodi`} />
                  <Input type="number" className="w-28" min={100} max={5000} step={50} value={p.points} onChange={(e) => setProblem(i, { points: e.target.value })} aria-label={`${LABELS[i]} ball`} />
                  <IconButton icon="close" label="O'chirish" onClick={() => set({ problems: values.problems.filter((_, j) => j !== i) })} />
                </div>
              ))}
            </div>
            {errors.problems && <p className="mt-2 text-xs text-bad">{errors.problems}</p>}
            {values.problems.length < 26 && (
              <Button variant="ghost" size="sm" icon="plus" className="mt-2" onClick={() => set({ problems: [...values.problems, { problem: '', points: 500 + values.problems.length * 500 }] })}>Masala qo'shish</Button>
            )}
          </div>
          <div className="flex justify-end gap-2 border-t border-line pt-4">
            <Button variant="secondary" onClick={() => navigate(-1)}>Bekor qilish</Button>
            <Button type="submit" loading={saving}>{editing ? 'Saqlash' : 'Yaratish'}</Button>
          </div>
        </Card>
      </form>
    </Container>
  )
}
