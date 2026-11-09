import { useState } from 'react'
import { useSavedJobs } from '../context/SavedJobsContext'
import type { JobOut } from '../types/api'

interface SaveButtonProps {
  job: JobOut
}

export default function SaveButton({ job }: SaveButtonProps) {
  const { isSaved, toggleSaved, loading } = useSavedJobs()
  const [pending, setPending] = useState(false)
  const [failed, setFailed] = useState(false)
  const saved = isSaved(job.id)

  async function handleClick() {
    setPending(true)
    setFailed(false)
    try {
      await toggleSaved(job)
    } catch {
      // The context already rolled the button back; just tell the user why it flipped.
      setFailed(true)
    } finally {
      setPending(false)
    }
  }

  return (
    <span className="inline-flex items-center gap-2">
      {failed && (
        <span role="alert" className="text-xs text-red-600">
          Couldn't {saved ? 'unsave' : 'save'}. Try again.
        </span>
      )}
      <button
        type="button"
        onClick={handleClick}
        // Disabled until the saved list loads, otherwise we can't know which state to toggle from.
        disabled={loading || pending}
        aria-pressed={saved}
        aria-label={saved ? `Remove ${job.title} from saved jobs` : `Save ${job.title}`}
        className={`rounded-md border px-3 py-1.5 text-sm font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-60 ${
          saved ? 'border-gray-900 bg-gray-900 text-white hover:bg-gray-800' : 'border-gray-300 bg-white hover:bg-gray-100'
        }`}
      >
        {saved ? '★ Saved' : '☆ Save'}
      </button>
    </span>
  )
}
