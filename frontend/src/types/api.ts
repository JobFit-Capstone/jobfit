// Response types for the FastAPI backend. Keep these in sync with its Pydantic schemas.

export interface Skill {
  name: string;
  category: string;
}

export interface FeedbackItem {
  type: string;
  severity: "high" | "medium" | "low";
  message: string;
}

export interface StructureCheck {
  name: string;
  passed: boolean;
  points: number;
}

export interface ResumeResponse {
  id: string;
  filename: string;
  sections: string[];
  skills: Skill[];
  structure_score: number;
  structure_checks: StructureCheck[];
  general_feedback: FeedbackItem[];
  suggested_roles: string[];
  created_at: string;
}

export interface ParsedResume {
  text: string;
  sections: Record<string, string[]>;
  skills: Record<string, string[]>;
  projects: {
    title: string;
    stack_raw: string;
    date: string | null;
    bullets: string[];
  }[];
  education: string[];
  experience: string[];
}

// Matches POST /api/resumes/upload in the FastAPI backend.
export interface ResumeUploadResponse {
  resume_id: string;
  filename: string | null;
  page_count: number;
  word_count: number;
  parsed_resume: ParsedResume;
  feedback: ResumeFeedback;
}

export interface JobSearchItem {
  job_id: string
  title: string
  company: string
  location: string | null
  remote: boolean | null
  employment_type: string | null
  salary_text?: string | null
  posted_at: string | null
  apply_url: string
  source: string
  also_listed_on: string[]
  publishers: string[]
  is_direct_apply: boolean
}

export interface ResumeListResponse {
  items: {
    resume_id: string
    filename: string | null
    created_at: string
  }[]
}

export interface JobSearchResponse {
  results: JobSearchItem[]
  page: number
  page_size: number
  total: number
  from_cache: boolean
  cached_at: string | null
  live_status: string
  quota_exhausted: boolean
}

export interface AnalysisResponse {
  id: string;
  resume_id: string;
  job_title: string;
  final_score: number;
  skill_score: number;
  semantic_score: number;
  structure_score: number;
  matched_skills: Skill[];
  missing_skills: Skill[];
  feedback_items: FeedbackItem[];
  created_at: string;
}

// Matches GET and PATCH /api/profile.
export interface Profile {
  id: string
  email: string | null
  full_name: string | null
  first_name: string | null
  last_name: string | null
  phone: string | null
  location: string | null
  linkedin_url: string | null
  portfolio_url: string | null
  created_at: string
  updated_at: string
}

export type ProfileField = 'first_name' | 'last_name' | 'phone' | 'location' | 'linkedin_url' | 'portfolio_url'

// Fields left out are unchanged; an empty string clears a field.
export type ProfileUpdate = Partial<Record<ProfileField, string>>

export interface JobMatch {
  match_id: string | null
  resume_id: string
  job_id: string
  title: string
  company: string | null
  salary_text?: string | null
  overall_score: number
  keyword_score: number
  tfidf_score: number
  semantic_score: number
  cosine_similarity: number
  matching_skills: string[]
  missing_skills: string[]
  embedding_model: string
  scoring_version: string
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
  description_sections: { heading: string | null; category: string; text: string }[]
}

export interface JobSkillOverlap {
  resume_id: string
  resume_filename: string | null
  matching_skills: string[]
  missing_skills: string[]
}

export interface AnalysisHistoryItem {
  id: string
  title: string
  filename: string | null
  overall_score: number
  keyword_score: number | null
  semantic_score: number | null
  matched_keywords: string[] | null
  missing_keywords: string[] | null
  created_at: string
}


export interface KeywordEvidence {
  keyword: string
  posting_excerpt: string | null
  resume_excerpt: string | null
}

export interface AnalysisDetail extends AnalysisHistoryItem {
  resume_id: string
  keyword_evidence: KeywordEvidence[]
  resume_feedback: ResumeFeedback
  requirements: RequirementFinding[]
  tfidf_score?: number | null
  scoring_version?: string | null
  semantic_fallback_reason?: string | null
  posting_terms?: { term: string; posting_excerpt: string }[]
  target_job?: JobOut | null
}

export interface ResumeFinding {
  title: string
  message: string
  evidence: string | null
}

export interface ResumeFeedback {
  strengths: ResumeFinding[]
  improvements: ResumeFinding[]
}

export interface RequirementFinding {
  kind: 'skill' | 'education' | 'experience'
  label: string
  priority: 'required' | 'preferred' | 'unspecified'
  status: 'supported' | 'limited' | 'unverified'
  posting_excerpt: string
  resume_excerpts: string[]
  guidance: string
}
