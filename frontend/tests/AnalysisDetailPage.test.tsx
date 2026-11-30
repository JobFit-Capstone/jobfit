import { render, screen, within } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, expect, it, vi } from 'vitest'
import AnalysisDetailPage from '../src/pages/AnalysisDetailPage'
import ResumeEditorPage from '../src/pages/ResumeEditorPage'
import { getAnalysisDetail, openResumeEditor, streamEditorChat } from '../src/services/api'
import { analysisActions, analysisEvidence, editorActionUrl, editorHandoff, mergedFeedback } from '../src/utils/analysisPresentation'
import type { AnalysisDetail } from '../src/types/api'
import userEvent from '@testing-library/user-event'
import { textMatchLabel } from '../src/utils/analysisPresentation'
import { scoreBand } from '../src/components/scoreBand'
import { SCORE_BANDS } from '../src/utils/scoreBands'

vi.mock('../src/services/api', () => ({ getAnalysisDetail: vi.fn(), getJob: vi.fn(),
  openResumeEditor: vi.fn(), renderResumePdf: vi.fn(), uploadResume: vi.fn(), streamEditorChat: vi.fn().mockResolvedValue(undefined) }))
vi.mock('../src/context/AuthContext', () => ({ useAuth: () => ({ session: { user: { id: 'owner-1' } } }) }))
vi.mock('../src/context/useSavedJobs', () => ({ useSavedJobs: () => ({ jobs: [] }) }))
vi.mock('../src/services/resumeStorage', () => ({ loadResumePdf: vi.fn().mockResolvedValue(null), storeResumePdf: vi.fn() }))

function fixture(): AnalysisDetail {
  return {
    id: 'analysis-1', resume_id: 'resume-1', title: 'Full Stack Engineer', filename: 'Resume.pdf',
    created_at: '2026-11-18T12:00:00Z', overall_score: 67.3, keyword_score: 100,
    tfidf_score: 31.85, semantic_score: 59.26, matched_keywords: ['python', 'react'], missing_keywords: [],
    scoring_version: 'keyword40-tfidf30-semantic30-v1',
    keyword_evidence: [
      { keyword: 'python', posting_excerpt: 'Build Python services.', resume_excerpt: 'Built Python services for 30 users.' },
      { keyword: 'react', posting_excerpt: 'Use React interfaces.', resume_excerpt: 'Skills: React' },
    ],
    resume_feedback: { strengths: [], improvements: [{ title: 'Clarify outcomes', message: 'Add a substantiated result.', evidence: null }] },
    requirements: [
      { kind: 'skill', label: 'python', priority: 'required', status: 'supported',
        posting_excerpt: 'Build Python services.', resume_excerpts: ['Built Python services for 30 users.'], guidance: 'Keep this example visible.' },
      { kind: 'skill', label: 'react', priority: 'required', status: 'limited',
        posting_excerpt: 'Use React interfaces.', resume_excerpts: ['Skills: React'], guidance: 'Add a project bullet showing how you used React.' },
      { kind: 'education', label: 'Bachelor’s degree', priority: 'preferred', status: 'unverified',
        posting_excerpt: 'Bachelor’s degree preferred.', resume_excerpts: [], guidance: 'Check the degree or equivalent qualification.' },
    ],
    posting_terms: [{ term: 'ruby', posting_excerpt: 'Build Ruby services.' }],
  }
}

function mount(data = fixture()) {
  vi.mocked(getAnalysisDetail).mockResolvedValue(data)
  render(<MemoryRouter initialEntries={['/analyses/analysis-1']}><Routes>
    <Route path="/analyses/:id" element={<AnalysisDetailPage />} />
    <Route path="/documents/:id/edit" element={<ResumeEditorPage />} />
  </Routes></MemoryRouter>)
}

beforeEach(() => vi.mocked(getAnalysisDetail).mockReset())

it('shows one score and a single short disclaimer with actionable editor links', async () => {
  mount()
  expect(await screen.findByRole('heading', { name: 'Moderate match' })).toBeInTheDocument()
  const summary = screen.getByRole('region', { name: 'Moderate match' })
  expect(summary).toHaveTextContent('67.3 / 100')
  expect(summary).toHaveTextContent('Based on text similarity, not a prediction of hiring outcome.')
  const actions = screen.getByRole('region', { name: 'What to do next' })
  expect(within(actions).getAllByRole('listitem')).toHaveLength(3)
  expect(within(actions).getAllByRole('link', { name: /Fix in editor/ })).toHaveLength(3)
  expect(screen.queryByRole('meter')).not.toBeInTheDocument()
})

