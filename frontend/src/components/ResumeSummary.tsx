import type { ReactNode } from 'react'
import type { ResumeResponse, Skill } from '../types/api'
import FeedbackList from './FeedbackList'
import ScoreMeter from './ScoreMeter'

function Card({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="rounded-xl border border-gray-200 bg-white p-5">
      <h2 className="mb-3 text-lg font-semibold">{title}</h2>
      {children}
    </section>
  )
}

function groupByCategory(skills: Skill[]): [string, string[]][] {
  const groups = new Map<string, string[]>()
  for (const skill of skills) {
    const names = groups.get(skill.category) ?? []
    names.push(skill.name)
    groups.set(skill.category, names)
  }
  return [...groups.entries()]
}

export default function ResumeSummary({ resume }: { resume: ResumeResponse }) {
  return (
    <div className="space-y-5">
      <Card title="Structure score">
        <ScoreMeter
          label="Overall structure"
          score={resume.structure_score}
          description="How well your resume follows standard formatting and section conventions."
        />
        <ul className="mt-4 divide-y divide-gray-100">
          {resume.structure_checks.map((check) => (
            <li key={check.name} className="flex items-center justify-between gap-4 py-2 text-sm">
              <span className="flex items-center gap-2">
                <span
                  aria-label={check.passed ? 'Passed' : 'Failed'}
                  className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-xs font-bold ${
                    check.passed ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'
                  }`}
                >
                  {check.passed ? '✓' : '✗'}
                </span>
                {check.name}
              </span>
              <span className={`shrink-0 ${check.passed ? 'text-gray-600' : 'text-gray-400'}`}>
                +{check.points} pts
              </span>
            </li>
          ))}
        </ul>
      </Card>

      <div className="grid gap-5 md:grid-cols-2">
        <Card title="Detected sections">
          <div className="flex flex-wrap gap-2">
            {resume.sections.map((section) => (
              <span key={section} className="rounded-full bg-gray-100 px-3 py-1 text-sm text-gray-800">
                {section}
              </span>
            ))}
          </div>
        </Card>

        <Card title="Suggested roles">
          <ul className="list-inside list-disc space-y-1 text-sm text-gray-800">
            {resume.suggested_roles.map((role) => (
              <li key={role}>{role}</li>
            ))}
          </ul>
        </Card>
      </div>

      <Card title={`Skills (${resume.skills.length})`}>
        <div className="space-y-3">
          {groupByCategory(resume.skills).map(([category, names]) => (
            <div key={category}>
              <h3 className="mb-1.5 text-sm font-medium text-gray-600">{category}</h3>
              <div className="flex flex-wrap gap-2">
                {names.map((name) => (
                  <span key={name} className="rounded-md border border-gray-200 px-2.5 py-1 text-sm">
                    {name}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      </Card>

      <Card title="Feedback">
        <FeedbackList items={resume.general_feedback} />
      </Card>
    </div>
  )
}
