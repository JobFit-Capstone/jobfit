import { Sparkles } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useApi } from '../hooks/useApi'
import { useSlowRequest } from '../hooks/useSlowRequest'
import { ApiError, getJobsForYou } from '../services/api'
import { ErrorMessage, LoadingMessage } from './StatusMessage'

type Experience = 'any' | 'internship' | 'entry'

const titleSignals = {
  internship: /\b(intern|internship|co[- ]op)\b/i,
  entry: /\b(entry[- ]level|junior|new grad(?:uate)?|early[- ]career|(?:engineer|developer|analyst)\s+(?:i|1))\b/i,
}

async function loadRecommendations() {
  try {
    return await getJobsForYou()
  } catch (error) {
    if (error instanceof ApiError && error.status === 409) {
      throw new Error('Resume matching is unavailable for your latest resume. You can still search for jobs above.')
    }
    throw error
  }
}

export default function ForYouJobs() {
  const { data, error, loading, retry } = useApi(loadRecommendations)
  const slow = useSlowRequest(loading)
  const [experience, setExperience] = useState<Experience>('any')
  const signal = experience === 'any' ? null : titleSignals[experience]
  const jobs = data?.jobs ?? []
  const ranked = signal
    ? [...jobs].sort((a, b) => Number(signal.test(b.title)) - Number(signal.test(a.title)))
    : jobs
  const resume = data?.resume

  return (
    <section aria-labelledby="for-you-heading" className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 id="for-you-heading" className="flex items-center gap-2 text-xl font-semibold">
            <Sparkles size={20} aria-hidden /> For You
          </h2>
          {resume && <p className="text-sm text-gray-600">Based on {resume.filename || 'your latest resume'}</p>}
        </div>
        {jobs.length > 0 && (
          <label className="flex items-center gap-2 text-sm">
            Prefer
            <select value={experience} onChange={(event) => setExperience(event.target.value as Experience)}
              className="rounded-md border border-gray-300 bg-white px-2 py-1.5">
              <option value="any">Any experience level</option>
              <option value="internship">Internships</option>
              <option value="entry">Entry level</option>
            </select>
          </label>
        )}
      </div>

      {loading && <LoadingMessage label="Finding jobs for you…" slow={slow} />}
      {error && <ErrorMessage message={error} onRetry={retry} />}
      {data && !resume && (
        <p><Link to="/upload" className="underline">Upload a resume</Link> to see personalized jobs here.</p>
      )}
      {resume && jobs.length === 0 && <p>No recommendations are available yet. You can search for jobs above.</p>}
      {resume && ranked.slice(0, 12).map((job) => (
        <article key={job.job_id} className="relative space-y-2 rounded-xl border border-gray-200 bg-white p-4 hover:border-gray-400">
          <div>
            <h3 className="font-semibold">
              <Link
                to={`/jobs/${job.job_id}`}
                className="after:absolute after:inset-0 after:rounded-xl focus-visible:after:outline-2"
              >
                {job.title}
              </Link>
            </h3>
            <p className="text-sm text-gray-600">{job.company || 'Company not listed'}</p>
          </div>
          {job.matching_skills.length > 0 && (
            <p className="text-sm">Skills in both your resume and this posting: {job.matching_skills.slice(0, 4).join(', ')}</p>
          )}
          <div className="flex flex-wrap gap-4 text-sm">
            <Link className="relative underline" to={`/analyze?job=${job.job_id}&resume=${resume.resume_id}`}>
              Compare with this resume
            </Link>
          </div>
        </article>
      ))}
    </section>
  )
}
