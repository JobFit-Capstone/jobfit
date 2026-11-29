export const SCORE_BANDS = [
  { minimum: 75, key: 'strong', label: 'Strong match' },
  { minimum: 50, key: 'moderate', label: 'Moderate match' },
  { minimum: 0, key: 'weak', label: 'Weak match' },
] as const

export function matchScoreBand(score: number) {
  return SCORE_BANDS.find((band) => score >= band.minimum) ?? SCORE_BANDS[2]
}

export const SCORE_BAND_EXPLANATION = `Below ${SCORE_BANDS[1].minimum}: weak; ${SCORE_BANDS[1].minimum} to below ${SCORE_BANDS[0].minimum}: moderate; ${SCORE_BANDS[0].minimum} and above: strong.`
