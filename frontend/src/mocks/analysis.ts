import type { AnalysisResponse } from '../types/api'

export const mockAnalysis: AnalysisResponse = {
  id: 'b81e4c07-2d5a-4f9e-8c36-0a7f1e2d9b54',
  resume_id: '3f6c2a8e-91b4-4d2f-a7c1-5e8d0b9f1a23',
  job_title: 'Frontend Engineer',
  final_score: 72,
  skill_score: 68,
  semantic_score: 75,
  structure_score: 78,
  matched_skills: [
    { name: 'TypeScript', category: 'Languages' },
    { name: 'React', category: 'Frameworks' },
    { name: 'Git', category: 'Tools' },
  ],
  missing_skills: [
    { name: 'Next.js', category: 'Frameworks' },
    { name: 'Jest', category: 'Testing' },
    { name: 'Accessibility (WCAG)', category: 'Practices' },
  ],
  feedback_items: [
    {
      type: 'missing_skill',
      severity: 'high',
      message: 'The posting asks for unit testing experience. If you have used Jest or Vitest, list it and mention it in a project bullet.',
    },
    {
      type: 'keyword',
      severity: 'medium',
      message: 'The posting mentions accessibility three times. Call out any work with ARIA roles or keyboard navigation.',
    },
    {
      type: 'impact',
      severity: 'low',
      message: 'Move your React project above the Python data project so the most relevant work appears first.',
    },
  ],
  created_at: '2026-10-10T18:45:31Z',
}
