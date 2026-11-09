import { useCallback } from 'react'
import { Link, useParams } from 'react-router-dom'
import ScoreMeter from '../components/ScoreMeter'
import { ErrorMessage, LoadingMessage } from '../components/StatusMessage'
import { useApi } from '../hooks/useApi'
import { getAnalysisDetail } from '../services/api'

export default function AnalysisDetailPage() {
  const { id } = useParams()
  return <AnalysisDetail key={id} id={id ?? ''} />
}

function AnalysisDetail({ id }: { id: string }) {
  const load = useCallback(() => getAnalysisDetail(id), [id])
  const { data, error, retry } = useApi(load)

  if (error) return <ErrorMessage message={error} onRetry={retry} />
  if (!data) return <LoadingMessage label="Loading analysis…" />

  return (
    <div className="space-y-4">
      <Link to="/history" className="text-sm underline">Analysis history</Link>
      <h1 className="text-2xl font-semibold">{data.title}</h1>
      <p className="text-gray-600">{data.filename || 'Resume'} · {new Date(data.created_at).toLocaleDateString()}</p>
      <section className="space-y-4 rounded-xl border border-gray-200 bg-white p-5">
        <ScoreMeter label="Overall match" score={data.overall_score} />
        {data.keyword_score !== null && <ScoreMeter label="Keyword match" score={data.keyword_score} />}
        {data.semantic_score !== null && <ScoreMeter label="Semantic match" score={data.semantic_score} />}
        <p>Matching skills: {data.matched_keywords?.join(', ') || 'None detected'}</p>
        <p>Missing skills: {data.missing_keywords?.join(', ') || 'None detected'}</p>
      </section>
    </div>
  )
}
