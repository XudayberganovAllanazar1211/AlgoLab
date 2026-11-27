import { useCallback, useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import api, { errorMessage } from '../api/client'

/** GET ``url`` with ``params``; re-fetches when either changes. */
export function useFetch(url, params, { enabled = true, interval = 0 } = {}) {
  const [state, setState] = useState({ data: null, error: null, loading: Boolean(url && enabled) })
  const key = JSON.stringify(params || {})
  const reqId = useRef(0)

  const load = useCallback(async (silent = false) => {
    if (!url || !enabled) return
    const id = ++reqId.current
    if (!silent) setState((s) => ({ ...s, loading: true, error: null }))
    try {
      const { data } = await api.get(url, { params: JSON.parse(key) })
      if (id === reqId.current) setState({ data, error: null, loading: false })
    } catch (error) {
      if (id === reqId.current) setState((s) => ({ data: silent ? s.data : null, error: errorMessage(error), status: error.response?.status, loading: false }))
    }
  }, [url, key, enabled])

  useEffect(() => { load() }, [load])
  useEffect(() => {
    if (!interval) return undefined
    const id = setInterval(() => load(true), interval)
    return () => clearInterval(id)
  }, [interval, load])

  return { ...state, reload: load, setData: (data) => setState((s) => ({ ...s, data })) }
}

/** Query-string backed filter state. */
export function useQueryState(defaults) {
  const [params, setParams] = useSearchParams()
  const values = {}
  for (const [k, v] of Object.entries(defaults)) values[k] = params.get(k) ?? v
  const update = useCallback((patch) => {
    setParams((prev) => {
      const next = new URLSearchParams(prev)
      for (const [k, v] of Object.entries(patch)) {
        if (v === '' || v === null || v === undefined || v === defaults[k]) next.delete(k)
        else next.set(k, String(v))
      }
      if (!('page' in patch)) next.delete('page')
      return next
    }, { replace: true })
  }, [setParams]) // eslint-disable-line react-hooks/exhaustive-deps
  return [values, update]
}

export function useDebounced(value, delay = 300) {
  const [v, setV] = useState(value)
  useEffect(() => {
    const id = setTimeout(() => setV(value), delay)
    return () => clearTimeout(id)
  }, [value, delay])
  return v
}

/** Polls ``url`` until ``isDone(data)``; returns the latest data. */
export function usePoll(url, isDone, interval = 1000) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  useEffect(() => {
    if (!url) { setData(null); return undefined }
    let alive = true
    let timer
    const tick = async () => {
      try {
        const { data: d } = await api.get(url)
        if (!alive) return
        setData(d)
        setError(null)
        if (!isDone(d)) timer = setTimeout(tick, interval)
      } catch (e) {
        if (!alive) return
        setError(errorMessage(e))
        timer = setTimeout(tick, interval * 3)
      }
    }
    tick()
    return () => { alive = false; clearTimeout(timer) }
  }, [url]) // eslint-disable-line react-hooks/exhaustive-deps
  return { data, error }
}

export function useDocumentTitle(title) {
  useEffect(() => {
    document.title = title ? `${title} — AlgoLab` : 'AlgoLab — sport dasturlash platformasi'
  }, [title])
}
