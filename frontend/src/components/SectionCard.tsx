import type { LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'
import { sectionTitle } from './ui'

// Soft tile colours for section icons, rotated like the design's stickers.
const TONES = {
  mist: 'bg-mist text-navy -rotate-6',
  peach: 'bg-peach text-peach-ink rotate-6',
  sky: 'bg-sky text-sky-ink -rotate-3',
  mint: 'bg-mint text-mint-ink rotate-3',
  butter: 'bg-butter text-butter-ink -rotate-3',
}

interface SectionCardProps {
  id: string
  icon: LucideIcon
  title: string
  description?: string
  action?: ReactNode
  tone?: keyof typeof TONES
  children: ReactNode
}

export default function SectionCard({ id, icon: Icon, title, description, action, tone = 'mist', children }: SectionCardProps) {
  const headingId = `${id}-heading`

  return (
    <section id={id} aria-labelledby={headingId} className="scroll-mt-24 rounded-[22px] border border-line bg-white p-6">
      <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
        <div className="flex min-w-0 items-start gap-3.5">
          <span aria-hidden="true" className={`flex size-11 shrink-0 items-center justify-center rounded-xl ${TONES[tone]}`}>
            <Icon size={20} />
          </span>
          <div className="min-w-0 pt-1">
            <h2 id={headingId} className={sectionTitle}>{title}</h2>
            {description && <p className="mt-1 text-sm text-muted">{description}</p>}
          </div>
        </div>
        {action}
      </div>
      {children}
    </section>
  )
}
