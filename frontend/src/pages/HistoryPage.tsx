import { History } from 'lucide-react'
import { Link } from 'react-router-dom'
import { CardListSkeleton } from '../components/Skeleton'
import { ErrorMessage } from '../components/StatusMessage'
import { useApi } from '../hooks/useApi'
import { getAnalysisHistory } from '../services/api'

export default function HistoryPage() {
  const { data, error, retry, loading } = useApi(getAnalysisHistory)

  return (
    <div className="space-y-4">
      <h1 className="flex items-center gap-2 text-2xl font-semibold"><History aria-hidden /> Analysis history</h1>
      {loading && <CardListSkeleton label="Loading analysis history…" />}
      {error && <ErrorMessage message={error} onRetry={retry} />}
      {data?.length === 0 && <p>No analyses yet. <Link to="/analyze" className="underline">Analyze a job</Link></p>}
      {data?.map((analysis) => (
        <Link key={analysis.id} to={`/analyses/${analysis.id}`}
          className="block rounded-xl border border-gray-200 bg-white p-4 hover:border-gray-400">
          <h2 className="font-semibold">{analysis.title}</h2>
          <p className="text-sm text-gray-600">
            {analysis.filename || 'Resume'} · {new Date(analysis.created_at).toLocaleDateString()} · {analysis.overall_score.toFixed(1)} / 100
          </p>
        </Link>
      ))}
    </div>
  )
}
