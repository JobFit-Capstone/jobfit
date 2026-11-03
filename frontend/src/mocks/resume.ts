import type { ResumeResponse } from '../types/api'

export const mockResume: ResumeResponse = {
  id: '3f6c2a8e-91b4-4d2f-a7c1-5e8d0b9f1a23',
  filename: 'jordan_lee_resume.pdf',
  sections: ['Contact', 'Education', 'Experience', 'Projects', 'Skills'],
  skills: [
    { name: 'TypeScript', category: 'Languages' },
    { name: 'Python', category: 'Languages' },
    { name: 'SQL', category: 'Languages' },
    { name: 'React', category: 'Frameworks' },
    { name: 'FastAPI', category: 'Frameworks' },
    { name: 'PostgreSQL', category: 'Databases' },
    { name: 'Git', category: 'Tools' },
    { name: 'Docker', category: 'Tools' },
  ],
  structure_score: 78,
  structure_checks: [
    { name: 'Contact information present', passed: true, points: 10 },
    { name: 'Education section present', passed: true, points: 10 },
    { name: 'Experience uses bullet points', passed: true, points: 15 },
    { name: 'Bullets start with action verbs', passed: false, points: 0 },
    { name: 'Quantified achievements', passed: false, points: 0 },
    { name: 'Fits on one page', passed: true, points: 10 },
  ],
  general_feedback: [
    {
      type: 'impact',
      severity: 'high',
      message:
        'Only 1 of 9 experience bullets includes a number. Add metrics such as users served, latency reduced, or test coverage.',
    },
    {
      type: 'wording',
      severity: 'medium',
      message: 'Several bullets begin with "Responsible for". Lead with a strong action verb like "Built" or "Designed".',
    },
    {
      type: 'formatting',
      severity: 'low',
      message: 'Dates use mixed formats (Jan 2025 and 01/2025). Pick one format throughout.',
    },
  ],
  suggested_roles: ['Frontend Engineer', 'Full-Stack Engineer', 'Software Engineer I'],
  created_at: '2026-10-10T18:42:05Z',
}
