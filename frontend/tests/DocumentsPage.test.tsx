import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, expect, it, vi } from 'vitest'
import DocumentsPage from '../src/pages/DocumentsPage'
import { deleteResume, getResumes } from '../src/services/api'
import { clearLastResume, loadLastResume } from '../src/services/lastResume'

vi.mock('../src/services/api', () => ({ getResumes: vi.fn(), deleteResume: vi.fn() }))
vi.mock('../src/context/AuthContext', () => ({ useAuth: () => ({ session: { user: { id: 'owner' } } }) }))
vi.mock('../src/components/ResumePdfPreview', () => ({ default: () => null }))
vi.mock('../src/services/lastResume', () => ({ clearLastResume: vi.fn(), loadLastResume: vi.fn() }))

beforeEach(() => {
  vi.mocked(getResumes).mockResolvedValue({ items: [
    { resume_id: 'resume-1', filename: 'Resume.pdf', created_at: '2026-11-18T12:00:00Z' },
  ] })
  vi.mocked(deleteResume).mockResolvedValue(undefined)
  vi.spyOn(window, 'confirm').mockReturnValue(true)
  vi.mocked(loadLastResume).mockReturnValue({ id: 'resume-1', filename: 'Resume.pdf' })
})

it('uses the backend deletion API and clears the document after success', async () => {
  render(<MemoryRouter><DocumentsPage /></MemoryRouter>)
  await userEvent.click(await screen.findByRole('button', { name: 'Delete Resume.pdf' }))
  await waitFor(() => expect(deleteResume).toHaveBeenCalledWith('resume-1'))
  expect(await screen.findByText('No resumes uploaded yet.')).toBeInTheDocument()
  expect(clearLastResume).toHaveBeenCalledWith('owner')
})

it('keeps the document available for retry if server-side Storage deletion fails', async () => {
  vi.mocked(deleteResume).mockRejectedValueOnce(new Error('Could not delete the resume PDF. Please retry.'))
  render(<MemoryRouter><DocumentsPage /></MemoryRouter>)
  await userEvent.click(await screen.findByRole('button', { name: 'Delete Resume.pdf' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Could not delete the resume PDF')
  expect(screen.getByRole('button', { name: 'Delete Resume.pdf' })).toBeEnabled()
  expect(clearLastResume).not.toHaveBeenCalled()
})
