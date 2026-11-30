import { useState, type FormEvent } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import Page from '../components/PageHeader'
import { AnalyzeFormSkeleton } from '../components/Skeleton'
import { button, field, fieldLabel, textarea } from '../components/ui'
import { ErrorMessage, SLOW_SERVER_MESSAGE } from '../components/StatusMessage'
import { useApi } from '../hooks/useApi'
import { useSlowRequest } from '../hooks/useSlowRequest'
import { activeResume, analyzeDescription, getResumes, matchJob } from '../services/api'
import { errorMessage } from '../utils/validation'

export default function AnalyzePage() {
  const [params] = useSearchParams()
  const jobId = params.get('job')
  const requestedResume = params.get('resume')
  const navigate = useNavigate()
  const { data, error, retry } = useApi(getResumes)
  const activeId = data ? activeResume(data)?.resume_id : undefined
  const [pending, setPending] = useState(false)
  const [failure, setFailure] = useState<string | null>(null)
  const slow = useSlowRequest(pending)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const fields = new FormData(event.currentTarget)
    const resumeId = String(fields.get('resume'))
    const title = String(fields.get('title') ?? '').trim()
    const description = String(fields.get('description') ?? '').trim()
    if (!jobId && (!title || description.length < 100)) {
      setFailure('Enter a job title and at least 100 characters of description.')
      return
    }
    setPending(true)
    setFailure(null)
    try {
      const id = jobId
        ? (await matchJob(resumeId, jobId)).match_id
        : await analyzeDescription(resumeId, title, description)
      navigate(id ? `/analyses/${id}` : '/history')
    } catch (reason) {
      setFailure(errorMessage(reason, 'Could not analyze this job.'))
    } finally {
      setPending(false)
    }
  }

  return (
    <Page
      eyebrow="Match check"
      title="Analyze a job"
      description="Compare a resume with a saved posting or a pasted job description."
    >
      {error && <ErrorMessage message={error} onRetry={retry} />}
      {!data && !error && <AnalyzeFormSkeleton label="Loading resumes…" />}
      {data?.items.length === 0 && <p className="text-muted"><Link to="/upload" className="font-bold text-navy underline">Upload a resume</Link> to start an analysis.</p>}
      {!!data?.items.length && (
        <form onSubmit={submit} className="max-w-2xl space-y-5 rounded-3xl border border-line bg-white p-6 sm:p-7">
          <fieldset disabled={pending} className="space-y-5">
            <label className="block space-y-1.5">
              <span className={fieldLabel}>Resume</span>
              <select
                key={requestedResume}
                name="resume"
                className={field}
                defaultValue={data.items.find((resume) => resume.resume_id === requestedResume)?.resume_id ?? activeId}
              >
                {data.items.map((resume) => (
                  <option key={resume.resume_id} value={resume.resume_id}>
                    {`${resume.filename || 'Resume'} · ${new Date(resume.created_at).toLocaleDateString()}${
                      resume.resume_id === activeId ? ' (active)' : ''}`}
                  </option>
                ))}
              </select>
            </label>
            {jobId ? (
              <p className="rounded-2xl bg-gray-50 px-4 py-3 text-sm text-ink-2">Compare with the <Link to={`/jobs/${jobId}`} className="font-bold text-navy underline">selected posting</Link>, or <Link to="/analyze" className="font-bold text-navy underline">paste a description</Link>.</p>
            ) : (
              <>
                <label className="block space-y-1.5">
                  <span className={fieldLabel}>Job title</span>
                  <input name="title" required maxLength={120} className={field} />
                </label>
                <label className="block space-y-1.5">
                  <span className={fieldLabel}>Job description (100–20,000 characters)</span>
                  <textarea name="description" required minLength={100} maxLength={20_000} rows={8} className={textarea} />
                </label>
              </>
            )}
            <button className={button.primary}>
              {pending ? 'Analyzing…' : 'Run analysis'}
            </button>
          </fieldset>
          {slow && <p role="status" className="text-sm text-amber-700">{SLOW_SERVER_MESSAGE}</p>}
          {failure && <ErrorMessage message={failure} />}
        </form>
      )}
    </Page>
  )
}
