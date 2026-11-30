import { useParams, useSearchParams } from 'react-router-dom'
import { JobPostingDetail } from '../components/JobBrowser'

export default function JobDetailPage() {
  const { id } = useParams()
  const [params] = useSearchParams()

  if (!id) return null
  return <JobPostingDetail key={id} id={id} resumeId={params.get('resume') ?? undefined} page />
}
