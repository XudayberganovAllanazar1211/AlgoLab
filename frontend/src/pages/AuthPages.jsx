import { useState } from 'react'
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { errorMessage, fieldErrors } from '../api/client'
import { Logo } from '../components/layout'
import { Alert, Button, Field, Input } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { useDocumentTitle } from '../lib/hooks'

const USERNAME_RE = /^[A-Za-z0-9_.-]{3,32}$/
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export function validateRegister(v) {
  const e = {}
  if (!v.username.trim()) e.username = 'Foydalanuvchi nomini kiriting.'
  else if (!USERNAME_RE.test(v.username)) e.username = "3-32 belgi: lotin harflari, raqamlar, '_', '.', '-'."
  if (!v.email.trim()) e.email = 'Email kiriting.'
  else if (!EMAIL_RE.test(v.email)) e.email = "Email manzili noto'g'ri."
  if (!v.password) e.password = 'Parolni kiriting.'
  else if (v.password.length < 8) e.password = "Parol kamida 8 belgidan iborat bo'lishi kerak."
  else if (/^\d+$/.test(v.password)) e.password = "Parol faqat raqamlardan iborat bo'lmasligi kerak."
  if (v.password_confirm !== v.password) e.password_confirm = 'Parollar mos kelmadi.'
  return e
}

export function validateLogin(v) {
  const e = {}
  if (!v.username.trim()) e.username = 'Foydalanuvchi nomi yoki emailni kiriting.'
  if (!v.password) e.password = 'Parolni kiriting.'
  return e
}

function AuthShell({ title, subtitle, children, footer }) {
  return (
    <div className="flex min-h-[calc(100vh-3.5rem)] items-center justify-center px-4 py-12">
      <div className="w-full max-w-sm">
        <div className="mb-8 flex flex-col items-center text-center">
          <Logo />
          <h1 className="mt-6 text-2xl font-semibold tracking-tight text-fg">{title}</h1>
          <p className="mt-1 text-sm text-muted">{subtitle}</p>
        </div>
        <div className="rounded-xl border border-line bg-surface p-6 shadow-sm">{children}</div>
        <p className="mt-6 text-center text-sm text-muted">{footer}</p>
      </div>
    </div>
  )
}

function safeNext(next) {
  return next && next.startsWith('/') && !next.startsWith('//') ? next : '/problems'
}

export function LoginPage() {
  useDocumentTitle('Kirish')
  const { user, login } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const [values, setValues] = useState({ username: '', password: '' })
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (user) return <Navigate to={safeNext(params.get('next'))} replace />

  const onChange = (e) => setValues((v) => ({ ...v, [e.target.name]: e.target.value }))
  const onSubmit = async (e) => {
    e.preventDefault()
    const errs = validateLogin(values)
    setErrors(errs)
    setFormError('')
    if (Object.keys(errs).length) return
    setSubmitting(true)
    try {
      const u = await login(values.username.trim(), values.password)
      toast.success(`Xush kelibsiz, ${u.username}!`)
      navigate(safeNext(params.get('next')), { replace: true })
    } catch (err) {
      setFormError(err.response?.status === 401 ? "Foydalanuvchi nomi yoki parol noto'g'ri." : errorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthShell title="Hisobingizga kiring" subtitle="Masalalarni yechishni davom ettiring"
      footer={<>Hisobingiz yo'qmi? <Link to="/register" className="font-medium text-accent hover:underline">Ro'yxatdan o'ting</Link></>}>
      <form onSubmit={onSubmit} className="space-y-4" noValidate>
        {formError && <Alert tone="bad">{formError}</Alert>}
        <Field label="Foydalanuvchi nomi yoki email" htmlFor="username" error={errors.username}>
          <Input id="username" name="username" autoComplete="username" value={values.username} onChange={onChange} invalid={!!errors.username} autoFocus />
        </Field>
        <Field label="Parol" htmlFor="password" error={errors.password}>
          <Input id="password" name="password" type="password" autoComplete="current-password" value={values.password} onChange={onChange} invalid={!!errors.password} />
        </Field>
        <Button type="submit" className="w-full" loading={submitting}>Kirish</Button>
      </form>
    </AuthShell>
  )
}

export function RegisterPage() {
  useDocumentTitle("Ro'yxatdan o'tish")
  const { user, register } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()
  const [values, setValues] = useState({ username: '', email: '', password: '', password_confirm: '' })
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (user) return <Navigate to="/problems" replace />

  const onChange = (e) => setValues((v) => ({ ...v, [e.target.name]: e.target.value }))
  const onSubmit = async (e) => {
    e.preventDefault()
    const errs = validateRegister(values)
    setErrors(errs)
    setFormError('')
    if (Object.keys(errs).length) return
    setSubmitting(true)
    try {
      await register({ ...values, username: values.username.trim(), email: values.email.trim() })
      toast.success("Hisob yaratildi. AlgoLab'ga xush kelibsiz!")
      navigate('/problems', { replace: true })
    } catch (err) {
      const fe = fieldErrors(err)
      setErrors(fe)
      if (!Object.keys(fe).length || fe.non_field_errors) setFormError(errorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthShell title="Hisob yaratish" subtitle="Bepul ro'yxatdan o'ting va musobaqalarda qatnashing"
      footer={<>Hisobingiz bormi? <Link to="/login" className="font-medium text-accent hover:underline">Kirish</Link></>}>
      <form onSubmit={onSubmit} className="space-y-4" noValidate>
        {formError && <Alert tone="bad">{formError}</Alert>}
        <Field label="Foydalanuvchi nomi" htmlFor="username" error={errors.username} hint="Profilingiz manzili va reyting jadvalida ko'rinadi.">
          <Input id="username" name="username" autoComplete="username" value={values.username} onChange={onChange} invalid={!!errors.username} autoFocus />
        </Field>
        <Field label="Email" htmlFor="email" error={errors.email}>
          <Input id="email" name="email" type="email" autoComplete="email" value={values.email} onChange={onChange} invalid={!!errors.email} />
        </Field>
        <Field label="Parol" htmlFor="password" error={errors.password} hint="Kamida 8 belgi, faqat raqamlardan iborat bo'lmasin.">
          <Input id="password" name="password" type="password" autoComplete="new-password" value={values.password} onChange={onChange} invalid={!!errors.password} />
        </Field>
        <Field label="Parolni tasdiqlang" htmlFor="password_confirm" error={errors.password_confirm}>
          <Input id="password_confirm" name="password_confirm" type="password" autoComplete="new-password" value={values.password_confirm} onChange={onChange} invalid={!!errors.password_confirm} />
        </Field>
        <Button type="submit" className="w-full" loading={submitting}>Ro'yxatdan o'tish</Button>
      </form>
    </AuthShell>
  )
}
