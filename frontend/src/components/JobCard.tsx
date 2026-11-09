import { Link } from 'react-router-dom'
import type { JobOut } from '../types/api'
import { formatEmploymentType, formatPostedDate, jobLocationLabel } from '../utils/format'
import SaveButton from './SaveButton'

export function Badge({ children }: { children: string }) {
  return <span className="rounded-full bg-gray-100 px-2.5 py-0.5 text-xs font-medium text-gray-700">{children}</span>
}

export default function JobCard({ job }: { job: JobOut }) {
  const location = jobLocationLabel(job)
  const employment = formatEmploymentType(job.employment_type)
  const posted = formatPostedDate(job.posted_at)

  return (
    <article className="flex flex-col gap-3 rounded-xl border border-gray-200 bg-white p-5 sm:flex-row sm:items-start sm:justify-between">
      <div className="min-w-0 space-y-1.5">
        <h2 className="text-lg font-semibold">
          <Link to={`/jobs/${job.id}`} className="hover:underline">
            {job.title}
          </Link>
        </h2>
        {/* Company and location can both be missing depending on the job source. */}
        <p className="text-sm text-gray-700">{[job.company_name, location].filter(Boolean).join(' · ') || 'Company not listed'}</p>
        <div className="flex flex-wrap gap-2">
          {employment && <Badge>{employment}</Badge>}
          {job.salary_text && <Badge>{job.salary_text}</Badge>}
          {job.department && <Badge>{job.department}</Badge>}
        </div>
        {posted && <p className="text-xs text-gray-500">{posted}</p>}
      </div>
      <div className="shrink-0">
        <SaveButton job={job} />
      </div>
    </article>
  )
}
