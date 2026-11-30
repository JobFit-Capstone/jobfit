import { Bookmark, Search } from 'lucide-react'
import { Link } from 'react-router-dom'
import JobCard from '../components/JobCard'
import Page from '../components/PageHeader'
import { JobCardListSkeleton } from '../components/Skeleton'
import { ErrorMessage } from '../components/StatusMessage'
import { button } from '../components/ui'
import { useSavedJobs } from '../context/useSavedJobs'
import { useSlowRequest } from '../hooks/useSlowRequest'

export default function SavedPage() {
  const { jobs, loading, error, retry } = useSavedJobs()
  const slow = useSlowRequest(loading)

  return (
    <Page
      eyebrow="Your shortlist"
      title="Saved jobs"
      description={jobs && jobs.length > 0 ? `${jobs.length} ${jobs.length === 1 ? 'job' : 'jobs'} saved` : undefined}
      actions={<Link to="/jobs" className={button.primary}><Search size={18} aria-hidden /> Find more jobs</Link>}
    >
      {loading && <JobCardListSkeleton label="Loading saved jobs…" slow={slow} />}
      {error && <ErrorMessage message={error} onRetry={retry} />}
      {jobs?.length === 0 && (
        <div className="flex flex-col items-center gap-3 rounded-3xl border-2 border-dashed border-line-strong bg-white p-12 text-center">
          <span aria-hidden="true" className="flex size-16 -rotate-8 items-center justify-center rounded-[18px] bg-peach text-peach-ink">
            <Bookmark size={30} />
          </span>
          <h2 className="font-display text-[22px] font-extrabold">Nothing here yet</h2>
          <p className="text-[15px] text-muted">No saved jobs yet. Tap the bookmark on any listing to add it to your shortlist.</p>
          <Link to="/jobs" className={button.primary}>Browse jobs</Link>
        </div>
      )}
      {!!jobs?.length && (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {jobs.map((job) => <JobCard key={job.id} job={job} />)}
        </div>
      )}
    </Page>
  )
}
