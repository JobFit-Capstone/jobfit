// Supabase reports a failed or cancelled OAuth sign-in by redirecting back with
// error params in the query string (PKCE) or the hash (implicit flow).
export function readOAuthError(): string | null {
  const query = new URLSearchParams(window.location.search)
  const hash = new URLSearchParams(window.location.hash.replace(/^#/, ''))
  const description = query.get('error_description') ?? hash.get('error_description')
  const code = query.get('error') ?? hash.get('error')
  if (!description && !code) return null
  if (code === 'access_denied') return 'Google sign-in was cancelled.'
  return description ? description.replace(/\+/g, ' ') : 'Google sign-in failed. Please try again.'
}

// Drop the error params so a refresh doesn't show the message again.
export function clearOAuthError(): void {
  const { pathname } = window.location
  window.history.replaceState(window.history.state, '', pathname)
}
