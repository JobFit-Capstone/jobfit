import { Link } from 'react-router-dom'
import { ErrorMessage, LoadingMessage } from '../components/StatusMessage'
import { scoreBand } from '../components/scoreBand'
import { useApi } from '../hooks/useApi'
import { useSlowRequest } from '../hooks/useSlowRequest'
import { getAnalyses } from '../services/api'
import { errorMessage } from '../utils/validation'

export default function HistoryPage() {
  const { data: analyses, loading, error, retry } = useApi(getAnalyses, 'analyses')
  const slow = useSlowRequest(loading)

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">History</h1>

      {loading ? (
        <LoadingMessage label="Loading your analyses…" slow={slow} />
      ) : error || !analyses ? (
        <ErrorMessage message={errorMessage(error, "Couldn't load your analyses.")} onRetry={retry} />
      ) : analyses.length === 0 ? (
        <div className="rounded-xl border border-gray-200 bg-white p-6">
          <p className="text-gray-700">No analyses yet.</p>
          <Link
            to="/analyze"
            className="mt-4 inline-block rounded-md bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-800"
          >
            Analyze a job
          </Link>
        </div>
      ) : (
        <ul className="divide-y divide-gray-100 overflow-hidden rounded-xl border border-gray-200 bg-white">
          {[...analyses]
            .sort((a, b) => b.created_at.localeCompare(a.created_at))
            .map((analysis) => {
              const score = Math.round(analysis.final_score)
              return (
                <li key={analysis.id}>
                  <Link
                    to={`/analyses/${analysis.id}`}
                    className="flex items-center justify-between gap-4 px-5 py-4 hover:bg-gray-50"
                  >
                    <div className="min-w-0">
                      <p className="truncate font-medium">{analysis.job_title}</p>
                      <p className="text-sm text-gray-500">
                        {new Date(analysis.created_at).toLocaleDateString(undefined, { dateStyle: 'medium' })}
                      </p>
                    </div>
                    <span
                      className={`shrink-0 rounded-full px-3 py-1 text-sm font-semibold ${scoreBand(score).badge}`}
                      aria-label={`Score ${score} out of 100`}
                    >
                      {score}
                    </span>
                  </Link>
                </li>
              )
            })}
        </ul>
      )}
    </div>
  )
}
