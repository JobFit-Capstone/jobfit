import type { Session } from '@supabase/supabase-js'
import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { isGoogleSignInEnabled, supabase } from '../services/supabase'
import { AppSkeleton } from '../components/Skeleton'
import { ErrorMessage } from '../components/StatusMessage'

interface AuthContextValue {
  session: Session | null
  loading: boolean
  signIn: (email: string, password: string) => Promise<void>
  signUp: (email: string, password: string) => Promise<{ needsConfirmation: boolean }>
  signInWithGoogle: () => Promise<void>
  signOut: () => Promise<void>
  changePassword: (currentPassword: string, newPassword: string) => Promise<void>
  updateDisplayName: (fullName: string | null) => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null)
  const [loading, setLoading] = useState(true)
  const [sessionError, setSessionError] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let active = true
    let authChanged = false
    supabase.auth.getSession().then(
      ({ data, error }) => {
        if (!active || authChanged) return
        if (error) throw error
        setSession(data.session)
        setSessionError(null)
        setLoading(false)
      },
    ).catch(() => {
      if (!active || authChanged) return
      setSessionError("Couldn't check your sign-in session. Check your connection and try again.")
      setLoading(false)
    })

    const { data } = supabase.auth.onAuthStateChange((event, newSession) => {
      if (!active) return
      // A sign-in/sign-out/refresh event supersedes an older bootstrap request.
      if (event !== 'INITIAL_SESSION') authChanged = true
      setSession(newSession)
      setSessionError(null)
      setLoading(false)
    })

    return () => {
      active = false
      data.subscription.unsubscribe()
    }
  }, [attempt])

  function retrySession() {
    setSessionError(null)
    setLoading(true)
    setAttempt((value) => value + 1)
  }

  async function signIn(email: string, password: string) {
    const { error } = await supabase.auth.signInWithPassword({ email, password })
    if (error) throw error
  }

  // Supabase returns no session when the project requires email confirmation.
  async function signUp(email: string, password: string) {
    const { data, error } = await supabase.auth.signUp({ email, password })
    if (error) throw error
    return { needsConfirmation: !data.session }
  }

  // Leaves the page for Google's consent screen. Supabase sends the user back to
  // /login, where PublicOnlyRoute forwards them into the app (or the page shows the error).
  async function signInWithGoogle() {
    if (!(await isGoogleSignInEnabled())) {
      throw new Error("Google sign-in isn't set up yet. Use email and password for now.")
    }
    const { error } = await supabase.auth.signInWithOAuth({
      provider: 'google',
      options: { redirectTo: `${window.location.origin}/login` },
    })
    if (error) throw error
  }

  async function signOut() {
    const { error } = await supabase.auth.signOut()
    if (error) throw error
  }

  // Supabase does not check the current password when updating it, so confirm it
  // by signing in again first. That also satisfies "secure password change".
  async function changePassword(currentPassword: string, newPassword: string) {
    const email = session?.user.email
    if (!email) throw new Error('You need to be signed in to change your password.')

    const { error: verifyError } = await supabase.auth.signInWithPassword({ email, password: currentPassword })
    if (verifyError) {
      throw verifyError.code === 'invalid_credentials' ? new Error('Current password is incorrect.') : verifyError
    }

    const { error } = await supabase.auth.updateUser({ password: newPassword })
    if (error) throw error
  }

  // The header reads the name from auth metadata, so keep it in step with the profile.
  async function updateDisplayName(fullName: string | null) {
    const { error } = await supabase.auth.updateUser({ data: { full_name: fullName } })
    if (error) throw error
  }

  return (
    <AuthContext.Provider value={{ session, loading, signIn, signUp, signInWithGoogle, signOut, changePassword, updateDisplayName }}>
      {loading ? (
        <AppSkeleton label="Checking your sign-in session…" />
      ) : sessionError && !session ? (
        <div className="mx-auto max-w-lg p-6">
          <ErrorMessage message={sessionError} onRetry={retrySession} />
        </div>
      ) : children}
    </AuthContext.Provider>
  )
}

// oxlint-disable-next-line react/only-export-components
export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside an AuthProvider')
  return context
}
