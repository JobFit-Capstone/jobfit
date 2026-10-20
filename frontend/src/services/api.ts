import { mockAnalyses } from '../mocks/analysis'
import { mockProfile } from '../mocks/profile'
import { mockResume } from '../mocks/resume'
import type { AnalysisResponse, Profile, ResumeResponse } from '../types/api'
import { supabase } from './supabase'

// While true, every call below returns a fixture from src/mocks instead of hitting the backend.
export const USE_MOCKS = true

// Simulated latency for mock responses, so loading states are visible.
const MOCK_DELAY_MS = 700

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

async function getAccessToken(): Promise<string | undefined> {
  const { data } = await supabase.auth.getSession()
  return data.session?.access_token
}

function parseBody(text: string): unknown {
  if (!text) return null
  try {
    return JSON.parse(text)
  } catch {
    return text
  }
}

function toApiError(status: number, statusText: string, body: unknown): ApiError {
  const detail =
    body && typeof body === 'object' && 'detail' in body && typeof body.detail === 'string'
      ? body.detail
      : statusText
  return new ApiError(status, detail || `Request failed with status ${status}`, body)
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)

  const token = await getAccessToken()
  if (token) headers.set('Authorization', `Bearer ${token}`)

  // Let the browser set the multipart boundary for file uploads.
  if (init.body && !(init.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  const response = await fetch(`${API_BASE_URL}${path}`, { ...init, headers })
  const body = parseBody(await response.text())

  if (!response.ok) throw toApiError(response.status, response.statusText, body)
  return body as T
}

function mock<T>(data: T, delayMs = MOCK_DELAY_MS): Promise<T> {
  return new Promise((resolve) => setTimeout(() => resolve(structuredClone(data)), delayMs))
}

// fetch can't report upload progress, so file uploads use XMLHttpRequest.
async function uploadWithProgress<T>(path: string, form: FormData, onProgress: (percent: number) => void): Promise<T> {
  const token = await getAccessToken()

  return new Promise<T>((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open('POST', `${API_BASE_URL}${path}`)
    if (token) xhr.setRequestHeader('Authorization', `Bearer ${token}`)

    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable) onProgress(Math.round((event.loaded / event.total) * 100))
    }
    xhr.onload = () => {
      const body = parseBody(xhr.responseText)
      if (xhr.status >= 200 && xhr.status < 300) resolve(body as T)
      else reject(toApiError(xhr.status, xhr.statusText, body))
    }
    xhr.onerror = () => reject(new ApiError(0, 'Could not reach the server. Check your connection and try again.', null))

    xhr.send(form)
  })
}

function mockUpload<T>(data: T, onProgress: (percent: number) => void): Promise<T> {
  return new Promise((resolve) => {
    let percent = 0
    const timer = setInterval(() => {
      percent += 10
      onProgress(percent)
      if (percent >= 100) {
        clearInterval(timer)
        resolve(structuredClone(data))
      }
    }, 150)
  })
}

// Endpoint paths are placeholders until the backend confirms them.

export function uploadResume(file: File, onProgress: (percent: number) => void): Promise<ResumeResponse> {
  if (USE_MOCKS) return mockUpload({ ...mockResume, filename: file.name }, onProgress)
  const form = new FormData()
  form.append('file', file)
  return uploadWithProgress<ResumeResponse>('/api/resumes/upload', form, onProgress)
}

export function getResume(id: string): Promise<ResumeResponse> {
  if (USE_MOCKS) return mock(mockResume)
  return request<ResumeResponse>(`/api/resumes/${id}`)
}

// Mock mode keeps analyses created this session in memory, so new ones show up in results and history.
const mockAnalysisStore: AnalysisResponse[] = [...mockAnalyses]

export function createAnalysis(resumeId: string, jobTitle: string, jobDescription: string): Promise<AnalysisResponse> {
  if (USE_MOCKS) {
    const created: AnalysisResponse = {
      ...structuredClone(mockAnalyses[0]),
      id: crypto.randomUUID(),
      resume_id: resumeId,
      job_title: jobTitle,
      created_at: new Date().toISOString(),
    }
    mockAnalysisStore.unshift(created)
    return mock(created, 1500)
  }
  return request<AnalysisResponse>('/api/analyses', {
    method: 'POST',
    body: JSON.stringify({ resume_id: resumeId, job_title: jobTitle, job_description: jobDescription }),
  })
}

export async function getAnalysis(id: string): Promise<AnalysisResponse> {
  if (USE_MOCKS) {
    const found = mockAnalysisStore.find((analysis) => analysis.id === id)
    if (!found) {
      await mock(null)
      throw new ApiError(404, 'Analysis not found', null)
    }
    return mock(found)
  }
  return request<AnalysisResponse>(`/api/analyses/${id}`)
}

export function getAnalyses(): Promise<AnalysisResponse[]> {
  if (USE_MOCKS) return mock(mockAnalysisStore)
  return request<AnalysisResponse[]>('/api/analyses')
}

export function getProfile(): Promise<Profile> {
  if (USE_MOCKS) return mock(mockProfile)
  return request<Profile>('/api/profile')
}
