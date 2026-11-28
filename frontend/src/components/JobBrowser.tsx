import { ArrowUpRight, Banknote, CircleCheck, MapPin, Sparkles } from 'lucide-react'
import { useCallback, useState } from 'react'
import { Link } from 'react-router-dom'
import { useApi } from '../hooks/useApi'
import { getJob, getJobSkillOverlap } from '../services/api'
import type { JobDetail } from '../types/api'
import JobCard from './JobCard'
import { JobDetailSkeleton, SkillOverlapSkeleton } from './Skeleton'
import { ErrorMessage } from './StatusMessage'

interface BrowserJob {
  id: string
  title: string
  company: string | null
  location?: string | null
  salary?: string | null
  skills?: string[]
}

const summaryGroups = [
  { category: 'required', label: 'Requirements' },
  { category: 'responsibilities', label: 'Responsibilities' },
  { category: 'qualifications', label: 'Qualifications' },
  { category: 'preferred', label: 'Preferred qualifications' },
  { category: 'benefits', label: 'Benefits' },
]

function excerpt(text: string, limit: number) {
  const value = text.trim()
  if (value.length <= limit) return value
  const end = value.lastIndexOf(' ', limit)
  return value.slice(0, end > 0 ? end : limit) + '…'
}

function PostingSummary({ job }: { job: JobDetail }) {
  const groups = summaryGroups.map(({ category, label }) => ({
    label,
    items: job.description_sections
      .filter((section) => section.category === category)
      .flatMap((section) => section.text.split('\n'))
      .map((line) => line.replace(/^\s*[-•]\s+/, '').trim())
      .filter(Boolean)
      .slice(0, 4),
  })).filter(({ items }) => items.length > 0)

  if (!groups.length) {
    return <p className="leading-relaxed text-slate-700">{excerpt(job.description, 420) || 'No description available.'}</p>
  }

  return groups.map(({ label, items }) => (
    <section key={label} className="space-y-2">
      <h3 className="font-semibold text-slate-900">{label}</h3>
      <ul className="list-disc space-y-2 pl-5 text-sm leading-relaxed text-slate-700">
        {items.map((item, index) => <li key={index}>{excerpt(item, 280)}</li>)}
      </ul>
    </section>
  ))
}

function ResumeSkillOverlap({ jobId, resumeId }: { jobId: string; resumeId?: string }) {
  const load = useCallback(async () => ({
    overlap: await getJobSkillOverlap(jobId, resumeId),
  }), [jobId, resumeId])
  const { data, error, retry } = useApi(load)
  const overlap = data?.overlap
  const matched = overlap?.matching_skills.length ?? 0
  const total = matched + (overlap?.missing_skills.length ?? 0)
  const jobQuery = new URLSearchParams({ job: jobId })

  return (
    <section aria-label="Skills at a glance" className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
        <h2 className="text-lg font-semibold text-slate-950">Skills at a glance</h2>
        {total > 0 && <p className="text-sm text-slate-600"><strong className="font-semibold text-slate-900">{matched} of {total}</strong> tracked skills found</p>}
      </div>
      {error ? <ErrorMessage message={error} onRetry={retry} /> : !data ? (
        <SkillOverlapSkeleton label="Checking skills…" />
      ) : !overlap ? (
        <p className="text-sm text-slate-600">
          <Link to={`/upload?${jobQuery}`} className="font-medium text-indigo-700 underline">Upload a resume</Link> to compare skills and tailor it for this job.
        </p>
      ) : (
        <>
          <p className="text-sm text-slate-600">
            Compared with <span className="font-medium text-slate-900">{overlap.resume_filename || (resumeId ? 'the selected resume' : 'your active resume')}</span>
          </p>
          {total > 0 ? (
            <ul className="flex flex-wrap gap-2 text-sm">
              {overlap.matching_skills.map((skill) => (
                <li key={skill} className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 font-medium text-emerald-800">
                  <CircleCheck size={15} aria-hidden="true" />
                  <span>{skill}<span className="sr-only"> found in resume</span></span>
                </li>
              ))}
              {overlap.missing_skills.map((skill) => (
                <li key={skill} className="rounded-full border border-slate-200 px-3 py-1 text-slate-700">
                  {skill}<span className="sr-only"> not detected in resume</span>
                </li>
              ))}
            </ul>
          ) : <p className="text-sm text-slate-600">No tracked skills found in this posting.</p>}
          <div className="flex flex-wrap gap-2">
            <Link to={`/analyze?${new URLSearchParams({ job: jobId, resume: overlap.resume_id })}`}
              className="inline-flex items-center rounded-lg border border-indigo-200 px-3 py-2 text-sm font-semibold text-indigo-700 hover:bg-indigo-50">
              Compare my resume
            </Link>
            <Link to={`/documents/${overlap.resume_id}/edit?${jobQuery}`}
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-3 py-2 text-sm font-semibold text-white hover:bg-indigo-700">
              <Sparkles size={16} aria-hidden /> Tailor resume with AI
            </Link>
          </div>
        </>
      )}
    </section>
  )
}

