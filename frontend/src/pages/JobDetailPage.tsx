import { ArrowLeft } from 'lucide-react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { JobPostingDetail } from '../components/JobBrowser'
import { PageBody } from '../components/PageHeader'
import { button } from '../components/ui'

export default function JobDetailPage() {
  const { id } = useParams()
  const [params] = useSearchParams()

  if (!id) return null
  return (
    <PageBody>
      <div className="mx-auto max-w-4xl space-y-4">
      <Link to="/jobs" className={`${button.link} text-sm`}>
        <ArrowLeft size={16} aria-hidden /> Browse jobs
      </Link>
      <JobPostingDetail key={id} id={id} resumeId={params.get('resume') ?? undefined} />
      </div>
    </PageBody>
  )
}
