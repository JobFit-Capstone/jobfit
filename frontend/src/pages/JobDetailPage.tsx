import { useCallback } from 'react'
import { Link, useParams } from 'react-router-dom'
import JobCard from '../components/JobCard'
import { ErrorMessage, LoadingMessage } from '../components/StatusMessage'
import { useApi } from '../hooks/useApi'
import { getJob } from '../services/api'

export default function JobDetailPage() {
  const { id } = useParams()
  return <JobDetail key={id} id={id ?? ''} />
}

function JobDetail({ id }: { id: string }) {
  const load = useCallback(() => getJob(id), [id])
  const { data: job, error, retry } = useApi(load)

  if (error) return <ErrorMessage message={error} onRetry={retry} />
  if (!job) return <LoadingMessage label="Loading job…" />

  return (
    <div className="space-y-5">
      <JobCard job={job} detail />
      <Link to={`/analyze?job=${job.id}`} className="inline-block rounded-md bg-gray-900 px-4 py-2 text-white">
        Compare with a resume
      </Link>
      <section className="space-y-4 rounded-xl border border-gray-200 bg-white p-5">
        <h2 className="text-xl font-semibold">Job description</h2>
        {job.description_sections.length > 0
          ? job.description_sections.map((section, index) => (
              <div key={index}>
                {section.heading && <h3 className="font-semibold">{section.heading}</h3>}
                <p className="whitespace-pre-line">{section.text}</p>
              </div>
            ))
          : <p className="whitespace-pre-line">{job.description || 'No description available.'}</p>}
      </section>
    </div>
  )
}
