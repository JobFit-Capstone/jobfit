import { createContext, useContext, useRef, useState, type ReactNode } from 'react'
import { useApi } from '../hooks/useApi'
import { getSavedJobs, setJobSaved } from '../services/api'
import type { JobOut } from '../types/api'

interface SavedJobsState {
  jobs: JobOut[] | null
  loading: boolean
  error: string | null
  retry: () => void
  pending: ReadonlySet<string>
  toggle: (job: JobOut) => Promise<void>
}

const SavedJobsContext = createContext<SavedJobsState | null>(null)

export function SavedJobsProvider({ children }: { children: ReactNode }) {
  const { data: jobs, setData, loading, error, retry } = useApi(getSavedJobs)
  const inFlight = useRef(new Set<string>())
  const [pending, setPending] = useState<ReadonlySet<string>>(new Set())

  async function toggle(job: JobOut) {
    if (!jobs || inFlight.current.has(job.id)) return
    const save = !jobs.some((item) => item.id === job.id)
    inFlight.current.add(job.id)
    setPending(new Set(inFlight.current))
    try {
      await setJobSaved(job.id, save)
      setData((current) => save
        ? [job, ...(current ?? [])]
        : (current ?? []).filter((item) => item.id !== job.id))
    } finally {
      inFlight.current.delete(job.id)
      setPending(new Set(inFlight.current))
    }
  }

  return (
    <SavedJobsContext.Provider value={{ jobs, loading, error, retry, pending, toggle }}>
      {children}
    </SavedJobsContext.Provider>
  )
}

// oxlint-disable-next-line react/only-export-components
export function useSavedJobs() {
  const context = useContext(SavedJobsContext)
  if (!context) throw new Error('Missing SavedJobsProvider')
  return context
}
