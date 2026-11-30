import { ArrowUpRight, Banknote, Check, ExternalLink, MapPin, Plus, Sparkles } from 'lucide-react'
import { useCallback, useState } from 'react'
import { Link } from 'react-router-dom'
import { useApi } from '../hooks/useApi'
import { getJob, getJobSkillOverlap } from '../services/api'
import type { JobDetail } from '../types/api'
import CompanyMark from './CompanyMark'
import JobCard, { JobFacts } from './JobCard'
import { PageBody, PageHeader } from './PageHeader'
import SaveButton from './SaveButton'
import ScoreRing from './ScoreRing'
import { clampScore, scoreBand } from './scoreBand'
import { JobDetailSkeleton, PageHeaderSkeleton, SkillOverlapSkeleton } from './Skeleton'
import { ErrorMessage } from './StatusMessage'
import { button, chip } from './ui'

interface BrowserJob {
  id: string
  title: string
  company: string | null
  location?: string | null
  salary?: string | null
  skills?: string[]
  score?: number
}

const summaryGroups = [
  { category: 'required', label: 'Requirements' },
  { category: 'responsibilities', label: 'Responsibilities' },
  { category: 'qualifications', label: 'Qualifications' },
  { category: 'preferred', label: 'Preferred qualifications' },
  { category: 'benefits', label: 'Benefits' },
]