export function JobPostingDetail({ id, resumeId }: { id: string; resumeId?: string }) {
  const load = useCallback(() => getJob(id), [id])
  const { data: job, error, retry } = useApi(load)
  const [view, setView] = useState<'summary' | 'full'>('summary')

  if (error) return <ErrorMessage message={error} onRetry={retry} />
  if (!job) return <JobDetailSkeleton label="Loading job…" />

  return (
    <div className="min-w-0 space-y-3 break-words">
      <JobCard job={job} detail />
      <ResumeSkillOverlap key={`${id}:${resumeId ?? ''}`} jobId={id} resumeId={resumeId} />
      <section className="space-y-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-lg font-semibold text-slate-950">About the job</h2>
        <div role="group" aria-label="Posting view" className="inline-flex rounded-lg bg-slate-100 p-1">
          {(['summary', 'full'] as const).map((option) => (
            <button key={option} type="button" aria-pressed={view === option} onClick={() => setView(option)}
              className={`rounded-md px-3 py-1.5 text-sm font-medium ${view === option ? 'bg-white text-indigo-700 shadow-sm' : 'text-slate-600 hover:text-slate-900'}`}>
              {option === 'summary' ? 'Summary' : 'Full posting'}
            </button>
          ))}
        </div>
        {view === 'summary' ? <PostingSummary job={job} /> : (
          <p className="whitespace-pre-line text-sm leading-relaxed text-slate-700">
            {job.description || 'No description available.'}
          </p>
        )}
        {job.posting_url && /^https?:\/\//i.test(job.posting_url) && (
          <a href={job.posting_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-sm font-medium text-indigo-700 hover:underline">
            Original posting <ArrowUpRight size={14} aria-hidden />
          </a>
        )}
      </section>
    </div>
  )
}

export default function JobBrowser({ jobs, resumeId }: { jobs: BrowserJob[]; resumeId?: string }) {
  const [selectedId, setSelectedId] = useState<string>()
  const selected = jobs.find((job) => job.id === selectedId) ?? jobs[0]
  if (!selected) return null

  const resumeQuery = resumeId ? `?${new URLSearchParams({ resume: resumeId })}` : ''

  return (
    <div className="grid gap-4 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
      <ul aria-label="Job listings" className="space-y-2 lg:max-h-[75vh] lg:overflow-y-auto lg:pr-1">
        {jobs.map((job) => {
          const isSelected = job.id === selected.id
          const details = (
            <>
              <span className="block font-semibold text-slate-950">{job.title}</span>
              <span className="mt-0.5 block text-sm text-slate-600">{job.company || 'Company not listed'}</span>
              {job.location && <span className="mt-2 flex items-center gap-1 text-xs text-slate-600"><MapPin size={13} aria-hidden />{job.location}</span>}
              <span className="mt-2 flex items-center gap-1 text-xs text-slate-600">
                <Banknote size={13} className="shrink-0" aria-hidden />
                {job.salary?.trim() || 'Pay not listed'}
              </span>
              {!!job.skills?.length && (
                <span className="mt-2 block text-xs text-indigo-800">Matching skills · {job.skills.slice(0, 4).join(', ')}</span>
              )}
            </>
          )
          const rowClass = 'w-full rounded-xl border px-4 py-3 text-left transition-[background-color,border-color,box-shadow] duration-150 hover:shadow-sm motion-reduce:transition-none focus-visible:outline-2 focus-visible:outline-indigo-600'
          return (
            <li key={job.id}>
              <Link to={`/jobs/${job.id}${resumeQuery}`} className={`block border-slate-200 bg-white hover:border-indigo-200 hover:bg-indigo-50/40 lg:hidden ${rowClass}`}>
                {details}
              </Link>
              <button type="button" aria-pressed={isSelected} onClick={() => setSelectedId(job.id)}
                className={`hidden lg:block ${rowClass} ${isSelected ? 'border-indigo-300 bg-indigo-50 hover:border-indigo-400' : 'border-slate-200 bg-white hover:border-indigo-200 hover:bg-indigo-50/40'}`}>
                {details}
              </button>
            </li>
          )
        })}
      </ul>
      <div aria-label="Selected job" className="hidden min-w-0 lg:block">
        <JobPostingDetail key={selected.id} id={selected.id} resumeId={resumeId} />
      </div>
    </div>
  )
}
