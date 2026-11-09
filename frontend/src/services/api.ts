import { mockAnalyses } from '../mocks/analysis'
import { mockJobs } from '../mocks/jobs'
import { mockProfile } from '../mocks/profile'
import { mockResume } from '../mocks/resume'
import type {
  AnalysisResponse,
  JobDetail,
  JobListOut,
  JobListParams,
  JobOut,
  Profile,
  ResumeResponse,
} from '../types/api'
import { supabase } from './supabase'

// Which areas return fixtures from src/mocks instead of hitting the backend.
// Flip one to false once its endpoint is live, so each area goes live on its own.
//   jobs:     GET /api/jobs and /api/jobs/{id} exist on develop and match our types.
//   resumes:  the live upload response doesn't match ResumeResponse yet (team decision pending).
//   analyses, profile, saved: no backend endpoints yet.
const MOCKS = {
  resumes: true,
  analyses: true,
  profile: true,
  jobs: true,
  saved: true,
}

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

// ---- Resumes, analyses, profile ----
// Paths are placeholders until the backend confirms them (only /api/resumes/upload exists today).

export function uploadResume(file: File, onProgress: (percent: number) => void): Promise<ResumeResponse> {
  if (MOCKS.resumes) return mockUpload({ ...mockResume, filename: file.name }, onProgress)
  const form = new FormData()
  form.append('file', file)
  return uploadWithProgress<ResumeResponse>('/api/resumes/upload', form, onProgress)
}

export function getResume(id: string): Promise<ResumeResponse> {
  if (MOCKS.resumes) return mock(mockResume)
  return request<ResumeResponse>(`/api/resumes/${id}`)
}

// Mock mode keeps analyses created this session in memory, so new ones show up in results and history.
const mockAnalysisStore: AnalysisResponse[] = [...mockAnalyses]

export function createAnalysis(resumeId: string, jobTitle: string, jobDescription: string): Promise<AnalysisResponse> {
  if (MOCKS.analyses) {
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
  if (MOCKS.analyses) {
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
  if (MOCKS.analyses) return mock(mockAnalysisStore)
  return request<AnalysisResponse[]>('/api/analyses')
}

export function getProfile(): Promise<Profile> {
  if (MOCKS.profile) return mock(mockProfile)
  return request<Profile>('/api/profile')
}

// ---- Jobs (endpoints are live on develop) ----

// GET /api/jobs returns a list without descriptions; strip them so mock mode
// can't accidentally let a page depend on fields the real list doesn't send.
function toJobOut({ description: _d, posting_url: _p, description_sections: _s, ...job }: JobDetail): JobOut {
  return job
}

// Same filtering and order as backend/repositories/job_repository.py:list_jobs,
// so a page behaves identically when MOCKS.jobs is switched off.
function filterMockJobs({ q, company, remote }: JobListParams): JobDetail[] {
  const needle = q?.trim().toLowerCase()
  return mockJobs
    .filter((job) => {
      const companyName = job.company_name?.toLowerCase() ?? ''
      if (needle && !job.title.toLowerCase().includes(needle) && !companyName.includes(needle)) return false
      if (company && companyName !== company.trim().toLowerCase()) return false
      // The backend uses SQL `IS`, so jobs with an unknown remote flag match neither true nor false.
      if (remote !== undefined && job.is_remote !== remote) return false
      return true
    })
    .sort((a, b) => {
      if (a.posted_at === b.posted_at) return 0
      if (!a.posted_at) return 1
      if (!b.posted_at) return -1
      return b.posted_at.localeCompare(a.posted_at)
    })
}

export function getJobs(params: JobListParams = {}): Promise<JobListOut> {
  const limit = params.limit ?? 20
  const offset = params.offset ?? 0

  if (MOCKS.jobs) {
    const matches = filterMockJobs(params)
    return mock({ items: matches.slice(offset, offset + limit).map(toJobOut), total: matches.length, limit, offset })
  }

  // Only send filters that are set; an empty `q=` would still be a filter on the backend.
  const query = new URLSearchParams({ limit: String(limit), offset: String(offset) })
  if (params.q?.trim()) query.set('q', params.q.trim())
  if (params.company?.trim()) query.set('company', params.company.trim())
  if (params.remote !== undefined) query.set('remote', String(params.remote))
  return request<JobListOut>(`/api/jobs?${query}`)
}

export async function getJob(id: string): Promise<JobDetail> {
  if (MOCKS.jobs) {
    const found = mockJobs.find((job) => job.id === id)
    if (!found) {
      await mock(null)
      throw new ApiError(404, 'Job not found', null)
    }
    return mock(found)
  }
  return request<JobDetail>(`/api/jobs/${encodeURIComponent(id)}`)
}

// ---- Saved jobs ----
// TBD: confirm with backend. A `saved_jobs` table exists, but there is no endpoint or DTO yet.
// The job shape (JobOut) is real; the paths and methods below are placeholders.

const mockSavedIds = new Set<string>([mockJobs[1].id])

export function getSavedJobs(): Promise<JobOut[]> {
  if (MOCKS.saved) return mock(mockJobs.filter((job) => mockSavedIds.has(job.id)).map(toJobOut))
  return request<JobOut[]>('/api/saved-jobs')
}

export async function saveJob(jobId: string): Promise<void> {
  if (MOCKS.saved) {
    await mock(null, 300)
    mockSavedIds.add(jobId)
    return
  }
  await request<null>(`/api/saved-jobs/${encodeURIComponent(jobId)}`, { method: 'PUT' })
}

export async function unsaveJob(jobId: string): Promise<void> {
  if (MOCKS.saved) {
    await mock(null, 300)
    mockSavedIds.delete(jobId)
    return
  }
  await request<null>(`/api/saved-jobs/${encodeURIComponent(jobId)}`, { method: 'DELETE' })
}
