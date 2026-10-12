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
