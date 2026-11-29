import { render, screen } from '@testing-library/react'
import { expect, it } from 'vitest'
import { EditorSkeleton, JobBrowserSkeleton, PageSkeleton } from '../src/components/Skeleton'
import { SLOW_SERVER_MESSAGE } from '../src/components/StatusMessage'

it('announces one labelled status and hides the placeholder shapes', () => {
  const { container } = render(<JobBrowserSkeleton label="Finding jobs for you…" />)

  expect(screen.getAllByRole('status')).toHaveLength(1)
  expect(screen.getByRole('status')).toHaveTextContent('Finding jobs for you…')
  const bones = container.querySelectorAll('[aria-hidden="true"]')
  expect(bones.length).toBeGreaterThan(0)
  // Placeholders pulse only when the user allows motion.
  bones.forEach((bone) => expect(bone.className).toContain('motion-safe:animate-pulse'))
  expect(screen.queryByText(SLOW_SERVER_MESSAGE)).not.toBeInTheDocument()
})

it('keeps the slow-server notice', () => {
  const page = render(<PageSkeleton label="Loading page…" slow />)
  expect(screen.getByRole('status')).toHaveTextContent(SLOW_SERVER_MESSAGE)
  page.unmount()

  render(<EditorSkeleton label="Preparing your resume…" slow />)
  expect(screen.getByRole('status')).toHaveTextContent(SLOW_SERVER_MESSAGE)
})
