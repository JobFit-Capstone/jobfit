import { ArrowLeft } from 'lucide-react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { JobPostingDetail } from '../components/JobBrowser'

export default function JobDetailPage() {
  const { id } = useParams()
  const [params] = useSearchParams()

  if (!id) return null
  return (
    <div className="space-y-3">
      <Link to="/jobs" className="inline-flex items-center gap-1 text-sm font-medium text-indigo-700 hover:underline">
        <ArrowLeft size={16} aria-hidden /> Browse jobs
      </Link>
      <JobPostingDetail key={id} id={id} resumeId={params.get('resume') ?? undefined} />
    </div>
  )
}
