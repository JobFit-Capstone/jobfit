import { mockAnalysis } from '../mocks/analysis'
import { mockResume } from '../mocks/resume'
import type {
  AnalysisResponse,
  AnalysisDetail,
  AnalysisHistoryItem,
  JobDetail,
  JobOut,
  JobSearchResponse,
  JobSkillOverlap,
  JobMatch,
  Profile,
  ProfileUpdate,
  ResumeListResponse,
  ResumeResponse,
  ResumeUploadResponse,
} from '../types/api'
import type { EditorChatRequest, EditorDocumentResponse, EditorEvent, ResumeDocument } from '../types/editor'
import { supabase } from './supabase'

// Keep fixtures for API areas that do not have backend routes yet.
export const USE_MOCKS = true

// Simulated latency for mock responses, so loading states are visible.
const MOCK_DELAY_MS = 700

// Use the local FastAPI port during development unless an API URL is configured.
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || (import.meta.env.DEV ? 'http://localhost:8000' : '')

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

// Resume upload always calls FastAPI; USE_MOCKS only applies to endpoints without backend routes.
export function uploadResume(file: File, onProgress: (percent: number) => void): Promise<ResumeUploadResponse> {
  const form = new FormData()
  const pdfFile = file.type === 'application/pdf'
    ? file
    : new File([file], file.name, { type: 'application/pdf' })
  form.append('file', pdfFile, file.name)
  return uploadWithProgress<ResumeUploadResponse>('/api/resumes/upload', form, onProgress)
}

export function getJobSkillOverlap(jobId: string, resumeId?: string): Promise<JobSkillOverlap | null> {
  const query = resumeId ? `?${new URLSearchParams({ resume_id: resumeId })}` : ''
  return request<JobSkillOverlap | null>(`/api/jobs/${jobId}/skill-overlap${query}`)
}

export interface JobSearchParams {
  query: string
  location?: string
  remote?: boolean
  datePosted?: 'all' | 'today' | '3days' | 'week' | 'month'
  employmentType?: '' | 'fulltime' | 'parttime' | 'contractor' | 'intern'
  page?: number
  live?: boolean
}

export function searchJobs(params: JobSearchParams): Promise<JobSearchResponse> {
  const query = new URLSearchParams({ q: params.query, page: String(params.page ?? 1) })
  if (params.location) query.set('location', params.location)
  if (params.remote !== undefined) query.set('remote', String(params.remote))
  if (params.datePosted) query.set('date_posted', params.datePosted)
  if (params.employmentType) query.set('employment_type', params.employmentType)
  if (params.live) query.set('live', 'true')

  return request<JobSearchResponse>(`/api/jobs/search?${query.toString()}`)
}

export function getResume(id: string): Promise<ResumeResponse> {
  if (USE_MOCKS) return mock(mockResume)
  return request<ResumeResponse>(`/api/resumes/${id}`)
}

export function getResumes(): Promise<ResumeListResponse> {
  return request<ResumeListResponse>('/api/resumes')
}

export function getAnalysis(id: string): Promise<AnalysisResponse> {
  if (USE_MOCKS) return mock(mockAnalysis)
  return request<AnalysisResponse>(`/api/analyses/${id}`)
}

export const getProfile = () => request<Profile>('/api/profile')

export function updateProfile(changes: ProfileUpdate) {
  return request<Profile>('/api/profile', { method: 'PATCH', body: JSON.stringify(changes) })
}


export async function downloadResumeJsonl(resumeId: string): Promise<void> {
  const token = await getAccessToken()
  const headers = new Headers()
  if (token) headers.set('Authorization', `Bearer ${token}`)
  const response = await fetch(`${API_BASE_URL}/api/resumes/${resumeId}/jsonl`, { headers })
  if (!response.ok) {
    throw toApiError(response.status, response.statusText, parseBody(await response.text()))
  }
  const url = URL.createObjectURL(await response.blob())
  const link = document.createElement('a')
  link.href = url
  link.download = `resume-${resumeId}.jsonl`
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}


