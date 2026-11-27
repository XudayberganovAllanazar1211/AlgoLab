import { useRef, useState } from 'react'
import api, { errorMessage, fieldErrors, tokens } from '../api/client'
import { Avatar } from '../components/common'
import { Container } from '../components/layout'
import { Alert, Button, Card, CardHeader, Checkbox, Field, Input, PageHeader, Textarea } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { useDocumentTitle } from '../lib/hooks'

function ProfileForm() {
  const { user, setUser } = useAuth()
  const toast = useToast()
  const [values, setValues] = useState({ email: user.email, ...user.profile })
  const [errors, setErrors] = useState({})
  const [saving, setSaving] = useState(false)
  const set = (k) => (e) => setValues((v) => ({ ...v, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value }))

  const onSubmit = async (e) => {
    e.preventDefault()
    const errs = {}
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(values.email)) errs.email = "Email manzili noto'g'ri."
    if ((values.bio || '').length > 500) errs.bio = "500 belgidan oshmasin."
    setErrors(errs)
    if (Object.keys(errs).length) return
    setSaving(true)
    try {
      const { data } = await api.patch('/auth/me/', values)
      setUser(data)
      toast.success('Profil saqlandi')
    } catch (err) {
      setErrors(fieldErrors(err))
      toast.error(errorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  return (
    <form onSubmit={onSubmit} noValidate>
      <Card padded={false}>
        <CardHeader title="Profil ma'lumotlari" subtitle="Bu ma'lumotlar ommaviy profilingizda ko'rinadi (emaildan tashqari)." />
        <div className="grid gap-4 p-5 sm:grid-cols-2">
          <Field label="Email" htmlFor="email" error={errors.email}><Input id="email" type="email" value={values.email} onChange={set('email')} invalid={!!errors.email} /></Field>
          <Field label="To'liq ism" htmlFor="full_name" error={errors.full_name}><Input id="full_name" value={values.full_name} onChange={set('full_name')} maxLength={80} /></Field>
          <Field label="Mamlakat" htmlFor="country"><Input id="country" value={values.country} onChange={set('country')} maxLength={60} /></Field>
          <Field label="Shahar" htmlFor="city"><Input id="city" value={values.city} onChange={set('city')} maxLength={60} /></Field>
          <Field label="Tashkilot (maktab, universitet)" htmlFor="organization" className="sm:col-span-2"><Input id="organization" value={values.organization} onChange={set('organization')} maxLength={100} /></Field>
          <Field label="O'zim haqimda" htmlFor="bio" error={errors.bio} hint={`${(values.bio || '').length}/500`} className="sm:col-span-2"><Textarea id="bio" rows={3} value={values.bio} onChange={set('bio')} /></Field>
          <div className="sm:col-span-2"><Checkbox label="Yuborishlarimni boshqa foydalanuvchilarga ko'rsatish" checked={values.show_submissions_publicly} onChange={set('show_submissions_publicly')} /></div>
        </div>
        <div className="flex justify-end border-t border-line px-5 py-3"><Button type="submit" loading={saving}>Saqlash</Button></div>
      </Card>
    </form>
  )
}

function AvatarForm() {
  const { user, setUser } = useAuth()
  const toast = useToast()
  const input = useRef(null)
  const [busy, setBusy] = useState(false)
  const upload = async (file) => {
    if (!file) return
    if (file.size > 2 * 1024 * 1024) { toast.error('Rasm hajmi 2 MB dan oshmasligi kerak.'); return }
    const form = new FormData()
    form.append('avatar', file)
    setBusy(true)
    try {
      const { data } = await api.post('/auth/me/avatar/', form)
      setUser({ ...user, avatar: data.avatar })
      toast.success('Avatar yangilandi')
    } catch (e) {
      toast.error(errorMessage(e))
    } finally {
      setBusy(false)
      input.current.value = ''
    }
  }
  const remove = async () => {
    setBusy(true)
    try {
      await api.delete('/auth/me/avatar/')
      setUser({ ...user, avatar: null })
    } catch (e) {
      toast.error(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }
  return (
    <Card className="flex flex-wrap items-center gap-5">
      <Avatar user={user} size={64} />
      <div className="flex-1">
        <p className="font-medium text-fg">Avatar</p>
        <p className="text-sm text-muted">PNG, JPG, WEBP yoki GIF, 2 MB gacha.</p>
      </div>
      <input ref={input} type="file" accept="image/png,image/jpeg,image/webp,image/gif" className="hidden" onChange={(e) => upload(e.target.files[0])} />
      <div className="flex gap-2">
        <Button variant="secondary" size="sm" loading={busy} onClick={() => input.current.click()}>Yuklash</Button>
        {user.avatar && <Button variant="ghost" size="sm" onClick={remove} disabled={busy}>O'chirish</Button>}
      </div>
    </Card>
  )
}

function PasswordForm() {
  const toast = useToast()
  const [values, setValues] = useState({ old_password: '', new_password: '', new_password_confirm: '' })
  const [errors, setErrors] = useState({})
  const [saving, setSaving] = useState(false)
  const set = (k) => (e) => setValues((v) => ({ ...v, [k]: e.target.value }))
  const onSubmit = async (e) => {
    e.preventDefault()
    const errs = {}
    if (!values.old_password) errs.old_password = 'Joriy parolni kiriting.'
    if (values.new_password.length < 8) errs.new_password = "Kamida 8 belgi bo'lishi kerak."
    if (values.new_password !== values.new_password_confirm) errs.new_password_confirm = 'Parollar mos kelmadi.'
    setErrors(errs)
    if (Object.keys(errs).length) return
    setSaving(true)
    try {
      const { data } = await api.post('/auth/change-password/', values)
      tokens.set({ access: data.access, refresh: data.refresh })
      setValues({ old_password: '', new_password: '', new_password_confirm: '' })
      toast.success(data.detail)
    } catch (err) {
      setErrors(fieldErrors(err))
    } finally {
      setSaving(false)
    }
  }
  return (
    <form onSubmit={onSubmit} noValidate>
      <Card padded={false}>
        <CardHeader title="Parolni o'zgartirish" />
        <div className="grid gap-4 p-5 sm:grid-cols-3">
          <Field label="Joriy parol" htmlFor="old_password" error={errors.old_password}><Input id="old_password" type="password" autoComplete="current-password" value={values.old_password} onChange={set('old_password')} invalid={!!errors.old_password} /></Field>
          <Field label="Yangi parol" htmlFor="new_password" error={errors.new_password}><Input id="new_password" type="password" autoComplete="new-password" value={values.new_password} onChange={set('new_password')} invalid={!!errors.new_password} /></Field>
          <Field label="Yangi parolni takrorlang" htmlFor="new_password_confirm" error={errors.new_password_confirm}><Input id="new_password_confirm" type="password" autoComplete="new-password" value={values.new_password_confirm} onChange={set('new_password_confirm')} invalid={!!errors.new_password_confirm} /></Field>
        </div>
        <div className="flex justify-end border-t border-line px-5 py-3"><Button type="submit" loading={saving}>Parolni yangilash</Button></div>
      </Card>
    </form>
  )
}

export default function SettingsPage() {
  useDocumentTitle('Sozlamalar')
  const { user } = useAuth()
  return (
    <Container className="max-w-3xl space-y-6">
      <PageHeader title="Sozlamalar" subtitle={`@${user.username} hisobi`} />
      <AvatarForm />
      <ProfileForm />
      <PasswordForm />
      <Alert>Foydalanuvchi nomini o'zgartirib bo'lmaydi. Reyting faqat musobaqa natijalari asosida hisoblanadi.</Alert>
    </Container>
  )
}
