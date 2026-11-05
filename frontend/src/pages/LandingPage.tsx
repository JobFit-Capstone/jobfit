import { useEffect, useState } from 'react'
import { Navigate } from 'react-router-dom'
import { ErrorMessage, LoadingMessage } from '../components/StatusMessage'
import { useAuth } from '../context/AuthContext'
import { getResumes } from '../services/api'
import { clearLastResume, saveLastResume } from '../services/lastResume'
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
      // The backend returns the user's resumes newest first.
      const latest = items[0]
      if (latest) {
        saveLastResume(userId, { id: latest.resume_id, filename: latest.filename ?? 'Resume' })
      } else {
        clearLastResume(userId)
      }
      setDestination({ userId, path: latest ? '/jobs' : '/upload' })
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
  return <LoadingMessage label="Checking your resumes…" />
}
