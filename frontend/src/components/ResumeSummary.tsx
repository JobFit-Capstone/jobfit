import type { ReactNode } from 'react'
import type { ResumeUploadResponse } from '../types/api'
import ResumeFeedbackPanel from './ResumeFeedbackPanel'

function Card({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="rounded-xl border border-gray-200 bg-white p-5">
      <h2 className="mb-3 text-lg font-semibold">{title}</h2>
      {children}
    </section>
  )
}

export default function ResumeSummary({ resume }: { resume: ResumeUploadResponse }) {
  const parsed = resume.parsed_resume
  const sections = Object.entries(parsed.sections)
  const skills = Object.entries(parsed.skills)

  return (
    <div className="space-y-5">
      <ResumeFeedbackPanel feedback={resume.feedback} editorUrl={`/documents/${resume.resume_id}/edit`} />
      <Card title="Parsing summary">
        <p className="text-sm text-gray-600">
          {resume.page_count} {resume.page_count === 1 ? 'page' : 'pages'} · {resume.word_count} words detected
        </p>
      </Card>

      {sections.map(([section, lines]) => (
        <Card key={section} title={section}>
          <ul className="space-y-1 text-sm text-gray-700">
            {lines.map((line, index) => <li key={`${section}-${index}`}>{line}</li>)}
          </ul>
        </Card>
      ))}

      <Card title="Detected skills">
        <div className="space-y-3">
          {skills.map(([category, names]) => (
            <div key={category}>
              <h3 className="mb-1.5 text-sm font-medium capitalize text-gray-600">{category}</h3>
              <div className="flex flex-wrap gap-2">
                {names.map((name) => <span key={name} className="rounded-md border border-gray-200 px-2.5 py-1 text-sm">{name}</span>)}
              </div>
            </div>
          ))}
        </div>
      </Card>

      {parsed.projects.length > 0 && (
        <Card title="Projects">
          <div className="space-y-4">
            {parsed.projects.map((project, index) => (
              <div key={`${project.title}-${index}`}>
                <h3 className="font-medium">{project.title}</h3>
                {project.stack_raw && <p className="text-sm text-gray-600">{project.stack_raw}</p>}
                <ul className="mt-1 list-inside list-disc space-y-1 text-sm text-gray-700">
                  {project.bullets.map((bullet, bulletIndex) => <li key={bulletIndex}>{bullet}</li>)}
                </ul>
              </div>
            ))}
          </div>
        </Card>
      )}

      {(parsed.education.length > 0 || parsed.experience.length > 0) && (
        <div className="grid gap-5 md:grid-cols-2">
          {parsed.education.length > 0 && <Card title="Education"><ul className="space-y-1 text-sm text-gray-700">{parsed.education.map((item, index) => <li key={index}>{item}</li>)}</ul></Card>}
          {parsed.experience.length > 0 && <Card title="Experience"><ul className="space-y-1 text-sm text-gray-700">{parsed.experience.map((item, index) => <li key={index}>{item}</li>)}</ul></Card>}
        </div>
      )}

      {sections.length === 0 && skills.length === 0 && (
        <p className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">
          The upload succeeded, but no resume sections or skills were detected.
        </p>
      )}
    </div>
  )
}
