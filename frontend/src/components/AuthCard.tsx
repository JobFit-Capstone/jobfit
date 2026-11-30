import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { JobFitDetails, JobFitIntro } from './auth/JobFitPitch'
import Logo from './Logo'
import { container } from './PageHeader'
import SiteFooter from './SiteFooter'
import { button } from './ui'

interface AuthCardProps {
  title: string
  children: ReactNode
  footer: ReactNode
  // The header's link to the other auth page.
  switchLink?: { prompt: string; to: string; label: string }
}

const AUTH_FOOTER = [
  {
    title: 'Get started',
    links: [
      { to: '/login', label: 'Log in' },
      { to: '/signup', label: 'Create an account' },
    ],
  },
]

// Login/signup shell, laid out like the rest of the site: a white top bar, a
// hero band with the pitch beside the form, how-it-works cards, and the footer.
export default function AuthCard({ title, children, footer, switchLink }: AuthCardProps) {
  return (
    <div className="flex min-h-screen flex-col bg-surface text-navy">
      <header className="border-b border-line bg-white">
        <div className={`${container} flex items-center justify-between gap-4 py-3`}>
          <Link to="/login" className="rounded-xl">
            <Logo />
          </Link>
          {switchLink && (
            <p className="flex items-center gap-3 text-sm text-muted">
              <span className="hidden sm:inline">{switchLink.prompt}</span>
              <Link to={switchLink.to} className={button.secondary}>{switchLink.label}</Link>
            </p>
          )}
        </div>
      </header>

      <main className="flex-1">
        <div className="border-b border-line bg-white">
          <div className={`${container} flex flex-wrap items-center gap-x-16 gap-y-10 pt-10 pb-14 sm:pt-16 sm:pb-20`}>
            <div className="min-w-0 flex-[1_1_460px]">
              <JobFitIntro />
            </div>
            <div className="w-full flex-[0_1_440px] max-lg:order-first">
              <div className="rounded-3xl border border-line bg-white p-7 shadow-[0_24px_48px_rgba(0,36,78,0.12)] sm:p-8">
                <h1 className="mb-6 font-display text-[32px] leading-tight font-extrabold tracking-[-0.02em]">{title}</h1>
                {children}
                <p className="mt-6 border-t border-line-soft pt-5 text-center text-sm text-muted">{footer}</p>
              </div>
            </div>
          </div>
        </div>

        <JobFitDetails />
      </main>

      <SiteFooter columns={AUTH_FOOTER} />
    </div>
  )
}
