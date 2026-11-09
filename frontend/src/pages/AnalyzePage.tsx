import { useState, type FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import FormField from '../components/FormField'
import { ErrorMessage, SLOW_SERVER_MESSAGE } from '../components/StatusMessage'
import { useSlowRequest } from '../hooks/useSlowRequest'
import { createAnalysis } from '../services/api'
import { loadLastResume } from '../services/lastResume'
import { errorMessage } from '../utils/validation'

const MIN_CHARS = 100
const MAX_CHARS = 20_000
const MAX_TITLE_CHARS = 120

// Router state sent by "Analyze my resume for this job" on /jobs/:id.
export interface AnalyzePrefill {
  jobTitle: string
  jobDescription: string
}

// Router state is untyped (and survives refresh via history), so check its shape before trusting it.
function readPrefill(state: unknown): AnalyzePrefill | null {
  if (
    state &&
    typeof state === 'object' &&
    'jobTitle' in state &&
    'jobDescription' in state &&
    typeof state.jobTitle === 'string' &&
    typeof state.jobDescription === 'string'
  ) {
    return { jobTitle: state.jobTitle, jobDescription: state.jobDescription }
  }
  return null
}

export default function AnalyzePage() {
  const navigate = useNavigate()
  const location = useLocation()
  const [prefill] = useState(() => readPrefill(location.state))
  const [resume] = useState(loadLastResume)
  const [jobTitle, setJobTitle] = useState(() => prefill?.jobTitle.slice(0, MAX_TITLE_CHARS) ?? '')
  const [titleTouched, setTitleTouched] = useState(false)
  const [description, setDescription] = useState(prefill?.jobDescription ?? '')
  const [pending, setPending] = useState(false)
  const [submitError, setSubmitError] = useState<string | null>(null)
  const slow = useSlowRequest(pending)

  if (!resume) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold">Analyze a job</h1>
        <div className="rounded-xl border border-gray-200 bg-white p-6">
          <p className="text-gray-700">Upload your resume first, then paste a job description to compare it against.</p>
          <Link
            to="/upload"
            className="mt-4 inline-block rounded-md bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-800"
          >
            Upload resume
          </Link>
        </div>
      </div>
    )
  }

  const length = description.trim().length
  const tooShort = length < MIN_CHARS
  const tooLong = length > MAX_CHARS
  const title = jobTitle.trim()
  const titleError = title ? undefined : 'Job title is required.'
  const canSubmit = !titleError && !tooShort && !tooLong && !pending

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setTitleTouched(true)
    if (!resume || !canSubmit) return
    setPending(true)
    setSubmitError(null)
    try {
      const analysis = await createAnalysis(resume.id, title, description.trim())
      navigate(`/analyses/${analysis.id}`)
    } catch (error) {
      setSubmitError(errorMessage(error, 'Analysis failed. Please try again.'))
      setPending(false)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Analyze a job</h1>
        <p className="mt-1 text-gray-600">
          Enter the job title and paste its description to see how well <span className="font-medium">{resume.filename}</span> matches it.{' '}
          <Link to="/upload" className="text-sm underline">
            Use a different resume
          </Link>
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-3">
        <FormField
          id="job-title"
          label="Job title"
          placeholder="e.g. Frontend Engineer at Stripe"
          maxLength={MAX_TITLE_CHARS}
          value={jobTitle}
          onChange={(e) => setJobTitle(e.target.value)}
          onBlur={() => setTitleTouched(true)}
          disabled={pending}
          required
          error={titleTouched ? titleError : undefined}
        />
        <label htmlFor="job-description" className="block pt-2 text-sm font-medium text-gray-700">
          Job description
        </label>
        <textarea
          id="job-description"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          disabled={pending}
          rows={14}
          placeholder="Paste the full posting: responsibilities, requirements, and qualifications."
          aria-describedby="description-hint"
          aria-invalid={tooLong ? true : undefined}
          className={`w-full rounded-lg border bg-white p-3 text-sm outline-none focus:ring-2 disabled:bg-gray-50 ${
            tooLong ? 'border-red-400 focus:ring-red-200' : 'border-gray-300 focus:ring-gray-200'
          }`}
        />
        <div id="description-hint" className="flex justify-between text-sm" aria-live="polite">
          <span className={tooLong ? 'text-red-600' : 'text-gray-500'}>
            {tooLong
              ? `Too long by ${(length - MAX_CHARS).toLocaleString()} characters.`
              : tooShort
                ? `At least ${MIN_CHARS} characters (${MIN_CHARS - length} more).`
                : 'Ready to analyze.'}
          </span>
          <span className={tooLong ? 'font-medium text-red-600' : 'text-gray-500'}>
            {length.toLocaleString()} / {MAX_CHARS.toLocaleString()}
          </span>
        </div>

        {submitError && <ErrorMessage message={submitError} />}

        <div className="flex items-center gap-4">
          <button
            type="submit"
            disabled={!canSubmit}
            className="rounded-md bg-gray-900 px-5 py-2 text-sm font-medium text-white hover:bg-gray-800 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {pending ? 'Analyzing…' : 'Analyze'}
          </button>
          {slow && <p className="text-sm text-amber-700">{SLOW_SERVER_MESSAGE}</p>}
        </div>
      </form>
    </div>
  )
}
