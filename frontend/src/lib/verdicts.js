export const VERDICTS = {
  PENDING: { label: 'Navbatda', short: 'Navbatda', tone: 'neutral' },
  RUNNING: { label: 'Tekshirilmoqda', short: 'Tekshirilmoqda', tone: 'info' },
  AC: { label: 'Qabul qilindi', short: 'AC', tone: 'ok' },
  WA: { label: "Noto'g'ri javob", short: 'WA', tone: 'bad' },
  TLE: { label: 'Vaqt limiti oshdi', short: 'TLE', tone: 'warn' },
  MLE: { label: 'Xotira limiti oshdi', short: 'MLE', tone: 'warn' },
  RE: { label: 'Ijro xatosi', short: 'RE', tone: 'bad' },
  CE: { label: 'Kompilyatsiya xatosi', short: 'CE', tone: 'neutral' },
  SE: { label: 'Tizim xatosi', short: 'SE', tone: 'neutral' },
  OK: { label: 'Muvaffaqiyatli', short: 'OK', tone: 'ok' },
}

export const isPending = (v) => v === 'PENDING' || v === 'RUNNING'

export const LANGUAGES = [
  { value: 'python', label: 'Python 3', monaco: 'python' },
  { value: 'cpp', label: 'C++17 (GCC)', monaco: 'cpp' },
]

export const languageLabel = (v) => LANGUAGES.find((l) => l.value === v)?.label || v

export const LEVELS = {
  easy: { label: 'Oson', className: 'text-ok' },
  medium: { label: "O'rta", className: 'text-warn' },
  hard: { label: 'Qiyin', className: 'text-bad' },
}

export const VERDICT_FILTERS = ['AC', 'WA', 'TLE', 'MLE', 'RE', 'CE', 'PENDING']
