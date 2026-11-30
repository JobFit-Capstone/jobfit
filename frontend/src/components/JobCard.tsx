import { CalendarDays, ExternalLink, MapPin } from 'lucide-react'
import { Link } from 'react-router-dom'
import type { JobOut } from '../types/api'
import CompanyMark from './CompanyMark'
import SaveButton from './SaveButton'
import { button, chip } from './ui'

const employmentLabels: Record<string, string> = {
  fulltime: 'Full-time',
  parttime: 'Part-time',
  contract: 'Contract',
  contractor: 'Contract',
  intern: 'Internship',
  internship: 'Internship',
  temporary: 'Temporary',
}

function formatPostedDate(value: string | null) {
  if (!value) return null
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return null

  const days = Math.floor((Date.now() - date.getTime()) / 86_400_000)
  if (days <= 0) return 'Posted today'
  if (days === 1) return 'Posted yesterday'
  if (days < 30) return `Posted ${days} days ago`
  return `Posted ${date.toLocaleDateString(undefined, { dateStyle: 'medium' })}`
}

function jobFacts(job: JobOut) {
  const employment = job.employment_type
  const tags = [
    employment && (employmentLabels[employment.toLowerCase().replace(/[^a-z]/g, '')] ?? employment),
    job.salary_text?.trim() || 'Pay not listed',
    job.department,
  ].filter((tag): tag is string => Boolean(tag))
  const location = [job.location, job.is_remote && 'Remote'].filter(Boolean).join(' · ')
  return { tags: [...new Set(tags)], location, posted: formatPostedDate(job.posted_at), applyUrl: applyLink(job) }
}

// Company, location, and tags, under the job page's header.
export function JobFacts({ job }: { job: JobOut }) {
  const { tags, location, posted } = jobFacts(job)
  return (
    <section aria-label="Job details" className="flex flex-wrap items-center gap-4 rounded-3xl border border-line bg-white p-6">
      <CompanyMark name={job.company_name} size="lg" />
      <div className="min-w-0 flex-1 space-y-2">
        <p className="font-bold">{[job.company_name || 'Company not listed', location].filter(Boolean).join(' · ')}</p>
        {(tags.length > 0 || posted) && (
          <div className="flex flex-wrap gap-1.5">
            {tags.map((tag) => <span key={tag} className={chip.neutral}>{tag}</span>)}
            {posted && <span className={chip.neutral}>{posted}</span>}
          </div>
        )}
      </div>
    </section>
  )
}

function applyLink(job: JobOut) {
  return job.apply_url && /^https?:\/\//i.test(job.apply_url) ? job.apply_url : null
}

// `detail` is the top of a posting beside the job list; otherwise a card in the saved-jobs grid.
export default function JobCard({ job, detail = false }: { job: JobOut; detail?: boolean }) {
  const { tags, location, posted, applyUrl } = jobFacts(job)
  const company = job.company_name || 'Company not listed'

  if (detail) {
    return (
      <article className="space-y-5 rounded-3xl border border-line bg-white p-6">
        <div className="flex items-center gap-3.5">
          <CompanyMark name={job.company_name} size="lg" />
          <div className="min-w-0 space-y-1">
            <h1 className="font-display text-2xl font-extrabold tracking-[-0.015em]">{job.title}</h1>
            <p className="text-sm text-muted">{[company, location].filter(Boolean).join(' · ')}</p>
          </div>
        </div>
        {(tags.length > 0 || posted) && (
          <div className="flex flex-wrap gap-1.5">
            {tags.map((tag) => <span key={tag} className={chip.neutral}>{tag}</span>)}
            {posted && <span className={chip.neutral}>{posted}</span>}
          </div>
        )}
        <div className="flex flex-wrap items-start gap-2.5">
          {applyUrl && (
            <a href={applyUrl} target="_blank" rel="noreferrer" className={button.primary}>
              Apply <ExternalLink size={16} aria-hidden />
            </a>
          )}
          <SaveButton job={job} />
        </div>
      </article>
    )
  }

  return (
    <article className="flex flex-col gap-3.5 rounded-[22px] border border-line bg-white p-5">
      <CompanyMark name={job.company_name} />
      <div className="space-y-1">
        <h2 className="text-[17px] font-bold">
          <Link to={`/jobs/${job.id}`} className="hover:underline">{job.title}</Link>
        </h2>
        <p className="text-sm text-muted">{company}</p>
      </div>
      <div className="flex flex-col gap-1.5 rounded-[14px] bg-gray-50 px-3.5 py-2.5 text-[13px] font-bold text-ink-2">
        {location && <span className="flex items-center gap-2"><MapPin size={16} aria-hidden />{location}</span>}
        <span className="flex items-center gap-2"><CalendarDays size={16} aria-hidden />{posted ?? 'Posting date not listed'}</span>
      </div>
      {tags.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          {tags.map((tag) => <span key={tag} className={chip.neutral}>{tag}</span>)}
        </div>
      )}
      <div className="mt-auto flex flex-wrap items-start gap-2 pt-1">
        <Link to={`/jobs/${job.id}`} className={`${button.primary} flex-1`}>View listing</Link>
        {applyUrl && (
          <a href={applyUrl} target="_blank" rel="noreferrer" aria-label={`Apply to ${job.title}`} title="Apply" className={`${button.icon} size-11`}>
            <ExternalLink size={18} aria-hidden />
          </a>
        )}
        <SaveButton job={job} compact />
      </div>
    </article>
  )
}
