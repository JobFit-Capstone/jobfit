import { Bookmark, LoaderCircle } from 'lucide-react'
import { useState } from 'react'
import { useSavedJobs } from '../context/useSavedJobs'
import type { JobOut } from '../types/api'

// `compact` shows only the bookmark, for tight card footers.
export default function SaveButton({ job, compact = false }: { job: JobOut; compact?: boolean }) {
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

  if (error) return <button type="button" onClick={retry} className="min-h-11 text-sm font-bold underline">Retry loading saved jobs</button>

  const tone = saved ? 'border-orange-soft bg-peach text-peach-ink hover:bg-orange-soft' : 'border-line-strong bg-white text-navy hover:bg-gray-50'
  return (
    <div className="space-y-1">
      <button
        type="button"
        onClick={handleClick}
        disabled={!jobs || busy}
        aria-pressed={saved}
        aria-label={`Save ${job.title}`}
        title={compact ? (saved ? 'Saved' : 'Save') : undefined}
        className={`inline-flex min-h-11 items-center justify-center gap-2 rounded-full border-[1.5px] text-sm font-bold motion-safe:transition-colors disabled:opacity-60 ${compact ? 'size-11' : 'px-5'} ${tone}`}
      >
        {busy ? <LoaderCircle size={18} className="animate-spin" aria-hidden /> :
          <Bookmark size={18} fill={saved ? '#ff7900' : 'none'} aria-hidden />}
        {!compact && (saved ? 'Saved' : 'Save')}
      </button>
      {failure && <p role="alert" className="max-w-48 text-xs text-red-700">{failure}</p>}
    </div>
  )
}
