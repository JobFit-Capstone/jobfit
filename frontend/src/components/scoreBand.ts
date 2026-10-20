// Color band for a 0–100 score, shared by meters, rings, and badges.
export function scoreBand(score: number) {
  if (score >= 75) return { text: 'text-green-700', bar: 'bg-green-600', badge: 'bg-green-100 text-green-800', ring: '#16a34a' }
  if (score >= 50) return { text: 'text-amber-700', bar: 'bg-amber-500', badge: 'bg-amber-100 text-amber-800', ring: '#f59e0b' }
  return { text: 'text-red-700', bar: 'bg-red-600', badge: 'bg-red-100 text-red-800', ring: '#dc2626' }
}
