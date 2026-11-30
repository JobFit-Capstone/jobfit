import { clampScore, scoreBand } from './scoreBand'

interface ScoreRingProps {
  score: number
  // Outer diameter in px.
  size?: number
  // For a ring on the navy background.
  dark?: boolean
  label?: string
  // Hide from assistive tech when the score is also written out nearby.
  decorative?: boolean
}

// A donut filled to the score, with the number in the middle.
export default function ScoreRing({ score, size = 60, dark = false, label, decorative = false }: ScoreRingProps) {
  const value = clampScore(score)
  const fill = dark ? '#ff7900' : scoreBand(value).ring
  const track = dark ? 'rgb(255 255 255 / 0.16)' : '#e6ebf2'
  const inner = Math.round(size * 0.77)
  return (
    <span {...(decorative ? { 'aria-hidden': true } : { role: 'img', 'aria-label': label ?? `Match score ${value} out of 100` })}
      className="flex shrink-0 items-center justify-center rounded-full"
      style={{ width: size, height: size, background: `conic-gradient(${fill} ${value * 3.6}deg, ${track} 0)` }}>
      <span aria-hidden="true"
        className={`flex items-center justify-center rounded-full font-display font-extrabold tabular-nums ${dark ? 'bg-navy text-white' : 'bg-white text-navy'}`}
        style={{ width: inner, height: inner, fontSize: Math.round(size * 0.3) }}>
        {value}
      </span>
    </span>
  )
}
