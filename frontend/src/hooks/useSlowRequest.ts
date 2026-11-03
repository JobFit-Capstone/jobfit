import { useEffect, useState } from 'react'

// True once `pending` has stayed true for longer than `delayMs`. The backend sleeps on
// Render's free tier, so a slow first request usually means the server is waking up.
export function useSlowRequest(pending: boolean, delayMs = 3000): boolean {
  const [slow, setSlow] = useState(false)

  useEffect(() => {
    if (!pending) return
    const timer = setTimeout(() => setSlow(true), delayMs)
    return () => {
      clearTimeout(timer)
      setSlow(false)
    }
  }, [pending, delayMs])

  return pending && slow
}
