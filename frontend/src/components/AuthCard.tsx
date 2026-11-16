import type { ReactNode } from 'react'
import { JobFitDetails, JobFitIntro } from './auth/JobFitPitch'

interface AuthCardProps {
  title: string
  children: ReactNode
  footer: ReactNode
}

// Login/signup shell: the pitch on the left (desktop) or around the form (phone).
export default function AuthCard({ title, children, footer }: AuthCardProps) {
  return (
    <div className="min-h-screen bg-gray-50 lg:grid lg:grid-cols-[1.1fr_1fr]">
      <aside className="hidden bg-gray-900 px-12 py-12 lg:flex lg:flex-col lg:justify-center xl:px-20">
        <div className="mx-auto w-full max-w-lg space-y-10">
          <JobFitIntro dark />
          <JobFitDetails />
        </div>
      </aside>

      <main className="flex flex-col items-center px-4 py-10 lg:justify-center lg:py-12">
        <div className="w-full max-w-sm">
          <div className="mb-8 lg:hidden">
            <JobFitIntro />
          </div>
          <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
            <h1 className="mb-5 text-xl font-semibold text-gray-900">{title}</h1>
            {children}
          </div>
          <p className="mt-4 text-center text-sm text-gray-600">{footer}</p>
        </div>

        <div className="mt-10 w-full max-w-sm rounded-2xl bg-gray-900 p-6 lg:hidden">
          <JobFitDetails />
        </div>
      </main>
    </div>
  )
}
