import type { LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'

interface SectionCardProps {
  id: string
  icon: LucideIcon
  title: string
  description?: string
  action?: ReactNode
  children: ReactNode
}

export default function SectionCard({ id, icon: Icon, title, description, action, children }: SectionCardProps) {
  const headingId = `${id}-heading`

  return (
    <section id={id} aria-labelledby={headingId} className="scroll-mt-6 rounded-xl border border-gray-200 bg-white p-5">
      <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 id={headingId} className="flex items-center gap-2 text-lg font-semibold">
            <Icon size={18} aria-hidden /> {title}
          </h2>
          {description && <p className="mt-1 text-sm text-gray-600">{description}</p>}
        </div>
        {action}
      </div>
      {children}
    </section>
  )
}
