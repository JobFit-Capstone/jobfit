// Color band for a 0–100 score, shared by meters, rings, and badges.
import { matchScoreBand } from '../utils/scoreBands'

export function scoreBand(score: number) {
  const band = matchScoreBand(score)
  if (band.key === 'strong') return { text: 'text-green-700', bar: 'bg-green-600', badge: 'bg-green-100 text-green-800', ring: '#16a34a' }
  if (band.key === 'moderate') return { text: 'text-amber-700', bar: 'bg-amber-500', badge: 'bg-amber-100 text-amber-800', ring: '#f59e0b' }
  return { text: 'text-red-700', bar: 'bg-red-600', badge: 'bg-red-100 text-red-800', ring: '#dc2626' }
}
