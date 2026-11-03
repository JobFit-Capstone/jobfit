// Remembers the most recent upload so /analyze knows which resume to use.
// Browser storage can be unavailable (private mode, blocked site data), so every access is guarded.

const STORAGE_KEY = 'jobfit:lastResume'

export interface LastResume {
  id: string
  filename: string
}

export function saveLastResume(resume: LastResume): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify({ id: resume.id, filename: resume.filename }))
  } catch {
    // Ignore; the analyze page will ask for an upload instead.
  }
}

export function loadLastResume(): LastResume | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return null
    const parsed: unknown = JSON.parse(raw)
    if (
      parsed &&
      typeof parsed === 'object' &&
      'id' in parsed &&
      'filename' in parsed &&
      typeof parsed.id === 'string' &&
      typeof parsed.filename === 'string'
    ) {
      return { id: parsed.id, filename: parsed.filename }
    }
    return null
  } catch {
    return null
  }
}
