import { useCallback, useEffect, useRef, useState } from 'react'

interface ApiState<T> {
  data: T | null
  loading: boolean
  error: unknown
  retry: () => void
}

interface Settled<T> {
  requestId: string
  data: T | null
  error: unknown
}

// Runs `fn` on mount and whenever `key` changes (e.g. `analysis:${id}`).
// Loading is derived: it's true until a result for the current request arrives,
// so stale responses from an earlier key are never shown.
export function useApi<T>(fn: () => Promise<T>, key: string): ApiState<T> {
  const [attempt, setAttempt] = useState(0)
  const [settled, setSettled] = useState<Settled<T> | null>(null)
  const fnRef = useRef(fn)
  const requestId = `${key}#${attempt}`

  useEffect(() => {
    fnRef.current = fn
  })

  useEffect(() => {
    let cancelled = false
    fnRef.current().then(
      (data) => {
        if (!cancelled) setSettled({ requestId, data, error: null })
      },
      (error: unknown) => {
        if (!cancelled) setSettled({ requestId, data: null, error })
      },
    )
    return () => {
      cancelled = true
    }
  }, [requestId])

  const retry = useCallback(() => setAttempt((n) => n + 1), [])
  const current = settled?.requestId === requestId ? settled : null

  return {
    data: current?.data ?? null,
    error: current?.error ?? null,
    loading: current === null,
    retry,
  }
}
