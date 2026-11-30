import { ArrowRight, ChevronDown, Clock, ScanText, TrendingDown, TrendingUp, Trophy } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import Page from '../components/PageHeader'
import ScoreRing from '../components/ScoreRing'
import { clampScore, scoreBand } from '../components/scoreBand'
import { CardListSkeleton } from '../components/Skeleton'
import { ErrorMessage } from '../components/StatusMessage'
import { button, sectionTitle } from '../components/ui'
import { useApi } from '../hooks/useApi'
import { getAnalysisHistory } from '../services/api'
import type { AnalysisHistoryItem } from '../types/api'

const CHART_RUNS = 8
const CHART_HEIGHT = 180

const shortDate = (value: string) => new Date(value).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
const longDate = (value: string) => new Date(value).toLocaleDateString(undefined, { dateStyle: 'medium' })

// Scores of the most recent runs, oldest on the left; the latest bar is navy.
function ScoreChart({ runs }: { runs: AnalysisHistoryItem[] }) {
  const first = clampScore(runs[0].overall_score)
  const last = clampScore(runs[runs.length - 1].overall_score)
  return (
    <figure aria-label={`Match score by analysis, from ${first} on ${shortDate(runs[0].created_at)} to ${last} on ${shortDate(runs[runs.length - 1].created_at)}`}
      className="m-0 flex min-w-0 flex-[3_1_440px] flex-col gap-4.5 rounded-3xl border border-line bg-white p-6">
      <figcaption className="flex items-center justify-between gap-3">
        <span className="font-display text-xl font-extrabold">Your score over time</span>
        <span className="text-[13px] font-bold text-muted">Last {runs.length} {runs.length === 1 ? 'analysis' : 'analyses'}</span>
      </figcaption>
      <div aria-hidden="true" className="grid items-end gap-0.5 border-b-2 border-line sm:gap-3.5"
        style={{ gridTemplateColumns: `repeat(${runs.length}, minmax(0, 1fr))`, height: CHART_HEIGHT + 40 }}>
        {runs.map((run, index) => {
          const score = clampScore(run.overall_score)
          const latest = index === runs.length - 1
          return (
            <div key={run.id} className="group relative flex h-full flex-col items-center justify-end gap-1.5">
              <span className="text-[13px] font-extrabold tabular-nums">{score}</span>
              <div className={`w-full max-w-14 rounded-t-xl motion-safe:transition-opacity group-hover:opacity-80 ${latest ? 'bg-navy' : 'bg-bar'}`}
                style={{ height: Math.max(4, Math.round((score / 100) * CHART_HEIGHT)) }} />
              <div className="pointer-events-none absolute bottom-full left-1/2 z-10 mb-1 hidden w-max max-w-56 -translate-x-1/2 rounded-xl bg-navy px-3 py-2 text-xs text-white shadow-lg group-hover:block">
                <p className="font-bold">{run.title}</p>
                <p className="text-on-navy">{longDate(run.created_at)} · {score} / 100</p>
              </div>
            </div>
          )
        })}
      </div>
      <div aria-hidden="true" className="-mt-2 grid gap-0.5 sm:gap-3.5" style={{ gridTemplateColumns: `repeat(${runs.length}, minmax(0, 1fr))` }}>
        {runs.map((run) => (
          <span key={run.id} className="truncate text-center text-xs font-bold text-muted">{shortDate(run.created_at)}</span>
        ))}
      </div>
    </figure>
  )
}

function StatTile({ icon: Icon, value, label, tone }: {
  icon: typeof Trophy; value: string; label: string; tone: 'orange' | 'mint' | 'peach' | 'butter'
}) {
  const highlight = tone === 'orange'
  const tile = { orange: 'bg-white text-navy -rotate-8', mint: 'bg-mint text-mint-ink rotate-6', peach: 'bg-peach text-peach-ink rotate-6', butter: 'bg-butter text-butter-ink -rotate-3' }[tone]
  return (
    <div className={`flex items-center gap-3.5 rounded-[22px] p-5 ${highlight ? 'bg-orange' : 'border border-line bg-white'}`}>
      <span aria-hidden="true" className={`flex size-12 shrink-0 items-center justify-center rounded-[14px] ${tile}`}><Icon size={24} /></span>
      <span className="flex flex-col">
        <span className="font-display text-3xl leading-none font-extrabold tabular-nums">{value}</span>
        <span className={`text-sm font-bold ${highlight ? 'text-navy' : 'text-muted'}`}>{label}</span>
      </span>
    </div>
  )
}

