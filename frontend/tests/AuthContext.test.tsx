import { act, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { StrictMode } from 'react'
import { beforeEach, expect, it, vi } from 'vitest'
import { AuthProvider, useAuth } from '../src/context/AuthContext'
import type { Session } from '@supabase/supabase-js'

const auth = vi.hoisted(() => ({
  getSession: vi.fn(), onAuthStateChange: vi.fn(), unsubscribe: vi.fn(),
}))
vi.mock('../src/services/supabase', () => ({
  supabase: { auth }, isGoogleSignInEnabled: vi.fn(),
}))

function SessionView() {
  const { session } = useAuth()
  return <p>{session ? 'Signed in' : 'Sign-in page'}</p>
}

beforeEach(() => {
  auth.onAuthStateChange.mockReturnValue({ data: { subscription: { unsubscribe: auth.unsubscribe } } })
})

it('shows loading then a retryable error when token refresh rejects', async () => {
  const user = userEvent.setup()
  auth.getSession.mockRejectedValueOnce(new TypeError('Failed to fetch'))
  auth.getSession.mockResolvedValueOnce({ data: { session: null }, error: null })
  render(<AuthProvider><SessionView /></AuthProvider>)
  expect(screen.getByRole('status')).toHaveTextContent('Checking your sign-in session')
  expect(await screen.findByRole('alert')).toHaveTextContent("Couldn't check your sign-in session")
  await user.click(screen.getByRole('button', { name: 'Try again' }))
  expect(await screen.findByText('Sign-in page')).toBeInTheDocument()
})

it('handles resolved SDK errors instead of silently opening a blank page', async () => {
  auth.getSession.mockResolvedValueOnce({ data: { session: null }, error: new Error('refresh failed') })
  render(<AuthProvider><SessionView /></AuthProvider>)
  expect(await screen.findByRole('alert')).toHaveTextContent('Check your connection')
})

it('ignores a rejected bootstrap after a newer sign-in event', async () => {
  let rejectBootstrap!: (reason: Error) => void
  auth.getSession.mockImplementationOnce(() => new Promise((_resolve, reject) => { rejectBootstrap = reject }))
  render(<AuthProvider><SessionView /></AuthProvider>)
  const callback = auth.onAuthStateChange.mock.calls[0][0]
  await act(async () => {
    callback('SIGNED_IN', { user: { id: 'user-1' } } as Session)
    rejectBootstrap(new TypeError('Failed to fetch'))
  })
  expect(screen.getByText('Signed in')).toBeInTheDocument()
  expect(screen.queryByRole('alert')).not.toBeInTheDocument()
})

it('ignores stale results after Strict Mode cleanup and unsubscribes on unmount', async () => {
  let rejectOld!: (reason: Error) => void
  auth.getSession.mockImplementationOnce(() => new Promise((_resolve, reject) => { rejectOld = reject }))
  auth.getSession.mockResolvedValueOnce({ data: { session: null }, error: null })
  const view = render(<StrictMode><AuthProvider><SessionView /></AuthProvider></StrictMode>)
  expect(await screen.findByText('Sign-in page')).toBeInTheDocument()
  await act(async () => { rejectOld(new TypeError('Failed to fetch')) })
  expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  view.unmount()
  expect(auth.unsubscribe).toHaveBeenCalledTimes(2)
})
