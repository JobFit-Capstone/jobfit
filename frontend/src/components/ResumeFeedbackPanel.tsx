import { Link } from 'react-router-dom'
import type { ResumeFeedback, ResumeFinding } from '../types/api'
import { mergedFeedback } from '../utils/analysisPresentation'

function Findings({ title, items }: { title: string; items: ResumeFinding[] }) {
  if (!items.length) return null
  return (
    <div className="space-y-2">
      <h3 className="text-sm font-semibold text-slate-900">{title}</h3>
      <ul className="space-y-3">
        {items.map((item) => (
          <li key={item.title} className="space-y-1 text-sm text-slate-700">
            <p className="font-medium text-slate-900">{item.title}</p>
            {item.evidence && <blockquote className="border-l-2 border-slate-200 pl-3">{item.evidence}</blockquote>}
            <p>{item.message}</p>
          </li>
        ))}
      </ul>
    </div>
  )
}

export default function ResumeFeedbackPanel({ feedback, editorUrl, collapsed = false }: {
  feedback: ResumeFeedback
  editorUrl: string
  collapsed?: boolean
}) {
  const merged = mergedFeedback(feedback)
  if (!merged.strengths.length && !merged.improvements.length) return null
  const content = (
    <div className="space-y-4">
      <Findings title="Strengths" items={merged.strengths} />
      <Findings title="Improvements to consider" items={merged.improvements} />
      <Link to={editorUrl} className="inline-block text-sm font-medium text-indigo-700 hover:underline">Open resume editor</Link>
    </div>
  )
  if (collapsed) return (
    <details className="rounded-xl border border-gray-200 bg-white p-5">
      <summary className="cursor-pointer font-semibold text-slate-900">Resume feedback</summary>
      <div className="mt-4">{content}</div>
    </details>
  )
  return <section className="space-y-4 rounded-xl border border-gray-200 bg-white p-5">
    <h2 className="text-lg font-semibold">Resume feedback</h2>{content}
  </section>
}
