// Remembers the most recent upload so /analyze knows which resume to use.
// Browser storage can be unavailable (private mode, blocked site data), so every access is guarded.

const storageKey = (userId: string) => `jobfit:lastResume:${userId}`

export interface LastResume {
  id: string
  filename: string
}

export function saveLastResume(userId: string, resume: LastResume): void {
  try {
    localStorage.setItem(storageKey(userId), JSON.stringify({ id: resume.id, filename: resume.filename }))
  } catch {
    // Ignore; the analyze page will ask for an upload instead.
  }
}

export function loadLastResume(userId: string): LastResume | null {
  try {
    // The old unscoped key is ignored because its owner is unknown.
    const raw = localStorage.getItem(storageKey(userId))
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

export function clearLastResume(userId: string): void {
  try {
    localStorage.removeItem(storageKey(userId))
  } catch {
    // Resume availability is still determined by the backend.
  }
}
