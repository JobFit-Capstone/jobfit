import ForYouJobs from '../components/ForYouJobs'
import { useState } from 'react'
import JobCard from '../components/JobCard'
import SearchBar from '../components/SearchBar'
import CompareResumeButton from '../components/CompareResumeButton'
import { ErrorMessage, LoadingMessage } from '../components/StatusMessage'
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
    <div className="space-y-6">
      <header className="space-y-2">
        <h1 className="text-2xl font-semibold">Find jobs</h1>
        <p className="text-gray-600">Search job titles, companies, or keywords.</p>
      </header>

      <SearchBar key={searchVersion} onSearch={(value) => void runSearch(value)} disabled={loading} />

      {error && <ErrorMessage message={error} onRetry={() => void runSearch(query, page, page === 1)} />}

      {loading && <LoadingMessage label="Searching jobs…" slow={slow} />}

      {!loading && results && (
        <section aria-live="polite" className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 text-sm text-gray-600">
            <p>{results.total} {results.total === 1 ? 'listing' : 'listings'} available for “{query}”</p>
            <p>
              {results.from_cache ? 'Showing cached and indexed results' : 'Showing indexed results'}
            </p>
          </div>

          {notice && (
            <div role="status" className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
              <p>{notice} {results.results.length > 0 ? 'Showing available listings below.' : 'There are no listings to display right now.'}</p>
              <button
                type="button"
                onClick={() => void runSearch(query)}
                className="mt-2 font-medium underline"
              >
                Try again
              </button>
            </div>
          )}

          {results.results.length > 0 ? (
            <ul className="divide-y divide-gray-200">
              {results.results.map((job) => (
                <li key={job.job_id} className="py-4">
                  <JobCard job={{
                    id: job.job_id,
                    title: job.title,
                    company_name: job.company,
                    location: job.location,
                    is_remote: job.remote,
                    employment_type: job.employment_type,
                    posted_at: job.posted_at,
                    apply_url: job.apply_url,
                    salary_text: null,
                    department: null,
                  }} />
                  <CompareResumeButton jobId={job.job_id} />
                </li>
              ))}
            </ul>
          ) : !notice ? (
            <p className="rounded-lg border border-gray-200 bg-white p-6 text-center text-gray-600">
              No jobs found. Try a broader title or keyword.
            </p>
          ) : null}

          {pageCount > 1 && (
            <div className="flex items-center justify-center gap-4 pt-2">
              <button
                type="button"
                disabled={page <= 1 || loading}
                onClick={() => void runSearch(query, page - 1, false)}
                className="rounded-md border border-gray-300 px-3 py-2 text-sm hover:bg-gray-100 disabled:cursor-not-allowed disabled:opacity-50"
              >
                Previous
              </button>
              <span className="text-sm text-gray-600">Page {page} of {pageCount}</span>
              <button
                type="button"
                disabled={page >= pageCount || loading}
                onClick={() => void runSearch(query, page + 1, false)}
                className="rounded-md border border-gray-300 px-3 py-2 text-sm hover:bg-gray-100 disabled:cursor-not-allowed disabled:opacity-50"
              >
                Next
              </button>
            </div>
          )}
        </section>
      )}

      {!loading && (results || error) && (
        <button type="button" className="text-sm font-medium underline" onClick={() => {
          setResults(null)
          setError(null)
          setQuery('')
          setPage(1)
          setSearchVersion((version) => version + 1)
        }}>
          Back to For You
        </button>
      )}

      {!loading && !results && !error && <ForYouJobs />}
    </div>
  )
}
