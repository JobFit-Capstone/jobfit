import { Suspense } from 'react'
import { Link, NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { LoadingMessage } from './StatusMessage'

const navItems = [
  { to: '/upload', label: 'Upload' },
  { to: '/analyze', label: 'Analyze' },
  { to: '/jobs', label: 'Jobs' },
  { to: '/saved', label: 'Saved' },
  { to: '/history', label: 'History' },
]

export default function Layout() {
  const { signOut } = useAuth()

  return (
    <div className="min-h-screen bg-gray-50 text-gray-900">
      <header className="border-b border-gray-200 bg-white">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
          <Link to="/upload" className="text-xl font-bold tracking-tight">
            JobFit
          </Link>
          {/* On phones the nav drops to its own full-width row. */}
          <nav className="order-last flex w-full gap-4 overflow-x-auto whitespace-nowrap text-sm sm:order-none sm:w-auto sm:flex-1">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  isActive ? 'font-semibold text-gray-900' : 'text-gray-500 hover:text-gray-900'
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
          <button
            type="button"
            onClick={() => signOut()}
            className="ml-auto shrink-0 rounded-md border border-gray-300 px-3 py-1.5 text-sm hover:bg-gray-100 sm:ml-0"
          >
            Sign out
          </button>
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-4 py-8">
        {/* Pages are lazy-loaded; show a spinner here while a page's chunk downloads. */}
        <Suspense fallback={<LoadingMessage />}>
          <Outlet />
        </Suspense>
      </main>
    </div>
  )
}
