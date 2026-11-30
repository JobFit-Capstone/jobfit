// Color band for a 0–100 score, shared by meters, rings, and badges:
// mint for strong, navy-blue for moderate, orange for weak.
import { matchScoreBand } from '../utils/scoreBands'

export function scoreBand(score: number) {
  const band = matchScoreBand(score)
  if (band.key === 'strong') return { label: band.label, text: 'text-mint-ink', bar: 'bg-mint-ring', badge: 'bg-mint text-mint-ink', ring: '#12a26e' }
  if (band.key === 'moderate') return { label: band.label, text: 'text-mist-ink', bar: 'bg-navy', badge: 'bg-mist text-mist-ink', ring: '#00244e' }
  return { label: band.label, text: 'text-peach-ink', bar: 'bg-orange', badge: 'bg-peach text-peach-ink', ring: '#ff7900' }
}

export const clampScore = (score: number) => Math.max(0, Math.min(100, Math.round(score)))
