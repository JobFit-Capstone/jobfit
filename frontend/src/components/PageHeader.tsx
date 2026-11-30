import type { ReactNode } from 'react'
import { eyebrow as eyebrowClass } from './ui'

// Matches the design's 1440px frame with 56px gutters on desktop.
export const container = 'mx-auto w-full max-w-[1440px] px-5 sm:px-8 lg:px-14'

// Pieces of the page header, for pages that build their own (the resume editor).
export const headerBand = 'border-b border-line bg-white'
export const headerInner = `${container} space-y-4 pt-10 pb-9 sm:pt-14 sm:pb-12`
export const headerRow = 'flex flex-wrap items-end justify-between gap-4'
export const headerActions = 'flex w-full flex-wrap items-center gap-3 sm:w-auto'
export const pageTitle = 'font-display text-4xl font-extrabold tracking-[-0.03em] sm:text-[56px] sm:leading-[1.05]'

interface PageHeaderProps {
  eyebrow?: string
  title: ReactNode
  description?: ReactNode
  actions?: ReactNode
  // A back link above the eyebrow.
  back?: ReactNode
}

// The white band at the top of each page: eyebrow, big title, and actions.
export function PageHeader({ eyebrow, title, description, actions, back }: PageHeaderProps) {
  return (
    <div className={headerBand}>
      <div className={headerInner}>
        {back}
        <div className={headerRow}>
          <div className="min-w-0 space-y-1.5">
            {eyebrow && <p className={eyebrowClass}>{eyebrow}</p>}
            <h1 className={`${pageTitle} break-words`}>
              {title}
            </h1>
            {description && <div className="pt-1 text-base text-muted">{description}</div>}
          </div>
          {actions && <div className={headerActions}>{actions}</div>}
        </div>
      </div>
    </div>
  )
}

export function PageBody({ children, className = '' }: { children: ReactNode; className?: string }) {
  return (
    <div className={`${container} pt-8 pb-16 sm:pt-10 sm:pb-24`}>
      <div className={className}>{children}</div>
    </div>
  )
}

export default function Page({ children, bodyClassName = 'space-y-6', ...header }: PageHeaderProps & {
  children: ReactNode
  bodyClassName?: string
}) {
  return (
    <>
      <PageHeader {...header} />
      <PageBody className={bodyClassName}>{children}</PageBody>
    </>
  )
}
