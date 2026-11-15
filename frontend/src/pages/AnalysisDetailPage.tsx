import { useCallback } from 'react'
import { Link, useParams } from 'react-router-dom'
import ScoreMeter from '../components/ScoreMeter'
import { ErrorMessage, LoadingMessage } from '../components/StatusMessage'
import { useApi } from '../hooks/useApi'
import { getAnalysisDetail } from '../services/api'
import type { KeywordEvidence } from '../types/api'

export default function AnalysisDetailPage() {
  const { id } = useParams()
  return <AnalysisDetail key={id} id={id ?? ''} />
}

function AnalysisDetail({ id }: { id: string }) {
  const load = useCallback(() => getAnalysisDetail(id), [id])
  const { data, error, retry } = useApi(load)

  if (error) return <ErrorMessage message={error} onRetry={retry} />
  if (!data) return <LoadingMessage label="Loading analysis…" />

  const matched = new Set(data.matched_keywords ?? [])
  const evidence = data.keyword_evidence
  const total = evidence.length

  return (
    <div className="space-y-5">
      <header className="space-y-2">
        <Link to="/history" className="text-sm font-medium text-indigo-700 hover:underline">Analysis history</Link>
        <h1 className="text-2xl font-semibold">{data.title}</h1>
        <p className="text-gray-600">{data.filename || 'Resume'} · {new Date(data.created_at).toLocaleDateString()}</p>
      </header>

      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <section aria-labelledby="coverage-heading" className="space-y-5 rounded-xl border border-gray-200 bg-white p-5">
          <div className="space-y-1">
            <h2 id="coverage-heading" className="text-lg font-semibold">
              {total ? `${matched.size} of ${total} tracked keywords found` : 'Keyword coverage'}
            </h2>
            <p className="text-sm text-gray-600">
              {total
                ? 'Coverage measures terms from the posting that appear in your resume. Check the full posting for required and preferred qualifications.'
                : 'JobFit found no tracked keywords to compare for this posting.'}
            </p>
          </div>
          {total > 0 && (
            <>
              <KeywordGroup title="Found in your resume" items={evidence.filter((item) => matched.has(item.keyword))}
                matched empty="No tracked keywords appeared in your resume." />
              <KeywordGroup title="Not detected in your resume" items={evidence.filter((item) => !matched.has(item.keyword))}
                empty="All tracked keywords appeared in your resume." />
            </>
          )}
        </section>

        <section aria-labelledby="scores-heading" className="space-y-4 rounded-xl border border-gray-200 bg-white p-5">
          <h2 id="scores-heading" className="text-lg font-semibold">Match scores</h2>
          <ScoreMeter label="Overall match" score={data.overall_score} />
          {total > 0 && data.keyword_score !== null && <ScoreMeter label="Tracked keyword coverage" score={data.keyword_score} />}
          {data.semantic_score !== null && <ScoreMeter label="Semantic match" score={data.semantic_score} />}
        </section>
      </div>
    </div>
  )
}

function KeywordGroup({ title, items, matched = false, empty }: {
  title: string
  items: KeywordEvidence[]
  matched?: boolean
  empty: string
}) {
  return (
    <section className="space-y-2">
      <h3 className="text-sm font-semibold text-slate-900">{title}</h3>
      {items.length ? (
        <ul className="divide-y divide-slate-200 rounded-lg border border-slate-200">
          {items.map((item) => (
            <li key={item.keyword} className="px-3 py-2">
              <details>
                <summary className="cursor-pointer rounded text-sm font-medium focus-visible:outline-2 focus-visible:outline-indigo-600">
                  <span className={matched ? 'text-emerald-800' : 'text-slate-800'}>{item.keyword}</span>
                </summary>
                <dl className="mt-2 space-y-2 break-words text-sm text-slate-700">
                  <div>
                    <dt className="font-medium">Job posting</dt>
                    <dd>{item.posting_excerpt ?? 'Excerpt unavailable.'}</dd>
                  </div>
                  {matched && (
                    <div>
                      <dt className="font-medium">Your resume</dt>
                      <dd>{item.resume_excerpt ?? 'Excerpt unavailable.'}</dd>
                    </div>
                  )}
                </dl>
              </details>
            </li>
          ))}
        </ul>
      ) : <p className="text-sm text-slate-600">{empty}</p>}
    </section>
  )
}
