import { createContext, useCallback, useContext, useMemo, useRef, useState } from 'react'

const ToastContext = createContext(null)

const DOT = { success: 'bg-ok', error: 'bg-bad', info: 'bg-accent' }

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([])
  const idRef = useRef(0)

  const dismiss = useCallback((id) => setToasts((list) => list.filter((t) => t.id !== id)), [])
  const push = useCallback((type, message, timeout = 4000) => {
    const id = ++idRef.current
    setToasts((list) => [...list.slice(-3), { id, type, message }])
    if (timeout) setTimeout(() => dismiss(id), timeout)
  }, [dismiss])

  const toast = useMemo(() => ({
    success: (m, t) => push('success', m, t),
    error: (m, t) => push('error', m, t ?? 6000),
    info: (m, t) => push('info', m, t),
  }), [push])

  return (
    <ToastContext.Provider value={toast}>
      {children}
      <div className="pointer-events-none fixed bottom-4 right-4 z-[100] flex w-[calc(100%-2rem)] max-w-sm flex-col gap-2" aria-live="polite">
        {toasts.map((t) => (
          <div key={t.id} role="status" className="animate-fade-in pointer-events-auto flex items-start gap-3 rounded-lg border border-line bg-surface px-4 py-3 text-sm text-fg shadow-lg">
            <span className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${DOT[t.type]}`} />
            <p className="flex-1 leading-snug">{t.message}</p>
            <button type="button" onClick={() => dismiss(t.id)} className="text-subtle hover:text-fg" aria-label="Yopish">&times;</button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}

export function useToast() {
  return useContext(ToastContext)
}
