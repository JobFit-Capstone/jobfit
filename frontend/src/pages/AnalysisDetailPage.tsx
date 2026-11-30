import { ArrowLeft, Sparkles } from 'lucide-react'
import { useCallback } from 'react'
import { Link, useParams } from 'react-router-dom'
import JobRequirements from '../components/JobRequirements'
import { PageBody, PageHeader } from '../components/PageHeader'
import ResumeFeedbackPanel from '../components/ResumeFeedbackPanel'
import ScoreRing from '../components/ScoreRing'
import { AnalysisSkeleton } from '../components/Skeleton'
import { ErrorMessage } from '../components/StatusMessage'
import { button, sectionTitle } from '../components/ui'
import { useApi } from '../hooks/useApi'
import { getAnalysisDetail } from '../services/api'
import { analysisActions, analysisEvidence, editorActionUrl, textMatchLabel } from '../utils/analysisPresentation'
import { SCORE_BAND_EXPLANATION } from '../utils/scoreBands'

export default function AnalysisDetailPage() {
  const { id } = useParams()
  return <AnalysisDetail key={id} id={id ?? ''} />
}

const historyLink = (
  <Link to="/history" className={`${button.link} min-h-0 text-sm`}>
    <ArrowLeft size={16} aria-hidden /> Analysis history
  </Link>
)

function AnalysisDetail({ id }: { id: string }) {
  const load = useCallback(() => getAnalysisDetail(id), [id])
  const { data, error, retry } = useApi(load)
  if (error) return <PageBody><ErrorMessage message={error} onRetry={retry} /></PageBody>
  if (!data) return <PageBody className="mx-auto max-w-4xl"><AnalysisSkeleton label="Loading analysis…" /></PageBody>
  const rows = analysisEvidence(data)
  const actions = analysisActions(data, rows)
  const matched = new Set((data.matched_keywords ?? []).map((word) => word.toLowerCase()))
  const named = data.keyword_evidence.filter((item) => matched.has(item.keyword.toLowerCase())).length
  const recognized = data.keyword_evidence.length
  return (
    <>
      <PageHeader
        back={historyLink}
        eyebrow="Analysis report"
        title={data.title}
        description={`${data.filename || 'Resume'} · ${new Date(data.created_at).toLocaleDateString(undefined, { dateStyle: 'medium' })}`}
        actions={(
          <Link to={`/documents/${data.resume_id}/edit`} className={button.primary}>
            <Sparkles size={18} aria-hidden /> Edit this resume
          </Link>
        )}
      />
      <PageBody className="mx-auto max-w-4xl space-y-5">
        <section aria-labelledby="summary-heading" className="flex flex-wrap items-center gap-5 rounded-[22px] bg-navy p-6 text-white">
          <ScoreRing score={data.overall_score} size={84} dark decorative />
          <div className="min-w-0 flex-1 space-y-1">
            <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1">
              <h2 id="summary-heading" className="font-display text-2xl font-extrabold">{textMatchLabel(data.overall_score)}</h2>
              <p className="font-display text-xl font-extrabold text-orange-light tabular-nums">
                {data.overall_score.toLocaleString(undefined, { maximumFractionDigits: 2 })} / 100
              </p>
            </div>
            <p className="text-sm text-on-navy">Based on text similarity, not a prediction of hiring outcome.</p>
          </div>
        </section>
        <section aria-labelledby="next-steps-heading" className="space-y-4 rounded-[22px] border border-line bg-white p-6">
          <h2 id="next-steps-heading" className={sectionTitle}>What to do next</h2>
          {actions.length ? <ol className="space-y-3">{actions.map((action, index) => (
            <li key={action.id} className="flex flex-wrap items-center gap-3 rounded-2xl border border-line-soft bg-gray-50 p-4">
              <span aria-hidden="true" className="flex size-8 shrink-0 items-center justify-center rounded-full bg-peach font-display text-sm font-extrabold text-peach-ink">{index + 1}</span>
              <p className="min-w-0 flex-1 basis-64 text-[15px] text-ink-2">{action.text}</p>
              <Link to={editorActionUrl(data, action)} aria-label={`Fix in editor: ${action.text}`} className={button.soft}>Fix in editor</Link>
            </li>
          ))}</ol> : <p className="text-sm text-muted">Review the full posting and keep your strongest examples easy to find.</p>}
        </section>
        <JobRequirements items={rows} />
        <details className="group rounded-[22px] border border-line bg-white p-6">
          <summary className="font-bold text-navy">How this score is calculated</summary>
          <div className="mt-4 space-y-3 text-sm leading-relaxed text-ink-2">
            <p>The overall score combines named skill coverage, word/phrase overlap, and semantic similarity when available. Skill coverage checks a limited vocabulary.</p>
            <p>{SCORE_BAND_EXPLANATION}</p>
            {['keyword40-tfidf30-semantic30-v1', 'spacy-phrases-v1-keyword40-tfidf30-semantic30-v2'].includes(data.scoring_version ?? '') && <p>Weights: 40% named skill coverage / 30% word and phrase overlap / 30% semantic similarity.</p>}
            {['keyword60-tfidf40-v1', 'spacy-phrases-v1-keyword60-tfidf40-v2'].includes(data.scoring_version ?? '') && <p>Weights: 60% named skill coverage / 40% word and phrase overlap. Semantic similarity was unavailable.</p>}
            {data.scoring_version?.startsWith('spacy-phrases-v1-') && <p>Skill coverage recognizes known skill names and aliases, such as Postgres and PostgreSQL, as the same skill.</p>}
            {!data.scoring_version && <p>The scoring version was not recorded for this older analysis.</p>}
            <dl className="space-y-3">
              {!!recognized && <div><dt className="font-bold text-navy">{named} of {recognized} recognized skills named</dt><dd>This is the vocabulary used for the saved score. Additional skills checked in the evidence below do not change that score.</dd></div>}
              {data.tfidf_score != null && <div><dt className="font-bold text-navy">Word and phrase overlap: {data.tfidf_score.toFixed(0)} / 100</dt><dd>Overlap in wording, weighted with TF-IDF.</dd></div>}
              {data.semantic_score !== null ? <div><dt className="font-bold text-navy">Semantic similarity: {data.semantic_score.toFixed(0)} / 100</dt><dd>How closely the overall meanings align.</dd></div>
                : <div><dt className="font-bold text-navy">Semantic similarity unavailable</dt><dd>This saved score uses keyword coverage and word/phrase overlap.</dd></div>}
            </dl>
          </div>
        </details>
        <ResumeFeedbackPanel feedback={data.resume_feedback} editorUrl={`/documents/${data.resume_id}/edit`} collapsed />
      </PageBody>
    </>
  )
}