export function matchJob(resumeId: string, jobId: string): Promise<JobMatch> {
  return request<JobMatch>(`/api/resumes/${resumeId}/matches/${jobId}`, { method: 'POST' })
}

export const getJob = (id: string) => request<JobDetail>(`/api/jobs/${encodeURIComponent(id)}`)
export const getSavedJobs = () => request<JobOut[]>('/api/jobs/saved')
export const getAnalysisHistory = (limit?: number) =>
  request<AnalysisHistoryItem[]>(limit ? `/api/analyses?limit=${limit}` : '/api/analyses')
export const getAnalysisDetail = (id: string) =>
  request<AnalysisDetail>(`/api/analyses/${encodeURIComponent(id)}`)

export function setJobSaved(id: string, saved: boolean) {
  return request<void>(`/api/jobs/saved/${id}`, { method: saved ? 'PUT' : 'DELETE' })
}

export function analyzeDescription(resumeId: string, title: string, description: string) {
  return request<string>(`/api/resumes/${resumeId}/analyses`, {
    method: 'POST',
    body: JSON.stringify({ title, description }),
  })
}

export function deleteResume(id: string) {
  return request<void>(`/api/resumes/${encodeURIComponent(id)}`, { method: 'DELETE' })
}

// The original PDF gives the editor better structure; without it the backend
// falls back to the text saved at upload.
export function openResumeEditor(resumeId: string, pdf: Blob | null): Promise<EditorDocumentResponse> {
  const form = new FormData()
  if (pdf) form.append('file', pdf, 'resume.pdf')
  return request<EditorDocumentResponse>(`/api/resumes/${encodeURIComponent(resumeId)}/editor`, {
    method: 'POST',
    body: form,
  })
}

export async function renderResumePdf(resumeId: string, document: ResumeDocument): Promise<Blob> {
  const token = await getAccessToken()
  const headers = new Headers({ 'Content-Type': 'application/json' })
  if (token) headers.set('Authorization', `Bearer ${token}`)
  const response = await fetch(`${API_BASE_URL}/api/resumes/${encodeURIComponent(resumeId)}/editor/pdf`, {
    method: 'POST',
    headers,
    body: JSON.stringify({ document }),
  })
  if (!response.ok) throw toApiError(response.status, response.statusText, parseBody(await response.text()))
  return response.blob()
}

// Streams server-sent events from the editor chat. Resolves when the stream ends.
export async function streamEditorChat(
  resumeId: string,
  body: EditorChatRequest,
  onEvent: (event: EditorEvent) => void,
  signal: AbortSignal,
): Promise<void> {
  const token = await getAccessToken()
  const headers = new Headers({ 'Content-Type': 'application/json', Accept: 'text/event-stream' })
  if (token) headers.set('Authorization', `Bearer ${token}`)

  let response: Response
  try {
    response = await fetch(`${API_BASE_URL}/api/resumes/${encodeURIComponent(resumeId)}/editor/chat`, {
      method: 'POST',
      headers,
      body: JSON.stringify(body),
      signal,
    })
  } catch (error) {
    if (signal.aborted) throw error
    throw new ApiError(0, 'Could not reach the server. Check your connection and try again.', null)
  }
  if (!response.ok || !response.body) {
    throw toApiError(response.status, response.statusText, parseBody(await response.text()))
  }

  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
  let buffer = ''
  for (;;) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += value
    let boundary: number
    while ((boundary = buffer.indexOf('\n\n')) !== -1) {
      const chunk = buffer.slice(0, boundary)
      buffer = buffer.slice(boundary + 2)
      const data = chunk.split('\n').filter((line) => line.startsWith('data:'))
        .map((line) => line.slice(5).trimStart()).join('\n')
      if (data) onEvent(JSON.parse(data) as EditorEvent)
    }
  }
}

export async function getJobsForYou() {
  const { items: resumes } = await getResumes()
  const resume = resumes[0]
  if (!resume) return { resume: null, jobs: [] }

  const { items: jobs } = await request<{ items: JobMatch[] }>(
    `/api/resumes/${resume.resume_id}/recommendations?limit=50`,
  )
  return { resume, jobs }
}
