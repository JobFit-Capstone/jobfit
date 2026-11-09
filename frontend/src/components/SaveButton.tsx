import { Bookmark, LoaderCircle } from 'lucide-react'
import { useState } from 'react'
import { useSavedJobs } from '../context/SavedJobsContext'
import type { JobOut } from '../types/api'

export default function SaveButton({ job }: { job: JobOut }) {
  const { jobs, pending, toggle, error, retry } = useSavedJobs()
  const [failure, setFailure] = useState<string | null>(null)
  const saved = jobs?.some((item) => item.id === job.id) ?? false
  const busy = pending.has(job.id)

  async function handleClick() {
    setFailure(null)
    try {
      await toggle(job)
    } catch {
      setFailure(saved ? 'Could not remove this job. Try again.' : 'Could not save this job. Try again.')
    }
  }

  if (error) return <button type="button" onClick={retry} className="text-sm underline">Retry loading saved jobs</button>

  return (
    <div className="space-y-1">
      <button
        type="button"
        onClick={handleClick}
        disabled={!jobs || busy}
        aria-pressed={saved}
        aria-label={`Save ${job.title}`}
        className="inline-flex items-center gap-2 rounded-md border border-gray-300 px-3 py-1.5 text-sm hover:bg-gray-100 disabled:opacity-60"
      >
        {busy ? <LoaderCircle size={16} className="animate-spin" aria-hidden /> :
          <Bookmark size={16} fill={saved ? 'currentColor' : 'none'} aria-hidden />}
        {saved ? 'Saved' : 'Save'}
      </button>
      {failure && <p role="alert" className="text-xs text-red-700">{failure}</p>}
    </div>
  )
}
