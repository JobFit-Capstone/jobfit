import { useState } from 'react'
import { useAuth } from '../context/AuthContext'
import { ApiError, getResumes, matchJob } from '../services/api'
import { loadLastResume } from '../services/lastResume'
import type { JobMatch } from '../types/api'
import { errorMessage } from '../utils/validation'

export default function CompareResumeButton({ jobId }: { jobId: string }) {
  const { session } = useAuth()
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<JobMatch | null>(null)
  const [filename, setFilename] = useState('')

  async function compare() {
    if (!session) return
    setLoading(true)
    setError(null)
    setResult(null)
    try {
      const { items } = await getResumes()
      const selected = loadLastResume(session.user.id)
      const resume = items.find((item) => item.resume_id === selected?.id) ?? items[0]
      if (!resume) {
        setError('Upload a resume first, then return here to compare it.')
        return
      }
      setFilename(resume.filename ?? 'your latest resume')
      setResult(await matchJob(resume.resume_id, jobId))
    } catch (requestError) {
      setError(requestError instanceof ApiError && requestError.status === 409
        ? 'Matching is not ready for this resume or job yet. Please try again later.'
        : errorMessage(requestError, 'Could not compare this job. Please try again.'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="mt-3 space-y-2 text-sm">
      <button
        type="button"
        onClick={compare}
        disabled={loading}
        className="rounded-md border border-gray-300 px-3 py-1.5 hover:bg-gray-100 disabled:opacity-50"
      >
        {loading ? 'Comparing…' : error ? 'Retry comparison' : 'Compare my resume'}
      </button>
      {error && <p role="alert" className="text-red-700">{error}</p>}
      {result && (
        <div role="status" className="space-y-1 rounded-md bg-gray-50 p-3">
          <p className="font-medium">Match score: {result.overall_score.toFixed(1)} / 100</p>
          <p className="text-gray-600">Based on {filename} and this job’s text.</p>
          <p>Matching skills: {result.matching_skills.join(', ') || 'None detected'}</p>
          <p>Missing skills: {result.missing_skills.join(', ') || 'None detected'}</p>
        </div>
      )}
    </div>
  )
}