function RunRow({ run, open, onToggle }: { run: AnalysisHistoryItem; open: boolean; onToggle: () => void }) {
  const score = clampScore(run.overall_score)
  const band = scoreBand(score)
  const matched = run.matched_keywords ?? []
  const missing = run.missing_keywords ?? []
  const hasKeywords = matched.length > 0 || missing.length > 0
  const panelId = `run-${run.id}-skills`
  return (
    <li className="overflow-hidden rounded-[20px] border border-line bg-white">
      <div className="flex flex-wrap items-center gap-4.5 px-5 py-4">
        <ScoreRing score={score} size={56} />
        <div className="flex min-w-0 flex-[1_1_260px] flex-col gap-1">
          <h3 className="text-base font-bold">
            <Link to={`/analyses/${run.id}`} className="hover:underline">{run.title}</Link>
          </h3>
          <p className="text-sm text-muted">{longDate(run.created_at)} · {run.filename || 'Resume'}</p>
        </div>
        <span className={`rounded-full px-3 py-1.5 text-[13px] font-extrabold ${band.badge}`}>{band.label}</span>
        <div className="flex flex-wrap gap-2">
          {hasKeywords && (
            <button type="button" onClick={onToggle} aria-expanded={open} aria-controls={panelId} className={button.secondary}>
              {open ? 'Hide skills' : 'Skills'}
              <ChevronDown size={16} strokeWidth={2.5} aria-hidden className={`motion-safe:transition-transform ${open ? 'rotate-180' : ''}`} />
            </button>
          )}
          <Link to={`/analyses/${run.id}`} aria-label={`View report for ${run.title}`} className={button.primary}>
            View report <ArrowRight size={16} aria-hidden />
          </Link>
        </div>
      </div>
      {hasKeywords && open && (
        <div id={panelId} className="flex flex-wrap gap-4 px-5 pt-1 pb-5">
          <div className="flex flex-[1_1_260px] flex-col gap-2 rounded-2xl bg-mint p-4">
            <p className="text-[13px] font-extrabold tracking-[0.06em] text-mint-ink uppercase">Matched</p>
            <p className="text-sm leading-relaxed text-mint-deep">{matched.join(', ') || 'No named skills matched.'}</p>
          </div>
          <div className="flex flex-[1_1_260px] flex-col gap-2 rounded-2xl bg-peach p-4">
            <p className="text-[13px] font-extrabold tracking-[0.06em] text-peach-ink uppercase">Still to work on</p>
            <p className="text-sm leading-relaxed text-peach-deep">{missing.join(', ') || 'Nothing missing from the named skills.'}</p>
          </div>
        </div>
      )}
    </li>
  )
}

export default function HistoryPage() {
  const { data, error, retry, loading } = useApi(getAnalysisHistory)
  const [openId, setOpenId] = useState<string | null>(null)
  const runs = data ?? []
  // Oldest first, for the chart and the "since first" figure.
  const chronological = [...runs].sort((a, b) => a.created_at.localeCompare(b.created_at))
  const newestFirst = [...chronological].reverse()
  const best = runs.length ? Math.max(...runs.map((run) => clampScore(run.overall_score))) : 0
  const change = chronological.length > 1
    ? clampScore(chronological[chronological.length - 1].overall_score) - clampScore(chronological[0].overall_score)
    : null

  return (
    <Page
      eyebrow="Progress report"
      title="Analysis history"
      actions={<Link to="/analyze" className={button.primary}><ScanText size={18} aria-hidden /> New analysis</Link>}
    >
      {loading && <CardListSkeleton label="Loading analysis history…" />}
      {error && <ErrorMessage message={error} onRetry={retry} />}
      {data?.length === 0 && (
        <div className="flex flex-col items-center gap-3 rounded-3xl border-2 border-dashed border-line-strong bg-white p-12 text-center">
          <span aria-hidden="true" className="flex size-16 -rotate-8 items-center justify-center rounded-[18px] bg-butter text-butter-ink">
            <Clock size={30} />
          </span>
          <p className="font-display text-[22px] font-extrabold">No analyses yet.</p>
          <p className="text-[15px] text-muted">Compare your resume with a job to start tracking your scores.</p>
          <Link to="/analyze" className={button.primary}>Analyze a job</Link>
        </div>
      )}
      {runs.length > 0 && (
        <>
          <div className="flex flex-wrap gap-5">
            <ScoreChart runs={chronological.slice(-CHART_RUNS)} />
            <div className="flex min-w-0 flex-[1_1_220px] flex-col gap-3.5">
              <StatTile icon={Trophy} tone="orange" value={String(best)} label="Best score" />
              {change !== null && (
                <StatTile icon={change >= 0 ? TrendingUp : TrendingDown} tone={change >= 0 ? 'mint' : 'peach'}
                  value={`${change > 0 ? '+' : ''}${change}`} label="Since first analysis" />
              )}
              <StatTile icon={Clock} tone="butter" value={String(runs.length)} label={runs.length === 1 ? 'Analysis' : 'Analyses'} />
            </div>
          </div>

          <section aria-labelledby="runs-title" className="space-y-3">
            <h2 id="runs-title" className={sectionTitle}>All analyses</h2>
            <ul className="space-y-3">
              {newestFirst.map((run) => (
                <RunRow key={run.id} run={run} open={openId === run.id}
                  onToggle={() => setOpenId((current) => current === run.id ? null : run.id)} />
              ))}
            </ul>
          </section>
        </>
      )}
    </Page>
  )
}
