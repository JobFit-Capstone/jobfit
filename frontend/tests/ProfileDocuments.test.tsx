import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, expect, it, vi } from 'vitest'
import ProfileDocuments from '../src/components/profile/ProfileDocuments'
import { getResumes, setActiveResume } from '../src/services/api'

vi.mock('../src/services/api', async (importOriginal) => ({
  activeResume: (await importOriginal<typeof import('../src/services/api')>()).activeResume,
  getResumes: vi.fn(), setActiveResume: vi.fn(),
}))

// Newest first, as the API returns them.
const resumes = Array.from({ length: 7 }, (_, index) => ({
  resume_id: `resume-${index}`,
  filename: `Resume ${index}.pdf`,
  created_at: `2026-11-${String(20 - index).padStart(2, '0')}T12:00:00Z`,
}))

function mount() {
  render(<MemoryRouter><ProfileDocuments /></MemoryRouter>)
}

beforeEach(() => {
  vi.mocked(getResumes).mockResolvedValue({ items: resumes.slice(0, 2), active_resume_id: 'resume-0' })
  vi.mocked(setActiveResume).mockResolvedValue(undefined)
})

it('marks the active resume and saves a new choice', async () => {
  const user = userEvent.setup()
  mount()
  const current = await screen.findByRole('radio', { name: /Resume 0\.pdf/ })
  expect(current).toBeChecked()
  expect(within(current.closest('label')!).getByText('Active')).toBeInTheDocument()

  await user.click(screen.getByText('Resume 1.pdf'))

  expect(setActiveResume).toHaveBeenCalledWith('resume-1')
  expect(screen.getByRole('radio', { name: /Resume 1\.pdf/ })).toBeChecked()
  expect(current).not.toBeChecked()
  expect(screen.getAllByText('Active')).toHaveLength(1)
})

it('restores the previous choice when saving fails', async () => {
  const user = userEvent.setup()
  vi.mocked(setActiveResume).mockRejectedValueOnce(new Error('Resume not found.'))
  mount()

  await user.click(await screen.findByRole('radio', { name: /Resume 1\.pdf/ }))

  expect(await screen.findByRole('alert')).toHaveTextContent('Resume not found.')
  expect(screen.getByRole('radio', { name: /Resume 0\.pdf/ })).toBeChecked()
  expect(screen.getByRole('radio', { name: /Resume 1\.pdf/ })).not.toBeChecked()
})

it('keeps an older active resume visible and reveals the rest on request', async () => {
  const user = userEvent.setup()
  vi.mocked(getResumes).mockResolvedValue({ items: resumes, active_resume_id: 'resume-6' })
  mount()

  expect(await screen.findByRole('radio', { name: /Resume 6\.pdf/ })).toBeChecked()
  expect(screen.getAllByRole('radio')).toHaveLength(6)
  expect(screen.queryByRole('radio', { name: /Resume 5\.pdf/ })).not.toBeInTheDocument()

  await user.click(screen.getByRole('button', { name: 'Show 1 more' }))

  expect(screen.getAllByRole('radio')).toHaveLength(7)
})
