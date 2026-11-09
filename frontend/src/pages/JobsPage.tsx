import type { FormEvent } from 'react'
import { useSearchParams } from 'react-router-dom'
import JobCard from '../components/JobCard'
import { ErrorMessage, LoadingMessage } from '../components/StatusMessage'
import { useApi } from '../hooks/useApi'
import { useSlowRequest } from '../hooks/useSlowRequest'
import { getJobs } from '../services/api'
import type { JobListParams } from '../types/api'
import { errorMessage } from '../utils/validation'

// Small so pagination is visible with the 8 mock jobs. Raise to 20 (the backend default) once live.
const PAGE_SIZE = 5

const inputClass =
  'w-full rounded-md border border-gray-300 bg-white px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-gray-200'

// Filters live in the URL (?q=react&remote=true&page=2) so refresh, back/forward,
// and shared links all keep the same results.
function readFilters(params: URLSearchParams) {
  const remote = params.get('remote')
  const page = Math.max(1, Number.parseInt(params.get('page') ?? '1', 10) || 1)
  return {
    q: params.get('q') ?? '',
    company: params.get('company') ?? '',
    remote: remote === 'true' ? true : remote === 'false' ? false : undefined,
    page,
  }
}

export default function JobsPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const filters = readFilters(searchParams)
  const params: JobListParams = {
    q: filters.q,
    company: filters.company,
    remote: filters.remote,
    limit: PAGE_SIZE,
    offset: (filters.page - 1) * PAGE_SIZE,
  }

  // The query string is the cache key, so any filter or page change triggers a refetch.
  const { data, loading, error, retry } = useApi(() => getJobs(params), `jobs:${searchParams.toString()}`)
  const slow = useSlowRequest(loading)
  const hasFilters = Boolean(filters.q || filters.company || filters.remote !== undefined)

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const next = new URLSearchParams()
    for (const key of ['q', 'company', 'remote']) {
      const value = String(form.get(key) ?? '').trim()
      if (value) next.set(key, value)
    }
    // New filters always start from page 1.
    setSearchParams(next)
  }

  function goToPage(page: number) {
    const next = new URLSearchParams(searchParams)
    if (page <= 1) next.delete('page')
    else next.set('page', String(page))
    setSearchParams(next)
    window.scrollTo({ top: 0 })
  }

  const totalPages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1
  const firstShown = data ? data.offset + 1 : 0
  const lastShown = data ? data.offset + data.items.length : 0

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Jobs</h1>
        {/* GET /api/jobs has no match score yet, so this is newest-first rather than ranked by fit. */}
        <p className="mt-1 text-gray-600">Newest postings first. Open one to compare it with your resume.</p>
      </div>

      {/* Keyed on the URL so the inputs reset to match it after back/forward navigation. */}
      <form
        key={searchParams.toString()}
        onSubmit={handleSubmit}
        className="grid gap-3 rounded-xl border border-gray-200 bg-white p-4 sm:grid-cols-[2fr_1.5fr_1fr_auto] sm:items-end"
      >
        <div>
          <label htmlFor="q" className="mb-1 block text-sm font-medium text-gray-700">
            Search
          </label>
          <input id="q" name="q" type="search" defaultValue={filters.q} placeholder="Title or company" className={inputClass} />
        </div>
        <div>
          <label htmlFor="company" className="mb-1 block text-sm font-medium text-gray-700">
            Company
          </label>
          {/* The backend matches the full company name (case-insensitive), not partial text. */}
          <input id="company" name="company" defaultValue={filters.company} placeholder="Exact name" className={inputClass} />
        </div>
        <div>
          <label htmlFor="remote" className="mb-1 block text-sm font-medium text-gray-700">
            Work type
          </label>
          <select
            id="remote"
            name="remote"
            defaultValue={filters.remote === undefined ? '' : String(filters.remote)}
            className={inputClass}
          >
            <option value="">Any</option>
            <option value="true">Remote</option>
            <option value="false">On-site</option>
          </select>
        </div>
        <div className="flex gap-2">
          <button type="submit" className="rounded-md bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-800">
            Search
          </button>
          {hasFilters && (
            <button
              type="button"
              onClick={() => setSearchParams({})}
              className="rounded-md border border-gray-300 bg-white px-3 py-2 text-sm hover:bg-gray-100"
            >
              Clear
            </button>
          )}
        </div>
      </form>

      {loading ? (
        <LoadingMessage label="Loading jobs…" slow={slow} />
      ) : error || !data ? (
        <ErrorMessage message={errorMessage(error, "Couldn't load jobs.")} onRetry={retry} />
      ) : data.items.length === 0 ? (
        <div className="rounded-xl border border-gray-200 bg-white p-6">
          {/* total > 0 here means a stale or hand-edited ?page= past the last page. */}
          <p className="text-gray-700">{data.total > 0 ? 'No jobs on this page.' : 'No jobs match these filters.'}</p>
          <button
            type="button"
            onClick={() => (data.total > 0 ? goToPage(1) : setSearchParams({}))}
            className="mt-4 rounded-md bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-800"
          >
            {data.total > 0 ? 'Back to first page' : 'Clear filters'}
          </button>
        </div>
      ) : (
        <>
          <p className="text-sm text-gray-600" aria-live="polite">
            Showing {firstShown}–{lastShown} of {data.total} jobs
          </p>
          <div className="space-y-3">
            {data.items.map((job) => (
              <JobCard key={job.id} job={job} />
            ))}
          </div>
          {totalPages > 1 && (
            <nav aria-label="Pagination" className="flex items-center justify-between">
              <button
                type="button"
                onClick={() => goToPage(filters.page - 1)}
                disabled={filters.page <= 1}
                className="rounded-md border border-gray-300 bg-white px-3 py-1.5 text-sm hover:bg-gray-100 disabled:cursor-not-allowed disabled:opacity-50"
              >
                ← Previous
              </button>
              <span className="text-sm text-gray-600">
                Page {filters.page} of {totalPages}
              </span>
              <button
                type="button"
                onClick={() => goToPage(filters.page + 1)}
                disabled={filters.page >= totalPages}
                className="rounded-md border border-gray-300 bg-white px-3 py-1.5 text-sm hover:bg-gray-100 disabled:cursor-not-allowed disabled:opacity-50"
              >
                Next →
              </button>
            </nav>
          )}
        </>
      )}
    </div>
  )
}
