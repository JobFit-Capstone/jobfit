// Response types for the FastAPI backend. Keep these in sync with its Pydantic schemas.

export interface Skill {
  name: string
  category: string
}

export interface FeedbackItem {
  type: string
  severity: 'high' | 'medium' | 'low'
  message: string
}

export interface StructureCheck {
  name: string
  passed: boolean
  points: number
}

export interface ResumeResponse {
  id: string
  filename: string
  sections: string[]
  skills: Skill[]
  structure_score: number
  structure_checks: StructureCheck[]
  general_feedback: FeedbackItem[]
  suggested_roles: string[]
  created_at: string
}

export interface AnalysisResponse {
  id: string
  resume_id: string
  job_title: string
  final_score: number
  skill_score: number
  semantic_score: number
  structure_score: number
  matched_skills: Skill[]
  missing_skills: Skill[]
  feedback_items: FeedbackItem[]
  created_at: string
}

export interface Profile {
  target_roles: string[]
  location: string
  remote_ok: boolean
  experience_level: string
}

// ---- Jobs ----
// Mirrors backend/dtos/job_dtos.py and backend/libraries/jobs/schemas.py.
// Python `X | None` fields are `X | null` here, since FastAPI serializes None as null.

export type DescriptionCategory =
  | 'overview'
  | 'responsibilities'
  | 'qualifications'
  | 'candidate_profile'
  | 'required'
  | 'preferred'
  | 'benefits'
  | 'about_company'
  | 'sponsorship'
  | 'funding'
  | 'leadership'
  | 'recent_news'
  | 'company_details'
  | 'other'

export interface JobDescriptionSection {
  heading: string | null
  category: DescriptionCategory
  text: string
}

export interface JobOut {
  id: string
  title: string
  company_name: string | null
  location: string | null
  is_remote: boolean | null
  department: string | null
  employment_type: string | null
  salary_text: string | null
  apply_url: string | null
  posted_at: string | null
}

export interface JobDetail extends JobOut {
  description: string
  posting_url: string | null
  description_sections: JobDescriptionSection[]
}

export interface JobListOut {
  items: JobOut[]
  total: number
  limit: number
  offset: number
}

// Query params for GET /api/jobs (a request type, not a response).
// `q` matches job title or company name on the backend.
export interface JobListParams {
  q?: string
  company?: string
  remote?: boolean
  limit?: number
  offset?: number
}
