import { Link } from 'react-router-dom'
import JobCard from '../components/JobCard'
import { ErrorMessage, LoadingMessage } from '../components/StatusMessage'
import { useSavedJobs } from '../context/SavedJobsContext'
import { useSlowRequest } from '../hooks/useSlowRequest'

export default function SavedPage() {
  const { jobs, loading, error, retry } = useSavedJobs()
  const slow = useSlowRequest(loading)

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Saved jobs</h1>
      {loading && <LoadingMessage label="Loading saved jobs…" slow={slow} />}
      {error && <ErrorMessage message={error} onRetry={retry} />}
      {jobs?.length === 0 && <p>No saved jobs yet. <Link to="/jobs" className="underline">Browse jobs</Link></p>}
      {jobs?.map((job) => <JobCard key={job.id} job={job} />)}
    </div>
  )
}
