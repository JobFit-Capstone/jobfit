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
    <section aria-labelledby="requirements-heading" className="space-y-4 rounded-[22px] border border-line bg-white p-6">
      <h2 id="requirements-heading" className="font-display text-[22px] font-extrabold">Your skills vs. this posting</h2>
      {!!skills.length && <p className="text-sm text-muted">{supported.length} backed by evidence, {limited.length} only listed{missing.length ? `, ${missing.length} not evidenced` : ''}</p>}
      <ul className="divide-y divide-line-soft">
        {supported.map((item) => (
          <li key={item.label} className="flex gap-3 py-3 text-sm">
            <span aria-hidden="true" className="flex size-7 shrink-0 items-center justify-center rounded-full bg-mint text-sm font-extrabold text-mint-ink">✓</span>
            <div className="space-y-1"><p className="font-bold text-navy"><span className="sr-only">Evidence found: </span>{skillLabel(item.label)}</p>
              {item.resume_excerpts.map((excerpt) => <blockquote key={excerpt} className="border-l-2 border-mint-ring/40 pl-3 text-ink-2">{excerpt}</blockquote>)}
            </div>
          </li>
        ))}
        {!!limited.length && <li className="flex gap-3 py-3 text-sm"><span aria-hidden="true" className="flex size-7 shrink-0 items-center justify-center rounded-full bg-butter text-sm font-extrabold text-butter-ink">◐</span><div>
          <p className="font-bold text-navy">{limited.map((item) => skillLabel(item.label)).join(' · ')}</p>
          <p className="text-muted">Listed, but no clear work or project example.</p>
        </div></li>}
        {!!missing.length && <li className="flex gap-3 py-3 text-sm"><span aria-hidden="true" className="flex size-7 shrink-0 items-center justify-center rounded-full bg-peach text-sm font-extrabold text-peach-ink">○</span><div>
          <p className="font-bold text-navy">{missing.map((item) => skillLabel(item.label)).join(' · ')}</p>
          <p className="text-muted">No resume evidence found.</p>
        </div></li>}
      </ul>
      {!skills.length && <p className="text-sm text-muted">No skills were identified for this comparison.</p>}
      {!!other.length && <details className="rounded-2xl border border-line bg-gray-50 p-4 text-sm">
        <summary className="cursor-pointer font-bold text-navy">Other qualifications ({other.length})</summary>
        <ul className="mt-3 space-y-3">{other.map((item) => <li key={`${item.label}:${item.posting_excerpt}`} className="space-y-1">
          <p className="font-bold">{item.label} · {item.status === 'supported' ? 'Evidence found' : item.status === 'limited' ? 'Limited evidence' : 'Needs review'}</p>
          {item.resume_excerpts.map((excerpt) => <blockquote key={excerpt}>{excerpt}</blockquote>)}
        </li>)}</ul>
      </details>}
      {!!posting.size && <details className="rounded-2xl border border-line bg-gray-50 p-4 text-sm">
        <summary className="cursor-pointer font-bold text-navy">View posting excerpts</summary>
        <ul className="mt-3 space-y-3">{[...posting].map(([excerpt, labels]) => <li key={excerpt} className="space-y-1">
          <p className="font-bold text-navy">{labels.join(' · ')}</p><blockquote className="text-muted">{excerpt}</blockquote>
        </li>)}</ul>
      </details>}
    </section>
  )
}
