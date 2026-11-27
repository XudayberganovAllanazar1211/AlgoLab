const MONTHS = ['yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avgust', 'sentabr', 'oktabr', 'noyabr', 'dekabr']
const pad = (n) => String(n).padStart(2, '0')

export function formatDate(value, { time = true, year = true } = {}) {
  if (!value) return '—'
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return '—'
  let s = `${d.getDate()}-${MONTHS[d.getMonth()]}`
  if (year) s += `, ${d.getFullYear()}`
  if (time) s += `, ${pad(d.getHours())}:${pad(d.getMinutes())}`
  return s
}

export function formatRelative(value, now = Date.now()) {
  if (!value) return '—'
  const diff = Math.round((now - new Date(value).getTime()) / 1000)
  if (diff < 0) return formatDate(value)
  if (diff < 45) return 'hozirgina'
  if (diff < 3600) return `${Math.max(1, Math.round(diff / 60))} daqiqa oldin`
  if (diff < 86400) return `${Math.round(diff / 3600)} soat oldin`
  if (diff < 2 * 86400) return 'kecha'
  if (diff < 30 * 86400) return `${Math.round(diff / 86400)} kun oldin`
  return formatDate(value, { time: false })
}

export function formatDuration(totalSeconds) {
  const s = Math.max(0, Math.floor(totalSeconds))
  const days = Math.floor(s / 86400)
  const h = Math.floor((s % 86400) / 3600)
  const m = Math.floor((s % 3600) / 60)
  const sec = s % 60
  const hms = `${pad(h)}:${pad(m)}:${pad(sec)}`
  return days > 0 ? `${days} kun ${hms}` : hms
}

export function formatMinutes(minutes) {
  const h = Math.floor(minutes / 60)
  const m = minutes % 60
  if (!h) return `${m} daqiqa`
  return m ? `${h} soat ${m} daqiqa` : `${h} soat`
}

export function formatTime(ms) {
  return ms === null || ms === undefined ? '—' : `${ms} ms`
}

export function formatMemory(kb) {
  if (kb === null || kb === undefined) return '—'
  if (kb < 1024) return `${kb} KB`
  return `${(kb / 1024).toFixed(1)} MB`
}

export function formatNumber(n) {
  if (n === null || n === undefined) return '—'
  return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ' ')
}
