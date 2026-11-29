import { Link } from 'react-router-dom'
import JobCard from '../components/JobCard'
import { JobCardListSkeleton } from '../components/Skeleton'
import { ErrorMessage } from '../components/StatusMessage'
import { useSavedJobs } from '../context/useSavedJobs'
import { useSlowRequest } from '../hooks/useSlowRequest'

export default function SavedPage() {
  const { jobs, loading, error, retry } = useSavedJobs()
  const slow = useSlowRequest(loading)

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Saved jobs</h1>
      {loading && <JobCardListSkeleton label="Loading saved jobs…" slow={slow} />}
      {error && <ErrorMessage message={error} onRetry={retry} />}
      {jobs?.length === 0 && <p>No saved jobs yet. <Link to="/jobs" className="underline">Browse jobs</Link></p>}
      {jobs?.map((job) => <JobCard key={job.id} job={job} />)}
    </div>
  )
}
