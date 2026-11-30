import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, expect, it, vi } from 'vitest'
import DocumentsPage from '../src/pages/DocumentsPage'
import { deleteResume, getResumes } from '../src/services/api'

vi.mock('../src/services/api', async (importOriginal) => ({
  activeResume: (await importOriginal<typeof import('../src/services/api')>()).activeResume,
  getResumes: vi.fn(), deleteResume: vi.fn(),
}))
vi.mock('../src/context/AuthContext', () => ({ useAuth: () => ({ session: { user: { id: 'owner' } } }) }))
vi.mock('../src/components/ResumePdfPreview', () => ({ default: () => null }))

beforeEach(() => {
  vi.mocked(getResumes).mockResolvedValue({ items: [
    { resume_id: 'resume-1', filename: 'Resume.pdf', created_at: '2026-11-18T12:00:00Z' },
  ], active_resume_id: 'resume-1' })
  vi.mocked(deleteResume).mockResolvedValue(undefined)
  vi.spyOn(window, 'confirm').mockReturnValue(true)
})

it('uses the backend deletion API and clears the document after success', async () => {
  render(<MemoryRouter><DocumentsPage /></MemoryRouter>)
  await userEvent.click(await screen.findByRole('button', { name: 'Delete Resume.pdf' }))
  await waitFor(() => expect(deleteResume).toHaveBeenCalledWith('resume-1'))
  expect(await screen.findByText('No resumes uploaded yet.')).toBeInTheDocument()
})

it('keeps the document available for retry if server-side Storage deletion fails', async () => {
  vi.mocked(deleteResume).mockRejectedValueOnce(new Error('Could not delete the resume PDF. Please retry.'))
  render(<MemoryRouter><DocumentsPage /></MemoryRouter>)
  await userEvent.click(await screen.findByRole('button', { name: 'Delete Resume.pdf' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Could not delete the resume PDF')
  expect(screen.getByRole('button', { name: 'Delete Resume.pdf' })).toBeEnabled()
})
