import type { RequirementFinding } from '../types/api'
import { skillLabel } from '../utils/analysisPresentation'

export default function JobRequirements({ items }: { items: RequirementFinding[] }) {
  const skills = items.filter((item) => item.kind === 'skill')
  const supported = skills.filter((item) => item.status === 'supported')
  const limited = skills.filter((item) => item.status === 'limited')
  const missing = skills.filter((item) => item.status === 'unverified')
  const other = items.filter((item) => item.kind !== 'skill')
  const posting = new Map<string, string[]>()
  for (const item of items) {
    const excerpt = item.posting_excerpt.trim()
    if (!excerpt) continue
    const labels = posting.get(excerpt) ?? []
    posting.set(excerpt, [...new Set([...labels, skillLabel(item.label)])])
  }
  return (
    <section aria-labelledby="requirements-heading" className="space-y-4 rounded-xl border border-gray-200 bg-white p-5">
      <h2 id="requirements-heading" className="text-lg font-semibold">Your skills vs. this posting</h2>
      {!!skills.length && <p className="text-sm text-slate-600">{supported.length} backed by evidence, {limited.length} only listed{missing.length ? `, ${missing.length} not evidenced` : ''}</p>}
      <ul className="divide-y divide-slate-200">
        {supported.map((item) => (
          <li key={item.label} className="flex gap-3 py-3 text-sm">
            <span aria-hidden="true" className="text-lg text-emerald-700">✓</span>
            <div className="space-y-1"><p className="font-semibold text-slate-950"><span className="sr-only">Evidence found: </span>{skillLabel(item.label)}</p>
              {item.resume_excerpts.map((excerpt) => <blockquote key={excerpt} className="text-slate-700">{excerpt}</blockquote>)}
            </div>
          </li>
        ))}
        {!!limited.length && <li className="flex gap-3 py-3 text-sm"><span aria-hidden="true" className="text-lg text-amber-700">◐</span><div>
          <p className="font-semibold text-slate-950">{limited.map((item) => skillLabel(item.label)).join(' · ')}</p>
          <p className="text-slate-600">Listed, but no clear work or project example.</p>
        </div></li>}
        {!!missing.length && <li className="flex gap-3 py-3 text-sm"><span aria-hidden="true" className="text-lg text-slate-500">○</span><div>
          <p className="font-semibold text-slate-950">{missing.map((item) => skillLabel(item.label)).join(' · ')}</p>
          <p className="text-slate-600">No resume evidence found.</p>
        </div></li>}
      </ul>
      {!skills.length && <p className="text-sm text-slate-600">No skills were identified for this comparison.</p>}
      {!!other.length && <details className="rounded-lg border border-slate-200 p-3 text-sm">
        <summary className="cursor-pointer font-medium text-slate-800">Other qualifications ({other.length})</summary>
        <ul className="mt-3 space-y-3">{other.map((item) => <li key={`${item.label}:${item.posting_excerpt}`} className="space-y-1">
          <p className="font-medium">{item.label} · {item.status === 'supported' ? 'Evidence found' : item.status === 'limited' ? 'Limited evidence' : 'Needs review'}</p>
          {item.resume_excerpts.map((excerpt) => <blockquote key={excerpt}>{excerpt}</blockquote>)}
        </li>)}</ul>
      </details>}
      {!!posting.size && <details className="rounded-lg border border-slate-200 p-3 text-sm">
        <summary className="cursor-pointer font-medium text-slate-800">View posting excerpts</summary>
        <ul className="mt-3 space-y-3">{[...posting].map(([excerpt, labels]) => <li key={excerpt} className="space-y-1">
          <p className="font-medium text-slate-800">{labels.join(' · ')}</p><blockquote className="text-slate-600">{excerpt}</blockquote>
        </li>)}</ul>
      </details>}
    </section>
  )
}
