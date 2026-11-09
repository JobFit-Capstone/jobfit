import { Link, useNavigate, useParams } from 'react-router-dom'
import { Badge } from '../components/JobCard'
import SaveButton from '../components/SaveButton'
import { ErrorMessage, LoadingMessage } from '../components/StatusMessage'
import { useApi } from '../hooks/useApi'
import { useSlowRequest } from '../hooks/useSlowRequest'
import { ApiError, getJob } from '../services/api'
import type { DescriptionCategory, JobDetail } from '../types/api'
import { formatEmploymentType, formatPostedDate, jobLocationLabel } from '../utils/format'
import { errorMessage } from '../utils/validation'
import type { AnalyzePrefill } from './AnalyzePage'

// Used when the posting had no heading of its own for a section.
const CATEGORY_LABELS: Record<DescriptionCategory, string> = {
  overview: 'Overview',
  responsibilities: 'Responsibilities',
  qualifications: 'Qualifications',
  candidate_profile: 'Who you are',
  required: 'Requirements',
  preferred: 'Nice to have',
  benefits: 'Benefits',
  about_company: 'About the company',
  sponsorship: 'Visa sponsorship',
  funding: 'Funding',
  leadership: 'Leadership',
  recent_news: 'Recent news',
  company_details: 'Company details',
  other: 'More details',
}

// Plain text to paste into /analyze: parsed sections when we have them, otherwise the raw description.
function descriptionText(job: JobDetail): string {
  if (job.description_sections.length === 0) return job.description
  return job.description_sections
    .map((section) => [section.heading ?? CATEGORY_LABELS[section.category], section.text].join('\n'))
    .join('\n\n')
}

export default function JobDetailPage() {
  const { id = '' } = useParams()
  const navigate = useNavigate()
  const { data: job, loading, error, retry } = useApi(() => getJob(id), `job:${id}`)
  const slow = useSlowRequest(loading)

  if (loading) return <LoadingMessage label="Loading job…" slow={slow} />

  if (error instanceof ApiError && error.status === 404) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold">Job not found</h1>
        <p className="text-gray-600">This posting doesn't exist or is no longer active.</p>
        <Link to="/jobs" className="text-sm underline">
          Back to jobs
        </Link>
      </div>
    )
  }

  if (error || !job) {
    return <ErrorMessage message={errorMessage(error, "Couldn't load this job.")} onRetry={retry} />
  }

  const location = jobLocationLabel(job)
  const employment = formatEmploymentType(job.employment_type)
  const posted = formatPostedDate(job.posted_at)
  const applyUrl = job.apply_url ?? job.posting_url

  function analyzeThisJob(job: JobDetail) {
    const prefill: AnalyzePrefill = {
      jobTitle: job.company_name ? `${job.title} at ${job.company_name}` : job.title,
      jobDescription: descriptionText(job),
    }
    navigate('/analyze', { state: prefill })
  }

  return (
    <div className="space-y-6">
      <Link to="/jobs" className="text-sm text-gray-600 underline">
        ← Back to jobs
      </Link>

      <section className="space-y-4 rounded-xl border border-gray-200 bg-white p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div className="min-w-0 space-y-1">
            <h1 className="text-2xl font-semibold">{job.title}</h1>
            <p className="text-gray-700">{[job.company_name, location].filter(Boolean).join(' · ') || 'Company not listed'}</p>
            {posted && <p className="text-sm text-gray-500">{posted}</p>}
          </div>
          <div className="shrink-0">
            <SaveButton job={job} />
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          {employment && <Badge>{employment}</Badge>}
          {job.salary_text && <Badge>{job.salary_text}</Badge>}
          {job.department && <Badge>{job.department}</Badge>}
        </div>

        <div className="flex flex-wrap gap-2 pt-1">
          <button
            type="button"
            onClick={() => analyzeThisJob(job)}
            className="rounded-md bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-800"
          >
            Analyze my resume for this job
          </button>
          {applyUrl && (
            // Apply links go to third-party job boards; noopener stops them controlling this tab.
            <a
              href={applyUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="rounded-md border border-gray-300 bg-white px-4 py-2 text-sm font-medium hover:bg-gray-100"
            >
              Apply on company site ↗
            </a>
          )}
        </div>
      </section>

      <section className="space-y-5 rounded-xl border border-gray-200 bg-white p-6">
        {job.description_sections.length > 0 ? (
          job.description_sections.map((section, i) => (
            <div key={i}>
              <h2 className="mb-1.5 text-lg font-semibold">{section.heading ?? CATEGORY_LABELS[section.category]}</h2>
              {/* Section text keeps the posting's own line breaks and bullet characters. */}
              <p className="whitespace-pre-line text-sm leading-relaxed text-gray-800">{section.text}</p>
            </div>
          ))
        ) : (
          <div>
            <h2 className="mb-1.5 text-lg font-semibold">Job description</h2>
            <p className="whitespace-pre-line text-sm leading-relaxed text-gray-800">{job.description}</p>
          </div>
        )}
      </section>
    </div>
  )
}
