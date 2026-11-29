import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import AnalyzePage from '../src/pages/AnalyzePage'
import { analyzeDescription, getResumes, matchJob } from '../src/services/api'

vi.mock('../src/services/api', async (importOriginal) => ({
  activeResume: (await importOriginal<typeof import('../src/services/api')>()).activeResume,
  getResumes: vi.fn(), analyzeDescription: vi.fn(), matchJob: vi.fn(),
}))

const resume = { resume_id: 'resume-1', filename: 'Resume.pdf', created_at: '2026-11-18T12:00:00Z' }
const older = { resume_id: 'resume-0', filename: 'Older.pdf', created_at: '2026-11-01T12:00:00Z' }
const description = 'Build Python and React applications with PostgreSQL. Own implementation, testing, security, and delivery with the product team.'

function mount(url = '/analyze') {
  render(<MemoryRouter initialEntries={[url]}><Routes>
    <Route path="/analyze" element={<AnalyzePage />} />
    <Route path="/analyses/:id" element={<p>Analysis result</p>} />
  </Routes></MemoryRouter>)
}

beforeEach(() => {
  vi.mocked(getResumes).mockResolvedValue({ items: [resume], active_resume_id: 'resume-1' })
  vi.mocked(analyzeDescription).mockResolvedValue('analysis-1')
  vi.mocked(matchJob).mockResolvedValue({ match_id: 'analysis-1' } as Awaited<ReturnType<typeof matchJob>>)
})

describe('analysis form integration', () => {
  it('submits pasted text and opens the returned analysis', async () => {
    const user = userEvent.setup()
    mount()
    await user.type(await screen.findByLabelText('Job title'), 'Full Stack Engineer')
    await user.type(screen.getByLabelText('Job description (100–20,000 characters)'), description)
    await user.click(screen.getByRole('button', { name: 'Run analysis' }))
    expect(await screen.findByText('Analysis result')).toBeInTheDocument()
    expect(analyzeDescription).toHaveBeenCalledWith('resume-1', 'Full Stack Engineer', description)
    expect(matchJob).not.toHaveBeenCalled()
  })

  it('compares the selected posting without submitting a pasted description', async () => {
    const user = userEvent.setup()
    mount('/analyze?job=job-1&resume=resume-1')
    await user.click(await screen.findByRole('button', { name: 'Run analysis' }))
    expect(await screen.findByText('Analysis result')).toBeInTheDocument()
    expect(matchJob).toHaveBeenCalledWith('resume-1', 'job-1')
    expect(analyzeDescription).not.toHaveBeenCalled()
  })

  it('preselects the active resume even when a newer one exists', async () => {
    const user = userEvent.setup()
    vi.mocked(getResumes).mockResolvedValue({ items: [resume, older], active_resume_id: 'resume-0' })
    mount('/analyze?job=job-1')
    const select = await screen.findByLabelText('Resume')
    expect(select).toHaveValue('resume-0')
    expect(screen.getByRole('option', { name: /Older\.pdf .* \(active\)$/ })).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Run analysis' }))
    await waitFor(() => expect(matchJob).toHaveBeenCalledWith('resume-0', 'job-1'))
  })

  it('lets a resume in the link override the active resume', async () => {
    vi.mocked(getResumes).mockResolvedValue({ items: [resume, older], active_resume_id: 'resume-0' })
    mount('/analyze?job=job-1&resume=resume-1')
    expect(await screen.findByLabelText('Resume')).toHaveValue('resume-1')
  })

  it('shows provider failure and allows a successful retry', async () => {
    const user = userEvent.setup()
    vi.mocked(analyzeDescription).mockRejectedValueOnce(new Error('Job embedding is unavailable. Please try again later.'))
    mount()
    await user.type(await screen.findByLabelText('Job title'), 'Engineer')
    await user.type(screen.getByLabelText('Job description (100–20,000 characters)'), description)
    await user.click(screen.getByRole('button', { name: 'Run analysis' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Job embedding is unavailable')
    await user.click(screen.getByRole('button', { name: 'Run analysis' }))
    expect(await screen.findByText('Analysis result')).toBeInTheDocument()
  })

  it('does not submit when the required description is empty', async () => {
    const user = userEvent.setup()
    mount()
    await user.type(await screen.findByLabelText('Job title'), 'Engineer')
    await user.click(screen.getByRole('button', { name: 'Run analysis' }))
    expect(analyzeDescription).not.toHaveBeenCalled()
    expect(screen.queryByText('Analysis result')).not.toBeInTheDocument()
  })

  it('directs users without resumes to upload', async () => {
    vi.mocked(getResumes).mockResolvedValue({ items: [], active_resume_id: null })
    mount()
    await waitFor(() => expect(screen.getByRole('link', { name: 'Upload a resume' })).toHaveAttribute('href', '/upload'))
    expect(screen.queryByRole('button', { name: 'Run analysis' })).not.toBeInTheDocument()
  })
})
