import type { FeedbackItem } from '../types/api'

const SEVERITIES: FeedbackItem['severity'][] = ['high', 'medium', 'low']

const severityStyles: Record<FeedbackItem['severity'], string> = {
  high: 'bg-peach text-peach-ink',
  medium: 'bg-butter text-butter-ink',
  low: 'bg-chip text-ink-2',
}

const severityLabels: Record<FeedbackItem['severity'], string> = {
  high: 'High priority',
  medium: 'Medium priority',
  low: 'Low priority',
}

function FeedbackRow({ item }: { item: FeedbackItem }) {
  return (
    <li className="flex gap-3 rounded-2xl border border-line bg-white p-4">
      <span
        className={`h-fit shrink-0 rounded-full px-2.5 py-0.5 text-xs font-extrabold uppercase ${severityStyles[item.severity]}`}
      >
        {item.severity}
      </span>
      <p className="text-sm text-ink-2">{item.message}</p>
    </li>
  )
}

interface FeedbackListProps {
  items: FeedbackItem[]
  groupBySeverity?: boolean
}

export default function FeedbackList({ items, groupBySeverity = false }: FeedbackListProps) {
  if (items.length === 0) {
    return <p className="text-sm text-muted">No feedback. Nice work.</p>
  }

  if (!groupBySeverity) {
    const sorted = [...items].sort((a, b) => SEVERITIES.indexOf(a.severity) - SEVERITIES.indexOf(b.severity))
    return (
      <ul className="space-y-2">
        {sorted.map((item, i) => (
          <FeedbackRow key={i} item={item} />
        ))}
      </ul>
    )
  }

  return (
    <div className="space-y-5">
      {SEVERITIES.map((severity) => {
        const group = items.filter((item) => item.severity === severity)
        if (group.length === 0) return null
        return (
          <section key={severity}>
            <h3 className="mb-2 text-sm font-bold text-ink-2">
              {severityLabels[severity]} ({group.length})
            </h3>
            <ul className="space-y-2">
              {group.map((item, i) => (
                <FeedbackRow key={i} item={item} />
              ))}
            </ul>
          </section>
        )
      })}
    </div>
  )
}
