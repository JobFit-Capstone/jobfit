import type { JobOut } from '../types/api'

// The backend stores employment_type exactly as each job board sends it
// ("Full-time", "FullTime", "FULLTIME", "FULL_TIME"...), so normalize before mapping.
const EMPLOYMENT_LABELS: Record<string, string> = {
  fulltime: 'Full-time',
  parttime: 'Part-time',
  contract: 'Contract',
  contractor: 'Contract',
  intern: 'Internship',
  internship: 'Internship',
  temporary: 'Temporary',
}

export function formatEmploymentType(raw: string | null): string | null {
  if (!raw) return null
  return EMPLOYMENT_LABELS[raw.toLowerCase().replace(/[^a-z]/g, '')] ?? raw
}

const DAY_MS = 24 * 60 * 60 * 1000

export function formatPostedDate(iso: string | null, now: Date = new Date()): string | null {
  if (!iso) return null
  const posted = new Date(iso)
  if (Number.isNaN(posted.getTime())) return null

  const days = Math.floor((now.getTime() - posted.getTime()) / DAY_MS)
  if (days <= 0) return 'Posted today'
  if (days === 1) return 'Posted yesterday'
  if (days < 30) return `Posted ${days} days ago`
  return `Posted ${posted.toLocaleDateString(undefined, { dateStyle: 'medium' })}`
}

// is_remote can be null when the source didn't say, so only label what we know.
export function jobLocationLabel(job: Pick<JobOut, 'location' | 'is_remote'>): string | null {
  if (job.is_remote) return job.location ? `${job.location} · Remote` : 'Remote'
  return job.location
}
