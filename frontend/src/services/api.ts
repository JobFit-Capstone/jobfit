import { mockAnalysis } from '../mocks/analysis'
import { mockProfile } from '../mocks/profile'
import { mockResume } from '../mocks/resume'
import type { AnalysisResponse, Profile, ResumeResponse } from '../types/api'
import { supabase } from './supabase'

// While true, every call below returns a fixture from src/mocks instead of hitting the backend.
export const USE_MOCKS = true

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL

export class ApiError extends Error {
  status: number
  body: unknown

  constructor(status: number, message: string, body: unknown) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.body = body
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)

  const { data } = await supabase.auth.getSession()
  const token = data.session?.access_token
  if (token) headers.set('Authorization', `Bearer ${token}`)

  // Let the browser set the multipart boundary for file uploads.
  if (init.body && !(init.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  const response = await fetch(`${API_BASE_URL}${path}`, { ...init, headers })

  const text = await response.text()
  let body: unknown = text
  try {
    body = text ? JSON.parse(text) : null
  } catch {
    // Not JSON; keep the raw text.
  }

  if (!response.ok) {
    const detail =
      body && typeof body === 'object' && 'detail' in body && typeof body.detail === 'string'
        ? body.detail
        : response.statusText
    throw new ApiError(response.status, detail || `Request failed with status ${response.status}`, body)
  }

  return body as T
}

function mock<T>(data: T): Promise<T> {
  return Promise.resolve(structuredClone(data))
}

// Endpoint paths are placeholders until the backend confirms them.

export function getResume(id: string): Promise<ResumeResponse> {
  if (USE_MOCKS) return mock(mockResume)
  return request<ResumeResponse>(`/resumes/${id}`)
}

export function getAnalysis(id: string): Promise<AnalysisResponse> {
  if (USE_MOCKS) return mock(mockAnalysis)
  return request<AnalysisResponse>(`/analyses/${id}`)
}

export function getProfile(): Promise<Profile> {
  if (USE_MOCKS) return mock(mockProfile)
  return request<Profile>('/profile')
}
