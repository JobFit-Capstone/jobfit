import { useEffect, useState } from 'react'
import { Navigate } from 'react-router-dom'
import { PageSkeleton } from '../components/Skeleton'
import { ErrorMessage } from '../components/StatusMessage'
import { useAuth } from '../context/AuthContext'
import { getResumes } from '../services/api'
import { errorMessage } from '../utils/validation'

export default function LandingPage() {
  const { session } = useAuth()
  const userId = session?.user.id
  const [destination, setDestination] = useState<{ userId: string; path: string } | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    if (!userId) return
    let active = true

    getResumes().then(({ items }) => {
      if (!active) return
      setError(null)
      setDestination({ userId, path: items.length > 0 ? '/jobs' : '/upload' })
    }).catch((requestError) => {
      if (active) setError(errorMessage(requestError, 'Could not check your resumes. Please try again.'))
    })

    return () => { active = false }
  }, [userId, attempt])

  if (error) return <ErrorMessage message={error} onRetry={() => {
    setError(null)
    setAttempt((value) => value + 1)
  }} />
  if (destination && destination.userId === userId) return <Navigate to={destination.path} replace />
  return <PageSkeleton label="Checking your resumes…" />
}
