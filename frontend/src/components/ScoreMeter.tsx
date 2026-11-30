import { clampScore, scoreBand } from './scoreBand'

interface ScoreMeterProps {
  label: string
  score: number
  description?: string
}

export default function ScoreMeter({ label, score, description }: ScoreMeterProps) {
  const clamped = clampScore(score)
  const band = scoreBand(clamped)

  return (
    <div>
      <div className="flex items-baseline justify-between text-sm font-bold">
        <span>{label}</span>
        <span className={`font-display text-lg font-extrabold tabular-nums ${band.text}`}>{clamped}</span>
      </div>
      <div
        role="meter"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={clamped}
        className="mt-1.5 h-2.5 overflow-hidden rounded-full bg-line"
      >
        <div className={`h-full rounded-full ${band.bar}`} style={{ width: `${clamped}%` }} />
      </div>
      {description && <p className="mt-1.5 text-sm text-muted">{description}</p>}
    </div>
  )
}
