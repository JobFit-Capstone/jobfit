import type {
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
  ResumeUploadResponse,
} from '../types/api'
import type { EditorChatRequest, EditorDocumentResponse, EditorEvent, ResumeDocument } from '../types/editor'
import { supabase } from './supabase'
import { createSingleFlight } from './inFlight'
import { preparePdfUpload } from './pdfUpload'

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

const singleFlightRead = createSingleFlight()

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)

  const token = await getAccessToken()
  if (token) headers.set('Authorization', `Bearer ${token}`)

  // Let the browser set the multipart boundary for file uploads.
  if (init.body && !(init.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  const perform = async (): Promise<T> => {
    const response = await fetch(`${API_BASE_URL}${path}`, { ...init, headers })
    const body = parseBody(await response.text())

    if (!response.ok) throw toApiError(response.status, response.statusText, body)
    return body as T
  }

  // Strict Mode re-runs loading effects in development. Coalesce identical
  // default GETs by authentication token + URL, without sharing across users.
  // Explicit options (including abort signals) and writes keep their semantics.
  if (Object.keys(init).length === 0) {
    return singleFlightRead(JSON.stringify([API_BASE_URL, path, token]), perform)
  }
  return perform()
}

// fetch can't report upload progress, so file uploads use XMLHttpRequest.
async function uploadWithProgress<T>(
  path: string,
  upload: { body: Blob; contentType: string },
  onProgress: (percent: number) => void,
): Promise<T> {
  const token = await getAccessToken()

  return new Promise<T>((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open('POST', `${API_BASE_URL}${path}`)
    xhr.setRequestHeader('Content-Type', upload.contentType)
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

    xhr.send(upload.body)
  })
}

export async function uploadResume(file: File, onProgress: (percent: number) => void): Promise<ResumeUploadResponse> {
  const upload = await preparePdfUpload(file, file.name)
  return uploadWithProgress<ResumeUploadResponse>('/api/resumes/upload', upload, onProgress)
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

export function getResumes(): Promise<ResumeListResponse> {
  return request<ResumeListResponse>('/api/resumes')
}

// Falls back to the newest resume if the server has no active resume to report.
export function activeResume({ items, active_resume_id }: ResumeListResponse) {
  return items.find((item) => item.resume_id === active_resume_id) ?? items[0]
}

export function setActiveResume(resumeId: string) {
  return request<void>(`/api/resumes/${encodeURIComponent(resumeId)}/active`, { method: 'PUT' })
}

export const getProfile = () => request<Profile>('/api/profile')

export function updateProfile(changes: ProfileUpdate) {
  return request<Profile>('/api/profile', { method: 'PATCH', body: JSON.stringify(changes) })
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

export async function uploadResumePdf(resumeId: string, file: File): Promise<void> {
  const upload = await preparePdfUpload(file, file.name)
  return request<void>(`/api/resumes/${encodeURIComponent(resumeId)}/pdf`, {
    method: 'POST', headers: { 'Content-Type': upload.contentType }, body: upload.body,
  })
}

export function deleteResume(id: string) {
  return request<void>(`/api/resumes/${encodeURIComponent(id)}`, { method: 'DELETE' })
}

// The original PDF gives the editor better structure; without it the backend
// falls back to the text saved at upload.
export async function openResumeEditor(resumeId: string, pdf: Blob | null): Promise<EditorDocumentResponse> {
  const upload = pdf ? await preparePdfUpload(pdf, 'resume.pdf') : null
  return request<EditorDocumentResponse>(`/api/resumes/${encodeURIComponent(resumeId)}/editor`, {
    method: 'POST',
    headers: upload ? { 'Content-Type': upload.contentType } : undefined,
    body: upload?.body ?? new FormData(),
  })
}

export async function renderResumePdf(resumeId: string, document: ResumeDocument, singlePage: boolean): Promise<Blob> {
  const token = await getAccessToken()
  const headers = new Headers({ 'Content-Type': 'application/json' })
  if (token) headers.set('Authorization', `Bearer ${token}`)
  const response = await fetch(`${API_BASE_URL}/api/resumes/${encodeURIComponent(resumeId)}/editor/pdf`, {
    method: 'POST',
    headers,
    body: JSON.stringify({ document, single_page: singlePage }),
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
  const resume = activeResume(await getResumes())
  if (!resume) return { resume: null, jobs: [] }

  const { items: jobs } = await request<{ items: JobMatch[] }>(
    `/api/resumes/${resume.resume_id}/recommendations?limit=50`,
  )
  return { resume, jobs }
}
