import { createClient } from '@supabase/supabase-js'

// Auth and private PDF storage. Structured app data goes through FastAPI.
export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_ANON_KEY,
)
