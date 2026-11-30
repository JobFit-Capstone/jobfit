import { Link } from 'react-router-dom'
import Logo from './Logo'
import { container } from './PageHeader'

interface FooterColumn {
  title: string
  links: { to: string; label: string }[]
}

const APP_COLUMNS: FooterColumn[] = [
  {
    title: 'Explore',
    links: [
      { to: '/jobs', label: 'Jobs' },
      { to: '/analyze', label: 'Analyze a job' },
      { to: '/saved', label: 'Saved Jobs' },
    ],
  },
  {
    title: 'Your stuff',
    links: [
      { to: '/documents', label: 'Documents' },
      { to: '/history', label: 'History' },
      { to: '/profile', label: 'Profile' },
    ],
  },
]

const YEAR = new Date().getFullYear()

// The navy footer under every page. Signed-out pages pass their own links.
export default function SiteFooter({ columns = APP_COLUMNS }: { columns?: FooterColumn[] }) {
  return (
    <footer className="bg-navy text-white">
      <div className={`${container} flex flex-wrap gap-12 pt-14 pb-10`}>
        <div className="flex-[2_1_280px] space-y-3.5">
          <Logo inverse />
          <p className="max-w-[300px] text-[15px] leading-relaxed text-on-navy">
            Find the jobs your resume is built for.
          </p>
        </div>
        {columns.map((column) => (
          <nav key={column.title} aria-label={column.title} className="flex flex-[1_1_160px] flex-col gap-2.5">
            <p className="text-[13px] font-bold tracking-[0.1em] text-orange-light uppercase">{column.title}</p>
            {column.links.map((link) => (
              <Link key={link.to} to={link.to} className="text-[15px] text-on-navy hover:text-orange-light">
                {link.label}
              </Link>
            ))}
          </nav>
        ))}
      </div>
      <div className="border-t border-white/15">
        <p className={`${container} py-4.5 text-[13px] text-on-navy`}>© {YEAR} JobFit</p>
      </div>
    </footer>
  )
}