it('keeps resume evidence visible and deduplicates posting excerpts behind a collapse', async () => {
  const user = userEvent.setup()
  const data = fixture()
  data.requirements[1].posting_excerpt = data.requirements[0].posting_excerpt
  mount(data)
  expect(await screen.findByText('Built Python services for 30 users.')).toBeVisible()
  expect(screen.getByText(/1 backed by evidence, 1 only listed/)).toBeVisible()
  const excerpt = screen.getByText('Build Python services.')
  expect(excerpt).not.toBeVisible()
  await user.click(screen.getByText('View posting excerpts'))
  expect(excerpt).toBeVisible()
  expect(screen.getAllByText('Build Python services.')).toHaveLength(1)
  expect(screen.queryByText('Suggested fix')).not.toBeInTheDocument()
})

it('groups repeated skill advice into one action and omits noisy posting terms', async () => {
  const data = fixture()
  data.requirements.push(...['typescript', 'c++'].map((label) => ({
    ...data.requirements[1], label, resume_excerpts: [`Skills: ${label}`],
  })))
  mount(data)
  const actions = analysisActions(data)
  expect(actions[0].text).toBe('Show how you used React, TypeScript and C++ in a work or project bullet.')
  expect(await screen.findByText(actions[0].text)).toBeVisible()
  expect(screen.queryByText('Other posting terms to review')).not.toBeInTheDocument()
  expect(screen.queryByText('Build Ruby services.')).not.toBeInTheDocument()
})

it('keeps score calculations and feedback collapsed until requested', async () => {
  const user = userEvent.setup()
  mount()
  await screen.findByRole('heading', { name: 'Moderate match' })
  expect(screen.getByText('2 of 2 recognized skills named')).not.toBeVisible()
  await user.click(screen.getByText('How this score is calculated'))
  expect(screen.getByText('2 of 2 recognized skills named')).toBeVisible()
  expect(screen.queryByText('Named skill coverage: 100 / 100')).not.toBeInTheDocument()
  expect(screen.getByText('Weights: 40% named skill coverage / 30% word and phrase overlap / 30% semantic similarity.')).toBeVisible()
  expect(screen.getByText('How closely the overall meanings align.')).toBeVisible()
  expect(screen.getByText('Add a substantiated result.')).not.toBeVisible()
  await user.click(screen.getByText('Resume feedback'))
  expect(screen.getByText('Add a substantiated result.')).toBeVisible()
})

it('skips empty posting excerpts when expanded', async () => {
  const user = userEvent.setup()
  const data = fixture()
  data.requirements[0].posting_excerpt = ' '
  data.requirements[1].posting_excerpt = ''
  mount(data)
  await user.click(await screen.findByText('View posting excerpts'))
  const details = screen.getByText('View posting excerpts').closest('details')!
  const entries = within(details).getAllByRole('listitem')
  expect(entries).toHaveLength(1)
  expect(entries[0].querySelector('blockquote')?.textContent).toBe('Bachelor’s degree preferred.')
})

it('shows additional Ruby and Go gaps without presenting saved keyword coverage as perfection', async () => {
  const data = fixture()
  data.requirements.push(...['ruby', 'go'].map((label) => ({ kind: 'skill' as const, label,
    priority: 'unspecified' as const, status: 'unverified' as const, posting_excerpt: 'Ruby, Python, Go and C++.',
    resume_excerpts: [], guidance: 'Review this skill.' })))
  mount(data)
  const skills = await screen.findByRole('region', { name: 'Your skills vs. this posting' })
  const missing = within(skills).getAllByRole('listitem').find((item) => item.textContent?.includes('No resume evidence found.'))!
  expect(within(missing).getByText('Ruby · Go')).toBeVisible()
  expect(screen.queryByText('Named skill coverage: 100 / 100')).not.toBeInTheDocument()
  expect(screen.getByText('2 of 2 recognized skills named')).not.toBeVisible()
})

it('gives the outcome action an identifiable source bullet', () => {
  const data = fixture()
  data.resume_feedback.improvements = [{ title: 'Strong start, but add an outcome', message: 'Add a result.', evidence: '- Integrated the TMDB API for movie search.' }]
  const action = analysisActions(data).find((item) => item.id === 'feedback-0')!
  expect(action.text).toBe('Add an outcome to your “TMDB API” bullet.')
  expect(action.prompt).toContain('- Integrated the TMDB API for movie search.')
})

it('uses the shared score bands at the exact boundaries and for badge colors', () => {
  for (const [score, label] of [[0, 'Weak match'], [49.99, 'Weak match'], [50, 'Moderate match'], [74.99, 'Moderate match'], [75, 'Strong match'], [100, 'Strong match']] as const) {
    expect(textMatchLabel(score)).toBe(label)
  }
  expect(SCORE_BANDS.map((item) => item.minimum)).toEqual([75, 50, 0])
  expect(scoreBand(49.99).text).toBe('text-peach-ink')
  expect(scoreBand(50).text).toBe('text-mist-ink')
  expect(scoreBand(75).text).toBe('text-mint-ink')
})