const panel = 'rounded-3xl border border-line bg-white p-6'
const panelTitle = 'font-display text-xl font-extrabold tracking-[-0.01em]'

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
    return <p className="leading-relaxed text-ink-2">{excerpt(job.description, 420) || 'No description available.'}</p>
  }

  return groups.map(({ label, items }) => (
    <section key={label} className="space-y-2">
      <h3 className="font-bold text-navy">{label}</h3>
      <ul className="list-disc space-y-2 pl-5 text-[15px] leading-relaxed text-ink-2">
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
    <section aria-label="Skills at a glance" className={`${panel} space-y-4`}>
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
        <h2 className={panelTitle}>Skills at a glance</h2>
        {total > 0 && <p className="text-sm text-muted"><strong className="font-bold text-navy">{matched} of {total}</strong> tracked skills found</p>}
      </div>
      {error ? <ErrorMessage message={error} onRetry={retry} /> : !data ? (
        <SkillOverlapSkeleton label="Checking skills…" />
      ) : !overlap ? (
        <div className="flex flex-col items-center gap-3 rounded-[18px] border-2 border-dashed border-line-strong p-6 text-center">
          <p className="font-bold">See how you stack up</p>
          <p className="text-sm text-muted">
            <Link to={`/upload?${jobQuery}`} className="font-bold text-navy underline">Upload a resume</Link> to compare skills and tailor it for this job.
          </p>
        </div>
      ) : (
        <>
          <p className="text-sm text-muted">
            Compared with <span className="font-bold text-navy">{overlap.resume_filename || (resumeId ? 'the selected resume' : 'your active resume')}</span>
          </p>
          {total > 0 ? (
            <div className="space-y-3">
              {overlap.matching_skills.length > 0 && (
                <div className="space-y-2">
                  <p className="text-sm font-bold">Skills you have</p>
                  <ul className="flex flex-wrap gap-2">
                    {overlap.matching_skills.map((skill) => (
                      <li key={skill} className={chip.mint}>
                        <Check size={14} strokeWidth={3} aria-hidden="true" />
                        <span>{skill}<span className="sr-only"> found in resume</span></span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              {overlap.missing_skills.length > 0 && (
                <div className="space-y-2">
                  <p className="text-sm font-bold">Skills to add</p>
                  <ul className="flex flex-wrap gap-2">
                    {overlap.missing_skills.map((skill) => (
                      <li key={skill} className={chip.peach}>
                        <Plus size={14} strokeWidth={3} aria-hidden="true" />
                        <span>{skill}<span className="sr-only"> not detected in resume</span></span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          ) : <p className="text-sm text-muted">No tracked skills found in this posting.</p>}
          <div className="flex flex-wrap gap-2.5 pt-1">
            <Link to={`/documents/${overlap.resume_id}/edit?${jobQuery}`} className={`${button.primary} flex-[1_1_180px]`}>
              <Sparkles size={18} aria-hidden /> Tailor resume with AI
            </Link>
            <Link to={`/analyze?${new URLSearchParams({ job: jobId, resume: overlap.resume_id })}`}
              className={`${button.secondary} flex-[1_1_140px]`}>
              Compare my resume
            </Link>
          </div>
        </>
      )}
    </section>
  )
}

// One posting: beside the job list, or as a whole page with the standard header.
export function JobPostingDetail({ id, resumeId, page = false }: { id: string; resumeId?: string; page?: boolean }) {
  const load = useCallback(() => getJob(id), [id])
  const { data: job, error, retry } = useApi(load)
  const [view, setView] = useState<'summary' | 'full'>('summary')

  if (error) {
    const message = <ErrorMessage message={error} onRetry={retry} />
    return page ? <PageBody>{message}</PageBody> : message
  }
  if (!job) {
    const skeleton = <JobDetailSkeleton label="Loading job…" />
    return page ? <><PageHeaderSkeleton /><PageBody className="mx-auto max-w-4xl">{skeleton}</PageBody></> : skeleton
  }

  const sections = (
    <>
      <ResumeSkillOverlap key={`${id}:${resumeId ?? ''}`} jobId={id} resumeId={resumeId} />
      <section className={`${panel} space-y-5`}>
        <h2 className={panelTitle}>About the job</h2>
        <div role="group" aria-label="Posting view" className="inline-flex rounded-full bg-chip p-1">
          {(['summary', 'full'] as const).map((option) => (
            <button key={option} type="button" aria-pressed={view === option} onClick={() => setView(option)}
              className={`min-h-9 rounded-full px-4 text-sm font-bold ${view === option ? 'bg-white text-navy shadow-sm' : 'text-muted hover:text-navy'}`}>
              {option === 'summary' ? 'Summary' : 'Full posting'}
            </button>
          ))}
        </div>
        {view === 'summary' ? <PostingSummary job={job} /> : (
          <p className="text-[15px] leading-relaxed whitespace-pre-line text-ink-2">
            {job.description || 'No description available.'}
          </p>
        )}
        {job.posting_url && /^https?:\/\//i.test(job.posting_url) && (
          <a href={job.posting_url} target="_blank" rel="noreferrer" className={`${button.link} text-sm`}>
            Original posting <ArrowUpRight size={14} aria-hidden />
          </a>
        )}
      </section>
    </>
  )

  if (!page) {
    return (
      <div className="min-w-0 space-y-4 break-words">
        <JobCard job={job} detail />
        {sections}
      </div>
    )
  }

  const applyUrl = job.apply_url && /^https?:\/\//i.test(job.apply_url) ? job.apply_url : null
  return (
    <>
      <PageHeader
        eyebrow={job.company_name || 'Job posting'}
        title={job.title}
        actions={<>
          {applyUrl && (
            <a href={applyUrl} target="_blank" rel="noreferrer" className={button.primary}>
              Apply <ExternalLink size={16} aria-hidden />
            </a>
          )}
          <SaveButton job={job} />
        </>}
      />
      <PageBody className="mx-auto max-w-4xl space-y-4 break-words">
        <JobFacts job={job} />
        {sections}
      </PageBody>
    </>
  )
}

export default function JobBrowser({ jobs, resumeId }: { jobs: BrowserJob[]; resumeId?: string }) {
  const [selectedId, setSelectedId] = useState<string>()
  const selected = jobs.find((job) => job.id === selectedId) ?? jobs[0]
  if (!selected) return null

  const resumeQuery = resumeId ? `?${new URLSearchParams({ resume: resumeId })}` : ''

  return (
    <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
      <ul aria-label="Job listings" className="space-y-3 lg:max-h-[calc(100dvh-7rem)] lg:overflow-y-auto lg:p-0.5">
        {jobs.map((job) => {
          const isSelected = job.id === selected.id
          const score = job.score === undefined ? null : clampScore(job.score)
          const details = (
            <>
              <CompanyMark name={job.company} />
              <span className="flex min-w-0 flex-1 flex-col gap-1.5">
                <span className="text-[17px] font-bold text-navy">{job.title}</span>
                <span className="text-sm text-muted">{job.company || 'Company not listed'}</span>
                <span className="flex flex-wrap gap-1.5">
                  {job.location && <span className={chip.neutral}><MapPin size={12} aria-hidden />{job.location}</span>}
                  <span className={chip.neutral}><Banknote size={12} className="shrink-0" aria-hidden />{job.salary?.trim() || 'Pay not listed'}</span>
                </span>
                {!!job.skills?.length && (
                  <span className="text-xs font-bold text-mint-ink">Matching skills · {job.skills.slice(0, 4).join(', ')}</span>
                )}
              </span>
              {score !== null && (
                <span className="flex shrink-0 flex-col items-center gap-1.5">
                  <ScoreRing score={score} />
                  <span className={`rounded-full px-2 py-0.5 text-xs font-bold ${scoreBand(score).badge}`}>{scoreBand(score).label.replace(' match', '')}</span>
                </span>
              )}
            </>
          )
          const rowClass = 'flex w-full items-center gap-4 rounded-[20px] border-2 bg-white px-5 py-4.5 text-left motion-safe:transition-[border-color,box-shadow] motion-safe:duration-150 hover:shadow-[0_8px_24px_rgba(0,36,78,0.06)]'
          return (
            <li key={job.id}>
              <Link to={`/jobs/${job.id}${resumeQuery}`} className={`border-white lg:hidden ${rowClass}`}>
                {details}
              </Link>
              <button type="button" aria-pressed={isSelected} onClick={() => setSelectedId(job.id)}
                className={`hidden lg:flex ${rowClass} ${isSelected ? 'border-navy' : 'border-white hover:border-line'}`}>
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
