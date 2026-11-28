import { useCallback } from 'react'
import { Link, useParams } from 'react-router-dom'
import JobRequirements from '../components/JobRequirements'
import ResumeFeedbackPanel from '../components/ResumeFeedbackPanel'
import { AnalysisSkeleton } from '../components/Skeleton'
import { ErrorMessage } from '../components/StatusMessage'
import { useApi } from '../hooks/useApi'
import { getAnalysisDetail } from '../services/api'
import { analysisActions, analysisEvidence, editorActionUrl, textMatchLabel } from '../utils/analysisPresentation'
import { SCORE_BAND_EXPLANATION } from '../utils/scoreBands'

export default function AnalysisDetailPage() {
  const { id } = useParams()
  return <AnalysisDetail key={id} id={id ?? ''} />
}

function AnalysisDetail({ id }: { id: string }) {
  const load = useCallback(() => getAnalysisDetail(id), [id])
  const { data, error, retry } = useApi(load)
  if (error) return <ErrorMessage message={error} onRetry={retry} />
  if (!data) return <AnalysisSkeleton label="Loading analysis…" />
  const rows = analysisEvidence(data)
  const actions = analysisActions(data, rows)
  const matched = new Set((data.matched_keywords ?? []).map((word) => word.toLowerCase()))
  const named = data.keyword_evidence.filter((item) => matched.has(item.keyword.toLowerCase())).length
  const recognized = data.keyword_evidence.length
  return (
    <div className="space-y-5">
      <header className="space-y-2">
        <Link to="/history" className="text-sm font-medium text-indigo-700 hover:underline">Analysis history</Link>
        <h1 className="text-2xl font-semibold">{data.title}</h1>
        <p className="text-gray-600">{data.filename || 'Resume'} · {new Date(data.created_at).toLocaleDateString()}</p>
      </header>
      <section aria-labelledby="summary-heading" className="space-y-2 rounded-xl border border-indigo-200 bg-indigo-50/50 p-5">
        <div className="flex flex-wrap items-baseline gap-x-5 gap-y-2">
          <h2 id="summary-heading" className="text-xl font-semibold text-slate-950">{textMatchLabel(data.overall_score)}</h2>
          <p className="text-2xl font-semibold tabular-nums text-indigo-800">{data.overall_score.toLocaleString(undefined, { maximumFractionDigits: 2 })} / 100</p>
        </div>
        <p className="text-sm text-slate-600">Based on text similarity, not a prediction of hiring outcome.</p>
      </section>
      <section aria-labelledby="next-steps-heading" className="space-y-3 rounded-xl border border-gray-200 bg-white p-5">
        <h2 id="next-steps-heading" className="text-lg font-semibold">What to do next</h2>
        {actions.length ? <ol className="list-decimal space-y-3 pl-5 text-sm text-slate-800">{actions.map((action) => (
          <li key={action.id} className="pl-1"><div className="flex flex-wrap items-baseline justify-between gap-2">
            <p className="min-w-0 flex-1 basis-64">{action.text}</p>
            <Link to={editorActionUrl(data, action)} aria-label={`Fix in editor: ${action.text}`} className="rounded-md border border-indigo-200 px-3 py-1.5 font-medium text-indigo-700 hover:bg-indigo-50">Fix in editor</Link>
          </div></li>
        ))}</ol> : <p className="text-sm text-slate-600">Review the full posting and keep your strongest examples easy to find.</p>}
      </section>
      <JobRequirements items={rows} />
      <details className="rounded-xl border border-gray-200 bg-white p-5">
        <summary className="cursor-pointer font-semibold text-slate-900">How this score is calculated</summary>
        <div className="mt-4 space-y-3 text-sm text-slate-700">
          <p>The overall score combines named skill coverage, word/phrase overlap, and semantic similarity when available. Skill coverage checks a limited vocabulary.</p>
          <p>{SCORE_BAND_EXPLANATION}</p>
          {['keyword40-tfidf30-semantic30-v1', 'spacy-phrases-v1-keyword40-tfidf30-semantic30-v2'].includes(data.scoring_version ?? '') && <p>Weights: 40% named skill coverage / 30% word and phrase overlap / 30% semantic similarity.</p>}
          {['keyword60-tfidf40-v1', 'spacy-phrases-v1-keyword60-tfidf40-v2'].includes(data.scoring_version ?? '') && <p>Weights: 60% named skill coverage / 40% word and phrase overlap. Semantic similarity was unavailable.</p>}
          {data.scoring_version?.startsWith('spacy-phrases-v1-') && <p>Skill coverage recognizes known skill names and aliases, such as Postgres and PostgreSQL, as the same skill.</p>}
          {!data.scoring_version && <p>The scoring version was not recorded for this older analysis.</p>}
          <dl className="space-y-3">
            {!!recognized && <div><dt className="font-medium">{named} of {recognized} recognized skills named</dt><dd>This is the vocabulary used for the saved score. Additional skills checked in the evidence below do not change that score.</dd></div>}
            {data.tfidf_score != null && <div><dt className="font-medium">Word and phrase overlap: {data.tfidf_score.toFixed(0)} / 100</dt><dd>Overlap in wording, weighted with TF-IDF.</dd></div>}
            {data.semantic_score !== null ? <div><dt className="font-medium">Semantic similarity: {data.semantic_score.toFixed(0)} / 100</dt><dd>How closely the overall meanings align.</dd></div>
              : <div><dt className="font-medium">Semantic similarity unavailable</dt><dd>This saved score uses keyword coverage and word/phrase overlap.</dd></div>}
          </dl>
        </div>
      </details>
      <ResumeFeedbackPanel feedback={data.resume_feedback} editorUrl={`/documents/${data.resume_id}/edit`} collapsed />
    </div>
  )
}
