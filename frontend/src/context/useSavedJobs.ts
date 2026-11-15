import { createContext, useContext } from 'react'
import type { JobOut } from '../types/api'

interface SavedJobsState {
  jobs: JobOut[] | null
  loading: boolean
  error: string | null
  retry: () => void
  pending: ReadonlySet<string>
  toggle: (job: JobOut) => Promise<void>
}

export const SavedJobsContext = createContext<SavedJobsState | null>(null)

export function useSavedJobs() {
  const context = useContext(SavedJobsContext)
  if (!context) throw new Error('Missing SavedJobsProvider')
  return context
}
