import type { AnalysisDetail, RequirementFinding } from '../types/api'
import { matchScoreBand } from './scoreBands'

export function textMatchLabel(score: number): string {
  return matchScoreBand(score).label
}

// Keep saved keyword evidence that the requirement parser didn't classify, but
// never promote a named skill to supported project/work evidence on that basis.
export function analysisEvidence(data: AnalysisDetail): RequirementFinding[] {
  const rows = [...data.requirements]
  const labels = new Set(rows.filter((row) => row.kind === 'skill').map((row) => row.label.toLowerCase()))
  const matched = new Set((data.matched_keywords ?? []).map((word) => word.toLowerCase()))
  for (const item of data.keyword_evidence) {
    if (labels.has(item.keyword.toLowerCase())) continue
    const named = matched.has(item.keyword.toLowerCase())
    rows.push({
      kind: 'skill', label: item.keyword, priority: 'unspecified',
      status: named ? 'limited' : 'unverified',
      posting_excerpt: item.posting_excerpt ?? 'Posting excerpt unavailable.',
      resume_excerpts: item.resume_excerpt ? [item.resume_excerpt] : [],
      guidance: named
        ? 'If you used this skill, add a work or project bullet explaining what you built and the result.'
        : 'If you have this skill, add a specific example. Otherwise, treat it as a gap to review.',
    })
    labels.add(item.keyword.toLowerCase())
  }
  return rows
}

export interface AnalysisAction {
  id: string
  text: string
  prompt: string
}

export function skillLabel(label: string): string {
  const names: Record<string, string> = { react: 'React', typescript: 'TypeScript', python: 'Python',
    'c++': 'C++', sql: 'SQL', postgresql: 'PostgreSQL', javascript: 'JavaScript', 'node.js': 'Node.js', ruby: 'Ruby', go: 'Go' }
  return names[label.toLowerCase()] ?? label
}

function joinNames(names: string[]): string {
  return names.length < 3 ? names.join(' and ') : `${names.slice(0, -1).join(', ')} and ${names.at(-1)}`
}

export function mergedFeedback(feedback: AnalysisDetail['resume_feedback']): AnalysisDetail['resume_feedback'] {
  const improvements = feedback.improvements.map((item) => ({ ...item }))
  const strengths = feedback.strengths.filter((item) => {
    if (!item.evidence) return true
    const duplicate = improvements.find((other) => other.evidence?.trim() === item.evidence?.trim())
    if (!duplicate) return true
    if (/outcome|context/i.test(duplicate.title)) duplicate.title = 'Strong start, but add an outcome'
    return false
  })
  return { strengths, improvements }
}

function bulletReference(evidence: string): string {
  const text = evidence.replace(/^[\s•·●▪◦–*-]+/, '').trim()
  const api = text.match(/\b[A-Z][A-Z0-9]*(?:[-/.][A-Z0-9]+)*\s+API\b/)
  if (api) return api[0]
  const words = text.replace(/^\w+\s+(?:(?:a|an|the)\s+)?/i, '').split(/\s+/)
  const quote = words.slice(0, 6).join(' ').replace(/[.,;:]$/, '')
  return quote + (words.length > 6 ? '…' : '')
}

export function analysisActions(data: AnalysisDetail, rows = analysisEvidence(data)): AnalysisAction[] {
  const actions: AnalysisAction[] = []
  const skills = rows.filter((item) => item.kind === 'skill' && item.status === 'limited')
  if (skills.length) {
    const names = joinNames([...new Set(skills.map((item) => skillLabel(item.label)))])
    actions.push({ id: 'show-skill-evidence', text: `Show how you used ${names} in a work or project bullet.`,
      prompt: `Help me show how I used ${names} in a work or project bullet for the selected posting. Use only experience already supported by my resume. If no example exists, ask me before editing. Do not invent skills, projects, outcomes, or metrics.` })
  }
  const feedback = mergedFeedback(data.resume_feedback)
  for (const [index, item] of feedback.improvements.entries()) {
    const outcome = /outcome|context/i.test(item.title)
    actions.push({ id: `feedback-${index}`,
      text: outcome ? (item.evidence
        ? `Add an outcome to your “${bulletReference(item.evidence)}” bullet.`
        : 'Add a verifiable outcome to a relevant work or project bullet.') : item.title,
      prompt: `${item.title}. ${item.message}${item.evidence ? `\nExisting bullet:\n${item.evidence}` : ''}\nKeep every fact true. Ask me for missing details before adding an outcome or metric.` })
  }
  const remaining = rows.filter((item) => item.status === 'unverified')
    .sort((a, b) => Number(b.priority === 'required') - Number(a.priority === 'required'))
  for (const [index, item] of remaining.entries()) {
    actions.push({ id: `review-requirement-${index}`, text: `Review ${skillLabel(item.label)}: ${item.guidance}`,
      prompt: `Help me address this posting requirement: ${item.label}. ${item.guidance}\nPosting excerpt: ${item.posting_excerpt}\nUse only supported facts. If I have not demonstrated it, ask me; do not invent qualifications.` })
  }
  return actions.slice(0, 3)
}

export function editorActionUrl(data: AnalysisDetail, action: AnalysisAction): string {
  const params = new URLSearchParams({ analysis: data.id, action: action.id })
  return `/documents/${encodeURIComponent(data.resume_id)}/edit?${params}`
}

export function editorHandoff(data: AnalysisDetail, resumeId: string, actionId: string) {
  if (data.resume_id !== resumeId) throw new Error('This suggestion belongs to a different resume.')
  const action = analysisActions(data).find((item) => item.id === actionId)
  if (!action) throw new Error('This suggestion is no longer available. Open the analysis again.')
  return { targetJob: data.target_job ?? undefined, initialPrompt: action.prompt.slice(0, 4000) }
}
