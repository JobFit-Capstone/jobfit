import { createClient } from '@supabase/supabase-js'

const SUPABASE_URL = import.meta.env.VITE_SUPABASE_URL
const SUPABASE_ANON_KEY = import.meta.env.VITE_SUPABASE_ANON_KEY

// Auth and private PDF storage. Structured app data goes through FastAPI.
export const supabase = createClient(SUPABASE_URL, SUPABASE_ANON_KEY)

// Reads the project's public auth settings so we can tell the user Google isn't
// configured instead of redirecting them to a raw Supabase error page. If the
// check itself fails, assume it's enabled and let the redirect report any error.
export async function isGoogleSignInEnabled(): Promise<boolean> {
  try {
    const response = await fetch(`${SUPABASE_URL}/auth/v1/settings`, {
      headers: { apikey: SUPABASE_ANON_KEY },
    })
    if (!response.ok) return true
    const settings: unknown = await response.json()
    if (settings && typeof settings === 'object' && 'external' in settings) {
      const external = settings.external
      if (external && typeof external === 'object' && 'google' in external) {
        return external.google === true
      }
    }
    return true
  } catch {
    return true
  }
}