it('handles legacy analyses with missing scores and empty evidence', async () => {
  const data = { ...fixture(), semantic_score: null, tfidf_score: null, keyword_evidence: [], requirements: [], posting_terms: [], resume_feedback: { strengths: [], improvements: [] } }
  mount(data)
  expect(await screen.findByText('No skills were identified for this comparison.')).toBeVisible()
  expect(screen.getByText('Semantic similarity unavailable')).not.toBeVisible()
  expect(screen.queryByRole('meter')).not.toBeInTheDocument()
})

it('preserves keyword-only evidence without claiming it proves experience', () => {
  const data = fixture()
  data.requirements = []
  const rows = analysisEvidence(data)
  expect(rows).toHaveLength(2)
  expect(rows.every((row) => row.status === 'limited')).toBe(true)
  expect(rows[0].resume_excerpts).toEqual(['Built Python services for 30 users.'])
  expect(analysisActions(data, rows)[0].text).toContain('Python and React')
})

it('merges a bullet shown as both strength and improvement without truncating it', () => {
  const evidence = 'Built an API ' + 'with a complete description '.repeat(20) + 'and maintained it.'
  const feedback = mergedFeedback({ strengths: [{ title: 'Specific contribution', message: 'Clear action.', evidence }],
    improvements: [{ title: 'Add context to a contribution', message: 'Add an outcome.', evidence }] })
  expect(feedback.strengths).toHaveLength(0)
  expect(feedback.improvements).toEqual([{ title: 'Strong start, but add an outcome', message: 'Add an outcome.', evidence }])
})

it('hands off the selected suggestion and private job without putting resume text in the URL', () => {
  const data = fixture()
  data.target_job = { id: 'private-job', title: data.title, company_name: null, location: null,
    is_remote: null, department: null, employment_type: null, salary_text: null, apply_url: null, posted_at: null }
  const action = analysisActions(data)[0]
  const url = editorActionUrl(data, action)
  expect(url).toContain('analysis=analysis-1')
  expect(url).not.toContain('Show+how')
  const handoff = editorHandoff(data, data.resume_id, action.id)
  expect(handoff.targetJob?.id).toBe('private-job')
  expect(handoff.initialPrompt).toContain('React')
  expect(() => editorHandoff(data, 'other-resume', action.id)).toThrow('different resume')
  expect(() => editorHandoff(data, data.resume_id, 'removed-action')).toThrow('no longer available')
})

it('opens the real editor with the selected prompt and job, and waits for the user to send', async () => {
  const user = userEvent.setup()
  const data = fixture()
  data.target_job = { id: 'private-job', title: data.title, company_name: null, location: null,
    is_remote: null, department: null, employment_type: null, salary_text: null, apply_url: null, posted_at: null }
  vi.mocked(openResumeEditor).mockResolvedValue({ resume_id: 'resume-1', filename: 'Resume.pdf', source: 'text',
    source_page_count: null, ai_enabled: true, document: { blocks: [{ id: 'bullet-1', kind: 'bullet', text: 'Built Python services.', meta: '' }] } })
  mount(data)
  await user.click(await screen.findByRole('link', { name: /Fix in editor: Show how you used React/ }))
  const input = await screen.findByRole('combobox', { name: 'Message the AI editor' }) as HTMLTextAreaElement
  expect(input.value).toContain('Help me show how I used React')
  expect(input.value).toContain('ask me before editing')
  expect(streamEditorChat).not.toHaveBeenCalled()
  await user.click(screen.getByRole('button', { name: 'Send' }))
  expect(streamEditorChat).toHaveBeenCalledWith('resume-1', expect.objectContaining({
    job_ids: ['private-job'], message: expect.stringContaining('Help me show how I used React'),
  }), expect.any(Function), expect.any(AbortSignal))
})


it.each([
  ['spacy-phrases-v1-keyword40-tfidf30-semantic30-v2', 'Weights: 40% named skill coverage / 30% word and phrase overlap / 30% semantic similarity.'],
  ['spacy-phrases-v1-keyword60-tfidf40-v2', 'Weights: 60% named skill coverage / 40% word and phrase overlap. Semantic similarity was unavailable.'],
])('explains saved spaCy score weights for %s', async (version, explanation) => {
  const data = fixture()
  data.scoring_version = version
  if (version.includes('keyword60')) data.semantic_score = null
  mount(data)
  await screen.findByRole('heading', { name: 'Moderate match' })
  await userEvent.click(screen.getByText('How this score is calculated'))
  expect(screen.getByText(explanation)).toBeVisible()
  expect(screen.getByText(/Skill coverage recognizes known skill names and aliases/)).toBeVisible()
})
