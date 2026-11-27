import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi, beforeEach } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'

vi.mock('../api/client', async (orig) => {
  const actual = await orig()
  const get = vi.fn((url) => {
    if (url === '/stats/home/') {
      return Promise.resolve({ data: { stats: { problems: 15, users: 7, submissions: 40, accepted: 30, contests: 3 }, recent_problems: [{ code: 'AL001', title: "Ikki son yig'indisi", difficulty: 800, level: 'easy', tags: ['Matematika'] }], upcoming_contests: [], popular_tags: [{ name: 'Graflar', slug: 'graflar', count: 3 }], top_users: [] } })
    }
    return Promise.resolve({ data: { results: [], count: 0, page: 1, num_pages: 1 } })
  })
  return { ...actual, default: { ...actual.default, get, post: vi.fn() } }
})

import App from '../App'
import { AuthProvider } from '../context/AuthContext'
import { ThemeProvider } from '../context/ThemeContext'
import { ToastProvider } from '../context/ToastContext'
import { validateLogin, validateRegister } from '../pages/AuthPages'
import { validateContest } from '../pages/ContestFormPage'
import { Markdown } from '../lib/markdown'
import { formatDate, formatDuration, formatMemory, formatRelative } from '../lib/format'
import { VerdictBadge } from '../components/common'

function renderApp(path) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <ThemeProvider><ToastProvider><AuthProvider><App /></AuthProvider></ToastProvider></ThemeProvider>
    </MemoryRouter>,
  )
}

beforeEach(() => {
  window.matchMedia = window.matchMedia || (() => ({ matches: false, addEventListener() {}, removeEventListener() {} }))
  localStorage.clear()
})

describe('routing', () => {
  it('renders the homepage in Uzbek with live stats', async () => {
    renderApp('/')
    expect(screen.getByText(/Algoritmlarni yeching/)).toBeInTheDocument()
    expect(await screen.findByText("Ikki son yig'indisi")).toBeInTheDocument()
    expect(screen.getAllByText('Masalalar').length).toBeGreaterThan(0)
  })

  it('shows the 404 page for unknown routes', () => {
    renderApp('/nope/123')
    expect(screen.getByText('Sahifa topilmadi')).toBeInTheDocument()
  })

  it('redirects protected routes to login', async () => {
    renderApp('/settings')
    expect(await screen.findByText('Hisobingizga kiring')).toBeInTheDocument()
  })

  it('login form validates before calling the API', async () => {
    renderApp('/login')
    fireEvent.click(screen.getAllByRole('button', { name: 'Kirish' }).find((b) => b.type === 'submit'))
    await waitFor(() => expect(screen.getByText('Parolni kiriting.')).toBeInTheDocument())
  })
})

describe('validators', () => {
  it('validates registration', () => {
    expect(validateRegister({ username: 'a', email: 'x', password: '123', password_confirm: '1' })).toMatchObject({
      username: expect.any(String), email: expect.any(String), password: expect.any(String), password_confirm: expect.any(String),
    })
    expect(validateRegister({ username: 'ali_01', email: 'ali@example.com', password: 'Secret-pass1', password_confirm: 'Secret-pass1' })).toEqual({})
    expect(validateRegister({ username: 'ali', email: 'a@b.uz', password: '1234567890', password_confirm: '1234567890' }).password).toBeTruthy()
  })
  it('validates login', () => {
    expect(validateLogin({ username: '', password: '' })).toHaveProperty('username')
    expect(validateLogin({ username: 'ali', password: 'x' })).toEqual({})
  })
  it('validates contests', () => {
    const base = { title: 'Raund', start: '2030-01-01T10:00', duration: '120', problems: [{ problem: 'AL001', points: 500 }] }
    expect(validateContest(base)).toEqual({})
    expect(validateContest({ ...base, duration: '2' })).toHaveProperty('end_time')
    expect(validateContest({ ...base, problems: [{ problem: 'AL001', points: 500 }, { problem: 'al001', points: 500 }] })).toHaveProperty('problems')
  })
})

describe('statement renderer', () => {
  it('renders math, code and lists without injecting HTML', () => {
    const html = renderToStaticMarkup(<Markdown text={'Toping $a_i \\le 10^9$ va `code`\n\n- birinchi\n- ikkinchi\n\n<img src=x onerror=alert(1)>'} />)
    expect(html).toContain('<sub>i</sub>')
    expect(html).toContain('≤')
    expect(html).toContain('<sup>9</sup>')
    expect(html).toContain('<code>code</code>')
    expect(html).toContain('<li>birinchi</li>')
    expect(html).not.toContain('<img')
    expect(html).toContain('&lt;img')
  })
})

describe('formatting', () => {
  it('formats dates and durations in Uzbek', () => {
    expect(formatDate('2026-11-26T10:05:00', { time: true })).toBe('26-noyabr, 2026, 10:05')
    expect(formatDuration(3 * 86400 + 3661)).toBe('3 kun 01:01:01')
    expect(formatMemory(2048)).toBe('2.0 MB')
    expect(formatRelative(new Date(Date.now() - 120000).toISOString())).toBe('2 daqiqa oldin')
  })
  it('renders verdict badges with Uzbek labels', () => {
    render(<VerdictBadge verdict="WA" failedTest={3} />)
    expect(screen.getByText(/Noto'g'ri javob/)).toBeInTheDocument()
    expect(screen.getByText(/3-test/)).toBeInTheDocument()
  })
})
