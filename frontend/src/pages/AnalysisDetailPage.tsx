import { Link, useParams } from 'react-router-dom'
import FeedbackList from '../components/FeedbackList'
import ScoreMeter from '../components/ScoreMeter'
import { ErrorMessage, LoadingMessage } from '../components/StatusMessage'
import { scoreBand } from '../components/scoreBand'
import { useApi } from '../hooks/useApi'
import { useSlowRequest } from '../hooks/useSlowRequest'
import { ApiError, getAnalysis } from '../services/api'
import type { Skill } from '../types/api'
import { errorMessage } from '../utils/validation'

const SUBSCORES = [
  {
    key: 'skill_score',
    label: 'Skill match',
    description: "How many of the job's required skills appear on your resume.",
  },
  {
    key: 'semantic_score',
    label: 'Semantic similarity',
    description: "How closely your experience matches the job's meaning, beyond exact keywords.",
  },
  {
    key: 'structure_score',
    label: 'Structure',
    description: 'How well your resume follows standard formatting and section conventions.',
  },
] as const

function ScoreRing({ score }: { score: number }) {
  const clamped = Math.max(0, Math.min(100, Math.round(score)))
  const band = scoreBand(clamped)
  const radius = 52
  const circumference = 2 * Math.PI * radius

  return (
    <div className="relative h-36 w-36 shrink-0" role="img" aria-label={`Match score ${clamped} out of 100`}>
      <svg viewBox="0 0 120 120" className="h-full w-full -rotate-90">
        <circle cx="60" cy="60" r={radius} fill="none" stroke="#e5e7eb" strokeWidth="10" />
        <circle
          cx="60"
          cy="60"
          r={radius}
          fill="none"
          stroke={band.ring}
          strokeWidth="10"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={circumference * (1 - clamped / 100)}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className={`text-4xl font-bold ${band.text}`}>{clamped}</span>
        <span className="text-xs text-gray-500">out of 100</span>
      </div>
    </div>
  )
}

function SkillList({ skills, variant }: { skills: Skill[]; variant: 'matched' | 'missing' }) {
  const missing = variant === 'missing'

  return (
    <section
      className={`rounded-xl border p-5 ${missing ? 'border-red-300 bg-red-50' : 'border-gray-200 bg-white'}`}
    >
      <h2 className={`mb-3 text-lg font-semibold ${missing ? 'text-red-800' : 'text-gray-900'}`}>
        {missing ? 'Missing skills' : 'Matched skills'} ({skills.length})
      </h2>
      {skills.length === 0 ? (
        <p className="text-sm text-gray-500">{missing ? 'Nothing missing. Great fit.' : 'No matching skills found.'}</p>
      ) : (
        <ul className="flex flex-wrap gap-2">
          {skills.map((skill) => (
            <li
              key={skill.name}
              title={skill.category}
              className={`rounded-md px-2.5 py-1 text-sm ${
                missing
                  ? 'border border-red-300 bg-white font-medium text-red-800'
                  : 'border border-green-200 bg-green-50 text-green-800'
              }`}
            >
              {missing ? '✗ ' : '✓ '}
              {skill.name}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

export default function AnalysisDetailPage() {
  const { id = '' } = useParams()
  const { data: analysis, loading, error, retry } = useApi(() => getAnalysis(id), `analysis:${id}`)
  const slow = useSlowRequest(loading)

  if (loading) return <LoadingMessage label="Loading analysis…" slow={slow} />

  if (error instanceof ApiError && error.status === 404) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold">Analysis not found</h1>
        <p className="text-gray-600">This analysis doesn't exist or you don't have access to it.</p>
        <Link to="/history" className="text-sm underline">
          Back to history
        </Link>
      </div>
    )
  }

  if (error || !analysis) {
    return <ErrorMessage message={errorMessage(error, "Couldn't load this analysis.")} onRetry={retry} />
  }

  const date = new Date(analysis.created_at).toLocaleDateString(undefined, { dateStyle: 'medium' })

  return (
    <div className="space-y-6">
      <section className="flex flex-col items-center gap-6 rounded-xl border border-gray-200 bg-white p-6 sm:flex-row">
        <ScoreRing score={analysis.final_score} />
        <div className="text-center sm:text-left">
          <p className="text-sm font-medium uppercase tracking-wide text-gray-500">Overall match</p>
          <h1 className="mt-1 text-2xl font-semibold">{analysis.job_title}</h1>
          <p className="mt-1 text-sm text-gray-500">Analyzed {date}</p>
        </div>
      </section>

      <section className="grid gap-5 rounded-xl border border-gray-200 bg-white p-6 md:grid-cols-3">
        {SUBSCORES.map((subscore) => (
          <ScoreMeter
            key={subscore.key}
            label={subscore.label}
            score={analysis[subscore.key]}
            description={subscore.description}
          />
        ))}
      </section>

      <div className="grid gap-5 md:grid-cols-2">
        <SkillList skills={analysis.matched_skills} variant="matched" />
        <SkillList skills={analysis.missing_skills} variant="missing" />
      </div>

      <section className="rounded-xl border border-gray-200 bg-white p-6">
        <h2 className="mb-4 text-lg font-semibold">How to improve</h2>
        <FeedbackList items={analysis.feedback_items} groupBySeverity />
      </section>
    </div>
  )
}
