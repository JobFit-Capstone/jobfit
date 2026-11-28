import { ScanText } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { AnalyzeFormSkeleton } from '../components/Skeleton'
import { ErrorMessage, SLOW_SERVER_MESSAGE } from '../components/StatusMessage'
import { useApi } from '../hooks/useApi'
import { useSlowRequest } from '../hooks/useSlowRequest'
import { activeResume, analyzeDescription, getResumes, matchJob } from '../services/api'
import { errorMessage } from '../utils/validation'

const fieldClass = 'block w-full rounded-md border border-gray-300 bg-white px-3 py-2'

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
    <div className="space-y-4">
      <h1 className="flex items-center gap-2 text-2xl font-semibold"><ScanText aria-hidden /> Analyze a job</h1>
      {error && <ErrorMessage message={error} onRetry={retry} />}
      {!data && !error && <AnalyzeFormSkeleton label="Loading resumes…" />}
      {data?.items.length === 0 && <p><Link to="/upload" className="underline">Upload a resume</Link> to start an analysis.</p>}
      {!!data?.items.length && (
        <form onSubmit={submit} className="max-w-2xl space-y-4 rounded-xl border border-gray-200 bg-white p-5">
          <fieldset disabled={pending} className="space-y-4">
            <label className="block space-y-1">
              <span>Resume</span>
              <select
                key={requestedResume}
                name="resume"
                className={fieldClass}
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
              <p>Compare with the <Link to={`/jobs/${jobId}`} className="underline">selected posting</Link>, or <Link to="/analyze" className="underline">paste a description</Link>.</p>
            ) : (
              <>
                <label className="block space-y-1">
                  <span>Job title</span>
                  <input name="title" required maxLength={120} className={fieldClass} />
                </label>
                <label className="block space-y-1">
                  <span>Job description (100–20,000 characters)</span>
                  <textarea name="description" required minLength={100} maxLength={20_000} rows={8} className={fieldClass} />
                </label>
              </>
            )}
            <button className="rounded-md bg-gray-900 px-4 py-2 text-white disabled:opacity-60">
              {pending ? 'Analyzing…' : 'Run analysis'}
            </button>
          </fieldset>
          {slow && <p role="status">{SLOW_SERVER_MESSAGE}</p>}
          {failure && <ErrorMessage message={failure} />}
        </form>
      )}
    </div>
  )
}
