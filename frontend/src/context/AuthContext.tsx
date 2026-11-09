import type { Session } from '@supabase/supabase-js'
import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { supabase } from '../services/supabase'

interface AuthContextValue {
  session: Session | null
  loading: boolean
  signIn: (email: string, password: string) => Promise<void>
  signUp: (email: string, password: string) => Promise<{ needsConfirmation: boolean }>
  signOut: () => Promise<void>
  changePassword: (currentPassword: string, newPassword: string) => Promise<void>
  updateDisplayName: (fullName: string | null) => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => {
      setSession(data.session)
      setLoading(false)
    })

    const { data } = supabase.auth.onAuthStateChange((_event, newSession) => {
      setSession(newSession)
      setLoading(false)
    })

    return () => data.subscription.unsubscribe()
  }, [])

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
    <AuthContext.Provider value={{ session, loading, signIn, signUp, signOut, changePassword, updateDisplayName }}>
      {children}
    </AuthContext.Provider>
  )
}

// oxlint-disable-next-line react/only-export-components
export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside an AuthProvider')
  return context
}
