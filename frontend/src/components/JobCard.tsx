import { ExternalLink, MapPin } from 'lucide-react'
import { Link } from 'react-router-dom'
import type { JobOut } from '../types/api'
import SaveButton from './SaveButton'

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

export default function JobCard({ job, detail = false }: { job: JobOut; detail?: boolean }) {
  const employment = job.employment_type
  const tags = [
    employment && (employmentLabels[employment.toLowerCase().replace(/[^a-z]/g, '')] ?? employment),
    job.salary_text?.trim() || 'Pay not listed',
    job.department,
  ].filter(Boolean)
  const location = [job.location, job.is_remote && 'Remote'].filter(Boolean).join(' · ')
  const posted = formatPostedDate(job.posted_at)

  return (
    <article className="flex flex-wrap items-start justify-between gap-4 rounded-xl border border-gray-200 bg-white p-5">
      <div className="space-y-2">
        {detail ? (
          <h1 className="text-lg font-semibold">{job.title}</h1>
        ) : (
          <h2 className="text-lg font-semibold">
            <Link to={`/jobs/${job.id}`} className="hover:underline">{job.title}</Link>
          </h2>
        )}
        <p className="text-sm text-gray-700">{job.company_name || 'Company not listed'}</p>
        {location && <p className="flex items-center gap-1 text-sm text-gray-600"><MapPin size={14} aria-hidden />{location}</p>}
        {tags.length > 0 && (
          <div className="flex flex-wrap gap-2">
            {[...new Set(tags)].map((tag) => <span key={tag} className="rounded-full bg-gray-100 px-2.5 py-0.5 text-xs">{tag}</span>)}
          </div>
        )}
        {posted && <p className="text-xs text-gray-600">{posted}</p>}
        {job.apply_url && /^https?:\/\//i.test(job.apply_url) && (
          <a href={job.apply_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-sm underline">
            Apply <ExternalLink size={14} aria-hidden />
          </a>
        )}
      </div>
      <SaveButton job={job} />
    </article>
  )
}
