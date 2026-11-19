import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import AnalyzePage from '../src/pages/AnalyzePage'
import { analyzeDescription, getResumes, matchJob } from '../src/services/api'

vi.mock('../src/services/api', () => ({
  getResumes: vi.fn(), analyzeDescription: vi.fn(), matchJob: vi.fn(),
}))

const resume = { resume_id: 'resume-1', filename: 'Resume.pdf', created_at: '2026-11-18T12:00:00Z' }
const description = 'Build Python and React applications with PostgreSQL. Own implementation, testing, security, and delivery with the product team.'

function mount(url = '/analyze') {
  render(<MemoryRouter initialEntries={[url]}><Routes>
    <Route path="/analyze" element={<AnalyzePage />} />
    <Route path="/analyses/:id" element={<p>Analysis result</p>} />
  </Routes></MemoryRouter>)
}

beforeEach(() => {
  vi.mocked(getResumes).mockResolvedValue({ items: [resume] })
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
    vi.mocked(getResumes).mockResolvedValue({ items: [] })
    mount()
    await waitFor(() => expect(screen.getByRole('link', { name: 'Upload a resume' })).toHaveAttribute('href', '/upload'))
    expect(screen.queryByRole('button', { name: 'Run analysis' })).not.toBeInTheDocument()
  })
})
