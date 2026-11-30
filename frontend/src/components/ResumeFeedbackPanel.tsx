import { Link } from 'react-router-dom'
import { button } from './ui'
import type { ResumeFeedback, ResumeFinding } from '../types/api'
import { mergedFeedback } from '../utils/analysisPresentation'

function Findings({ title, items }: { title: string; items: ResumeFinding[] }) {
  if (!items.length) return null
  return (
    <div className="space-y-2">
      <h3 className="text-sm font-extrabold tracking-[0.06em] text-muted uppercase">{title}</h3>
      <ul className="space-y-3">
        {items.map((item) => (
          <li key={item.title} className="space-y-1.5 rounded-2xl bg-gray-50 p-4 text-sm text-ink-2">
            <p className="font-bold text-navy">{item.title}</p>
            {item.evidence && <blockquote className="border-l-2 border-orange-soft pl-3">{item.evidence}</blockquote>}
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
    <div className="space-y-5">
      <Findings title="Strengths" items={merged.strengths} />
      <Findings title="Improvements to consider" items={merged.improvements} />
      <Link to={editorUrl} className={button.soft}>Open resume editor</Link>
    </div>
  )
  if (collapsed) return (
    <details className="rounded-[22px] border border-line bg-white p-6">
      <summary className="font-bold text-navy">Resume feedback</summary>
      <div className="mt-4">{content}</div>
    </details>
  )
  return <section className="space-y-4 rounded-[22px] border border-line bg-white p-6">
    <h2 className="font-display text-[22px] font-extrabold">Resume feedback</h2>{content}
  </section>
}
