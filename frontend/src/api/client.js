import axios from 'axios'

const ACCESS_KEY = 'algolab:access'
const REFRESH_KEY = 'algolab:refresh'

function read(key) {
  try { return localStorage.getItem(key) } catch { return null }
}
function write(key, value) {
  try {
    if (value) localStorage.setItem(key, value)
    else localStorage.removeItem(key)
  } catch { /* storage unavailable */ }
}

export const tokens = {
  get access() { return read(ACCESS_KEY) },
  get refresh() { return read(REFRESH_KEY) },
  set({ access, refresh }) {
    if (access !== undefined) write(ACCESS_KEY, access)
    if (refresh !== undefined) write(REFRESH_KEY, refresh)
  },
  clear() { write(ACCESS_KEY, null); write(REFRESH_KEY, null) },
}

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api',
  timeout: 20000,
})

api.interceptors.request.use((config) => {
  const access = tokens.access
  if (access) config.headers.Authorization = `Bearer ${access}`
  return config
})

let refreshing = null
const listeners = new Set()
export function onAuthLost(fn) { listeners.add(fn); return () => listeners.delete(fn) }

async function refreshAccess() {
  const refresh = tokens.refresh
  if (!refresh) throw new Error('no refresh token')
  const { data } = await axios.post(`${api.defaults.baseURL}/auth/refresh/`, { refresh })
  tokens.set({ access: data.access, refresh: data.refresh || refresh })
  return data.access
}

api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config
    const status = error.response?.status
    if (status === 401 && original && !original._retried && tokens.refresh && !original.url.includes('/auth/')) {
      original._retried = true
      try {
        refreshing = refreshing || refreshAccess().finally(() => { refreshing = null })
        const access = await refreshing
        original.headers.Authorization = `Bearer ${access}`
        return api(original)
      } catch {
        tokens.clear()
        listeners.forEach((fn) => fn())
      }
    }
    return Promise.reject(error)
  },
)

/** Human readable (Uzbek) message for any API error. */
export function errorMessage(error, fallback = "Xatolik yuz berdi. Qayta urinib ko'ring.") {
  if (!error) return fallback
  if (error.response?.data?.detail) return error.response.data.detail
  if (error.code === 'ECONNABORTED') return "Server javob bermadi. Internet aloqasini tekshiring."
  if (!error.response) return "Serverga ulanib bo'lmadi."
  if (error.response.status >= 500) return "Serverda xatolik yuz berdi."
  return fallback
}

/** Per-field errors returned by the API ({field: [messages]}). */
export function fieldErrors(error) {
  const errors = error?.response?.data?.errors || {}
  const out = {}
  for (const [key, value] of Object.entries(errors)) out[key] = Array.isArray(value) ? value[0] : String(value)
  return out
}

export default api
