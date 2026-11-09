import { useEffect, useState } from 'react'
import { errorMessage } from '../utils/validation'

export function useApi<T>(load: () => Promise<T>) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let active = true
    load().then(
      (value) => { if (active) setData(value) },
      (reason: unknown) => { if (active) setError(errorMessage(reason)) },
    )
    return () => { active = false }
  }, [load, attempt])

  function retry() {
    setData(null)
    setError(null)
    setAttempt((value) => value + 1)
  }

  return { data, setData, error, retry, loading: data === null && error === null }
}
