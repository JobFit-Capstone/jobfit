import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useState } from 'react'
import { expect, it } from 'vitest'
import ResumePreview from '../src/components/editor/ResumePreview'
import type { DocumentEdit, ResumeBlock } from '../src/types/editor'
import { emptyTracking, trackEdit, type TrackedDocument } from '../src/utils/resumeDocument'

const entry: ResumeBlock = { id: 'entry', kind: 'entry', text: 'Software Engineer Intern', meta: 'Jun 2025 – Aug 2025' }
const bullet: ResumeBlock = { id: 'bullet', kind: 'bullet', text: 'Built an API.', meta: '' }

function aiUpdate(before: ResumeBlock, after: ResumeBlock): DocumentEdit {
  return { id: `edit-${before.id}`, action: 'update', block_id: before.id, before, block: after,
    after_id: null, moved_ids: [], from_after_id: null, reason: 'Tightened' }
}

// The AI has reworded both lines, so both show as edited revisions.
function revised(): TrackedDocument {
  let state = emptyTracking([entry, bullet])
  state = trackEdit(state, aiUpdate(entry, { ...entry, text: 'Software Engineering Intern' }), 'ai')
  return trackEdit(state, aiUpdate(bullet, { ...bullet, text: 'Built a Python API.' }), 'ai')
}

function Preview({ readOnly = false }: { readOnly?: boolean }) {
  const [tracked, setTracked] = useState(revised)
  return <ResumePreview tracked={tracked} onChange={setTracked} showChanges readOnly={readOnly}
    lastEdit={null} follow={false} focus={null} />
}

it('edits a revised line from its revision box', async () => {
  const user = userEvent.setup()
  render(<Preview />)

  await user.click(screen.getByRole('button', { name: /edited block: Built a Python API\./ }))
  const box = screen.getByRole('textbox', { name: 'Edit this line' })
  expect(box).toHaveValue('Built a Python API.')
  expect(screen.getByRole('button', { name: 'Save edit' })).toBeDisabled()

  await user.clear(box)
  await user.type(box, 'Built a Python API serving 2,000 users.{Enter}')

  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  expect(screen.getByText(/Built a Python API serving 2,000 users\./)).toBeInTheDocument()
  // Your own edit isn't a revision to review, so the line is no longer highlighted.
  expect(screen.queryByRole('button', { name: /Built a Python API serving/ })).not.toBeInTheDocument()
})

it('edits the dates on a role line', async () => {
  const user = userEvent.setup()
  render(<Preview />)

  await user.click(screen.getByRole('button', { name: /edited block: Software Engineering Intern/ }))
  const dates = screen.getByRole('textbox', { name: 'Dates or location' })
  expect(dates).toHaveValue('Jun 2025 – Aug 2025')
  await user.clear(dates)
  await user.type(dates, 'Jun 2025 – Present')
  await user.click(screen.getByRole('button', { name: 'Save edit' }))

  expect(screen.getByText('Jun 2025 – Present')).toBeInTheDocument()
})

it('locks editing while the AI is working', async () => {
  const user = userEvent.setup()
  render(<Preview readOnly />)

  await user.click(screen.getByRole('button', { name: /edited block: Built a Python API\./ }))

  expect(screen.getByRole('textbox', { name: 'Edit this line' })).toBeDisabled()
  expect(screen.getByRole('button', { name: 'Save edit' })).toBeDisabled()
  expect(screen.getByText(/edit or restore versions once the AI finishes/)).toBeInTheDocument()
})
