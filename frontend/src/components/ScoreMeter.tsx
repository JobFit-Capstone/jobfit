import { scoreBand } from './scoreBand'

interface ScoreMeterProps {
  label: string
  score: number
  description?: string
}

export default function ScoreMeter({ label, score, description }: ScoreMeterProps) {
  const clamped = Math.max(0, Math.min(100, Math.round(score)))
  const band = scoreBand(clamped)

  return (
    <div>
      <div className="flex items-baseline justify-between">
        <span className="font-medium">{label}</span>
        <span className={`text-lg font-semibold ${band.text}`}>{clamped}</span>
      </div>
      <div
        role="meter"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={clamped}
        className="mt-1.5 h-2.5 overflow-hidden rounded-full bg-gray-200"
      >
        <div className={`h-full rounded-full ${band.bar}`} style={{ width: `${clamped}%` }} />
      </div>
      {description && <p className="mt-1.5 text-sm text-gray-500">{description}</p>}
    </div>
  )
}
