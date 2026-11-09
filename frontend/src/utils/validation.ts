const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export const MIN_PASSWORD_LENGTH = 8

export function validateEmail(email: string): string | undefined {
  if (!email.trim()) return 'Email is required.'
  if (!EMAIL_PATTERN.test(email.trim())) return 'Enter a valid email address.'
  return undefined
}

// Mirrors the API's checks in backend/dtos/profile_dtos.py.
export function validatePhone(phone: string): string | undefined {
  const value = phone.trim()
  if (!value) return undefined
  const digits = value.replace(/\D/g, '').length
  if (!/^\+?[0-9 ().-]+$/.test(value) || digits < 7 || digits > 15) return 'Enter a valid phone number.'
  return undefined
}

export function validateUrl(url: string): string | undefined {
  const value = url.trim()
  if (!value) return undefined
  if (!/^https?:\/\/[^\s/]*\.[^\s/]*(\/\S*)?$/i.test(value)) return 'Enter a full URL, like https://example.com.'
  return undefined
}

// Lets people type "linkedin.com/in/name" without the scheme.
export function withHttps(url: string): string {
  const value = url.trim()
  return value && !/^[a-z][a-z0-9+.-]*:\/\//i.test(value) ? `https://${value}` : value
}

export function errorMessage(error: unknown, fallback = 'Something went wrong. Please try again.'): string {
  return error instanceof Error && error.message ? error.message : fallback
}
