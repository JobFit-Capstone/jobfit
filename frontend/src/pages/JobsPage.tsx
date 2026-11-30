import { ArrowLeft } from 'lucide-react'
import ForYouJobs from '../components/ForYouJobs'
import { useState } from 'react'
import JobBrowser from '../components/JobBrowser'
import Page from '../components/PageHeader'
import SearchBar from '../components/SearchBar'
import { JobBrowserSkeleton } from '../components/Skeleton'
import { ErrorMessage } from '../components/StatusMessage'
import { button } from '../components/ui'
import { useSlowRequest } from '../hooks/useSlowRequest'
import { searchJobs } from '../services/api'
import type { JobSearchResponse } from '../types/api'
import { errorMessage } from '../utils/validation'

const searchNotices: Record<string, string> = {
  error: 'We couldn’t refresh job listings. Please try again shortly.',
  provider_rate_limited: 'Live search is temporarily limited. Please try again later.',
  busy: 'This search is already being refreshed. Please try again shortly.',
  quota_exhausted: 'Live search is unavailable right now. Please try again later.',
  provider_unconfigured: 'Live search is not available yet.',
}

export default function JobsPage() {
  const [results, setResults] = useState<JobSearchResponse | null>(null)
  const [query, setQuery] = useState('')
  const [searchVersion, setSearchVersion] = useState(0)
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const slow = useSlowRequest(loading)

  async function runSearch(searchQuery: string, requestedPage = 1, live = true) {
    if (searchQuery.trim().length < 2) {
      setError('Enter at least 2 characters to search for jobs.')
      return
    }

    setQuery(searchQuery)
    setPage(requestedPage)
    setLoading(true)
    setError(null)
    try {
      const response = await searchJobs({ query: searchQuery, page: requestedPage, live })
      setResults(response)
    } catch (requestError) {
      setError(errorMessage(requestError, 'Job search failed. Please try again.'))
      setResults(null)
    } finally {
      setLoading(false)
    }
  }

  const pageCount = results ? Math.min(5, Math.max(1, Math.ceil(results.total / results.page_size))) : 1
  const notice = results
    ? searchNotices[results.live_status] ?? (results.quota_exhausted ? searchNotices.quota_exhausted : null)
    : null

  return (
    <Page
      eyebrow="Explore"
      title="Job listings"
      description="Search job titles, companies, or keywords."
      actions={<SearchBar key={searchVersion} onSearch={(value) => void runSearch(value)} disabled={loading} />}
    >
      {!loading && (results || error) && (
        <button type="button" className={`${button.link} text-sm`} onClick={() => {
          setResults(null)
          setError(null)
          setQuery('')
          setPage(1)
          setSearchVersion((version) => version + 1)
        }}>
          <ArrowLeft size={16} aria-hidden /> Back to For You
        </button>
      )}

      {error && <ErrorMessage message={error} onRetry={() => void runSearch(query, page, page === 1)} />}

      {loading && <JobBrowserSkeleton label="Searching jobs…" slow={slow} />}

      {!loading && results && (
        <section aria-live="polite" className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 text-sm text-muted">
            <p>{results.total} {results.total === 1 ? 'listing' : 'listings'} available for “{query}”</p>
            <p>
              {results.from_cache ? 'Showing cached and indexed results' : 'Showing indexed results'}
            </p>
          </div>

          {notice && (
            <div role="status" className="rounded-[20px] bg-peach px-5 py-4 text-sm text-peach-deep">
              <p>{notice} {results.results.length > 0 ? 'Showing available listings below.' : 'There are no listings to display right now.'}</p>
              <button
                type="button"
                onClick={() => void runSearch(query)}
                className="mt-2 font-bold underline"
              >
                Try again
              </button>
            </div>
          )}

          {results.results.length > 0 ? (
            <JobBrowser jobs={results.results.map((job) => ({
              id: job.job_id,
              title: job.title,
              company: job.company,
              location: job.location,
              salary: job.salary_text,
            }))} />
          ) : !notice ? (
            <p className="rounded-3xl border-2 border-dashed border-line-strong bg-white p-10 text-center text-muted">
              No jobs found. Try a broader title or keyword.
            </p>
          ) : null}

          {pageCount > 1 && (
            <div className="flex items-center justify-center gap-4 pt-2">
              <button
                type="button"
                disabled={page <= 1 || loading}
                onClick={() => void runSearch(query, page - 1, false)}
                className={button.secondary}
              >
                Previous
              </button>
              <span className="text-sm font-bold text-ink-2">Page {page} of {pageCount}</span>
              <button
                type="button"
                disabled={page >= pageCount || loading}
                onClick={() => void runSearch(query, page + 1, false)}
                className={button.secondary}
              >
                Next
              </button>
            </div>
          )}
        </section>
      )}

      {!loading && !results && !error && <ForYouJobs />}
    </Page>
  )
}
