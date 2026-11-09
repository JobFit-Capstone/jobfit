import { createContext, useContext, useState, type ReactNode } from 'react'
import { useApi } from '../hooks/useApi'
import { getSavedJobs, saveJob, unsaveJob } from '../services/api'
import type { JobOut } from '../types/api'

interface SavedJobsContextValue {
  savedJobs: JobOut[] | null
  loading: boolean
  error: unknown
  retry: () => void
  isSaved: (jobId: string) => boolean
  toggleSaved: (job: JobOut) => Promise<void>
}

const SavedJobsContext = createContext<SavedJobsContextValue | null>(null)

// Loads saved jobs once per session and shares them, so the save buttons on
// /jobs, /jobs/:id, and /saved all agree without each page refetching.
export function SavedJobsProvider({ children }: { children: ReactNode }) {
  const { data, loading, error, retry } = useApi(getSavedJobs, 'saved-jobs')
  // Local edits are tagged with the server list they were made on top of, so a
  // fresh fetch (e.g. after retry) replaces them instead of being shadowed by them.
  const [local, setLocal] = useState<{ base: JobOut[] | null; jobs: JobOut[] } | null>(null)
  const savedJobs = local && local.base === data ? local.jobs : data

  function isSaved(jobId: string) {
    return savedJobs?.some((job) => job.id === jobId) ?? false
  }

  // Optimistic: update the UI first, then roll back if the request fails.
  // Without this, every click would wait on a backend that can take a minute to wake up.
  async function toggleSaved(job: JobOut) {
    const previous = savedJobs ?? []
    const wasSaved = previous.some((saved) => saved.id === job.id)
    setLocal({ base: data, jobs: wasSaved ? previous.filter((saved) => saved.id !== job.id) : [job, ...previous] })

    try {
      if (wasSaved) await unsaveJob(job.id)
      else await saveJob(job.id)
    } catch (err) {
      setLocal({ base: data, jobs: previous })
      throw err
    }
  }

  return (
    <SavedJobsContext.Provider value={{ savedJobs, loading, error, retry, isSaved, toggleSaved }}>
      {children}
    </SavedJobsContext.Provider>
  )
}

// oxlint-disable-next-line react/only-export-components
export function useSavedJobs(): SavedJobsContextValue {
  const context = useContext(SavedJobsContext)
  if (!context) throw new Error('useSavedJobs must be used inside a SavedJobsProvider')
  return context
}
