import { Sparkles, Upload } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useApi } from '../hooks/useApi'
import { useSlowRequest } from '../hooks/useSlowRequest'
import { ApiError, getJobsForYou } from '../services/api'
import JobBrowser from './JobBrowser'
import { JobBrowserSkeleton } from './Skeleton'
import { ErrorMessage } from './StatusMessage'
import { button, filterChip, sectionTitle } from './ui'

type Experience = 'any' | 'internship' | 'entry'

const preferences: { value: Experience; label: string }[] = [
  { value: 'any', label: 'Any level' },
  { value: 'internship', label: 'Internships' },
  { value: 'entry', label: 'Entry level' },
]

const titleSignals = {
  internship: /\b(intern|internship|co[- ]op)\b/i,
  entry: /\b(entry[- ]level|junior|new grad(?:uate)?|early[- ]career|(?:engineer|developer|analyst)\s+(?:i|1))\b/i,
}

async function loadRecommendations() {
  try {
    return await getJobsForYou()
  } catch (error) {
    if (error instanceof ApiError && error.status === 409) {
      throw new Error('Resume matching is unavailable for your active resume. You can still search for jobs above.')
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
    <section aria-labelledby="for-you-heading" className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="space-y-1">
          <h2 id="for-you-heading" className={`flex items-center gap-2 ${sectionTitle}`}>
            <Sparkles size={20} className="text-sky-ink" aria-hidden /> For You
          </h2>
          {resume && (
            <p className="text-sm text-muted">
              Based on {resume.filename || 'your active resume'} · <Link to="/profile" aria-label="Change active resume" className="font-bold text-navy underline">Change</Link>
            </p>
          )}
        </div>
        {jobs.length > 0 && (
          <div role="group" aria-label="Prefer" className="flex flex-wrap gap-2">
            {preferences.map((option) => (
              <button key={option.value} type="button" aria-pressed={experience === option.value}
                onClick={() => setExperience(option.value)} className={filterChip(experience === option.value)}>
                {option.label}
              </button>
            ))}
          </div>
        )}
      </div>

      {loading && <JobBrowserSkeleton label="Finding jobs for you…" slow={slow} />}
      {error && <ErrorMessage message={error} onRetry={retry} />}
      {data && !resume && (
        <div className="flex flex-wrap items-center gap-4 rounded-[20px] bg-peach px-5 py-4.5">
          <span aria-hidden="true" className="flex size-11 -rotate-6 items-center justify-center rounded-xl bg-orange text-navy">
            <Upload size={22} />
          </span>
          <div className="flex flex-[1_1_260px] flex-col gap-0.5">
            <p className="text-base font-bold">Unlock your match scores</p>
            <p className="text-sm text-peach-deep">Upload a resume and every listing gets a fit score plus the skills you’re missing.</p>
          </div>
          <Link to="/upload" className={button.primary}>Upload a resume</Link>
        </div>
      )}
      {resume && jobs.length === 0 && <p className="text-muted">No recommendations are available yet. You can search for jobs above.</p>}
      {resume && ranked.length > 0 && (
        <JobBrowser resumeId={resume.resume_id} jobs={ranked.slice(0, 12).map((job) => ({
          id: job.job_id,
          title: job.title,
          company: job.company,
          skills: job.matching_skills,
          salary: job.salary_text,
          score: job.overall_score,
        }))} />
      )}
    </section>
  )
}
