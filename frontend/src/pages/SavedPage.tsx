import { Link } from 'react-router-dom'
import JobCard from '../components/JobCard'
import { ErrorMessage, LoadingMessage } from '../components/StatusMessage'
import { useSavedJobs } from '../context/SavedJobsContext'
import { useSlowRequest } from '../hooks/useSlowRequest'
import { errorMessage } from '../utils/validation'

// Reads from SavedJobsContext instead of fetching, so unsaving a card here removes it immediately.
export default function SavedPage() {
  const { savedJobs, loading, error, retry } = useSavedJobs()
  const slow = useSlowRequest(loading)

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Saved jobs</h1>

      {loading ? (
        <LoadingMessage label="Loading saved jobs…" slow={slow} />
      ) : error || !savedJobs ? (
        <ErrorMessage message={errorMessage(error, "Couldn't load your saved jobs.")} onRetry={retry} />
      ) : savedJobs.length === 0 ? (
        <div className="rounded-xl border border-gray-200 bg-white p-6">
          <p className="text-gray-700">No saved jobs yet. Save postings from the job feed to compare them later.</p>
          <Link
            to="/jobs"
            className="mt-4 inline-block rounded-md bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-800"
          >
            Browse jobs
          </Link>
        </div>
      ) : (
        <div className="space-y-3">
          {savedJobs.map((job) => (
            <JobCard key={job.id} job={job} />
          ))}
        </div>
      )}
    </div>
  )
}
