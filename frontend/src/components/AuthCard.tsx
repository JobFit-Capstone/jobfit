import type { ReactNode } from 'react'

interface AuthCardProps {
  title: string
  children: ReactNode
  footer: ReactNode
}

export default function AuthCard({ title, children, footer }: AuthCardProps) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-gray-50 px-4">
      <div className="w-full max-w-sm">
        <p className="mb-6 text-center text-3xl font-bold tracking-tight text-gray-900">JobFit</p>
        <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
          <h1 className="mb-5 text-xl font-semibold text-gray-900">{title}</h1>
          {children}
        </div>
        <p className="mt-4 text-center text-sm text-gray-600">{footer}</p>
      </div>
    </div>
  )
}
