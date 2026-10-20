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

// Past analyses for /history, newest first. The first entry is mockAnalysis.
export const mockAnalyses: AnalysisResponse[] = [
  mockAnalysis,
  {
    id: '5c2d9f61-7e3a-4b8c-9d14-2f6a8e0c3b71',
    resume_id: '3f6c2a8e-91b4-4d2f-a7c1-5e8d0b9f1a23',
    job_title: 'Full-Stack Engineer',
    final_score: 64,
    skill_score: 61,
    semantic_score: 66,
    structure_score: 78,
    matched_skills: [
      { name: 'TypeScript', category: 'Languages' },
      { name: 'Python', category: 'Languages' },
      { name: 'React', category: 'Frameworks' },
      { name: 'PostgreSQL', category: 'Databases' },
    ],
    missing_skills: [
      { name: 'Node.js', category: 'Frameworks' },
      { name: 'AWS', category: 'Cloud' },
      { name: 'CI/CD', category: 'Practices' },
      { name: 'GraphQL', category: 'Frameworks' },
    ],
    feedback_items: [
      {
        type: 'missing_skill',
        severity: 'high',
        message: 'The role is heavy on Node.js services. If you have built any Express or Node APIs, add them to Projects.',
      },
      {
        type: 'missing_skill',
        severity: 'medium',
        message: 'AWS appears in the requirements. Mention any deployment experience, even on student or free-tier projects.',
      },
      {
        type: 'keyword',
        severity: 'low',
        message: 'Use "CI/CD" explicitly if you have set up GitHub Actions or similar pipelines.',
      },
    ],
    created_at: '2026-10-08T21:10:44Z',
  },
  {
    id: 'e4a7b3c2-1f9d-4e60-b8a5-7d3c2e1f0a96',
    resume_id: '3f6c2a8e-91b4-4d2f-a7c1-5e8d0b9f1a23',
    job_title: 'Data Analyst',
    final_score: 41,
    skill_score: 35,
    semantic_score: 44,
    structure_score: 78,
    matched_skills: [
      { name: 'SQL', category: 'Languages' },
      { name: 'Python', category: 'Languages' },
    ],
    missing_skills: [
      { name: 'Tableau', category: 'Tools' },
      { name: 'Excel', category: 'Tools' },
      { name: 'Statistics', category: 'Practices' },
      { name: 'pandas', category: 'Libraries' },
      { name: 'A/B testing', category: 'Practices' },
    ],
    feedback_items: [
      {
        type: 'fit',
        severity: 'high',
        message: 'This resume is focused on software engineering. For analyst roles, lead with data projects and the questions they answered.',
      },
      {
        type: 'missing_skill',
        severity: 'high',
        message: 'No visualization tools are listed. Add Tableau, Power BI, or matplotlib if you have used them.',
      },
      {
        type: 'keyword',
        severity: 'medium',
        message: 'Mention statistics coursework (for example, regression or hypothesis testing) in Education.',
      },
    ],
    created_at: '2026-10-03T16:27:09Z',
  },
]
