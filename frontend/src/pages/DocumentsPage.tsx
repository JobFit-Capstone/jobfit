import { Eye, FileText, SquarePen, Star, Trash2, Upload } from 'lucide-react'
import { Fragment, useState } from 'react'
import { Link } from 'react-router-dom'
import Page from '../components/PageHeader'
import ResumePdfPreview from '../components/ResumePdfPreview'
import { useAuth } from '../context/AuthContext'
import { CardListSkeleton } from '../components/Skeleton'
import { ErrorMessage } from '../components/StatusMessage'
import { button } from '../components/ui'
import { useApi } from '../hooks/useApi'
import { activeResume, deleteResume, getResumes } from '../services/api'
import { errorMessage } from '../utils/validation'

const headCell = 'px-4 py-3.5 text-xs font-bold tracking-[0.08em] text-muted uppercase'

export default function DocumentsPage() {
  const { session } = useAuth()
  const [previewId, setPreviewId] = useState<string | null>(null)
  const { data, setData, error, retry, loading } = useApi(getResumes)
  const [deleting, setDeleting] = useState<string | null>(null)
  const [failure, setFailure] = useState<string | null>(null)
  const activeId = data ? activeResume(data)?.resume_id : undefined

  async function remove(id: string, filename: string) {
    if (deleting) return
    if (!window.confirm(`Permanently delete ${filename} and its associated analyses?`)) return

    setDeleting(id)
    setFailure(null)
    setPreviewId((current) => current === id ? null : current)
    try {
      await deleteResume(id)
      setData((current) => current && { ...current, items: current.items.filter((item) => item.resume_id !== id) })
    } catch (reason) {
      setFailure(errorMessage(reason, 'Could not delete this resume. Please try again.'))
    } finally {
      setDeleting(null)
    }
  }

  return (
    <Page
      eyebrow="Your backpack"
      title="Documents"
      description={data && data.items.length > 0
        ? `${data.items.length} ${data.items.length === 1 ? 'resume' : 'resumes'}`
        : undefined}
      actions={<Link to="/upload" className={button.primary}><Upload size={18} aria-hidden /> Upload resume</Link>}
    >
      {loading && <CardListSkeleton label="Loading documents…" actions />}
      {error && <ErrorMessage message={error} onRetry={retry} />}
      {failure && <ErrorMessage message={failure} />}
      {data?.items.length === 0 && (
        <div className="flex flex-col items-center gap-3 rounded-3xl border-2 border-dashed border-line-strong bg-white p-12 text-center">
          <span aria-hidden="true" className="flex size-16 -rotate-8 items-center justify-center rounded-[18px] bg-mist text-navy">
            <FileText size={30} />
          </span>
          <p className="font-display text-[22px] font-extrabold">No resumes uploaded yet.</p>
          <p className="text-[15px] text-muted">Upload a PDF to get match scores and open it in the AI editor.</p>
          <Link to="/upload" className={button.primary}>Upload your first resume</Link>
        </div>
      )}
      {!!data?.items.length && (
        <section aria-labelledby="files-title" className="rounded-3xl border border-line bg-white px-2 pt-2 pb-3">
          <h2 id="files-title" className="sr-only">Resumes</h2>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[640px] border-collapse text-sm">
              <thead>
                <tr className="text-left">
                  <th scope="col" className={headCell}>Name</th>
                  <th scope="col" className={headCell}>Uploaded</th>
                  <th scope="col" className={`${headCell} text-right`}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((resume) => {
                  const name = resume.filename || 'Resume'
                  const busy = deleting === resume.resume_id
                  const previewing = previewId === resume.resume_id
                  return (
                    <Fragment key={resume.resume_id}>
                      <tr className="border-t border-line-soft">
                        <td className="px-4 py-3.5">
                          <span className="flex items-center gap-3">
                            <span aria-hidden="true" className="flex size-10 shrink-0 items-center justify-center rounded-[10px] bg-mist text-navy">
                              <FileText size={20} />
                            </span>
                            <span className="flex min-w-0 flex-col gap-0.5">
                              <span className="font-bold break-all text-navy">{name}</span>
                              {resume.resume_id === activeId && (
                                <span className="inline-flex items-center gap-1 text-xs font-bold text-peach-ink">
                                  <Star size={12} fill="#ff7900" aria-hidden />Used for match scores
                                </span>
                              )}
                            </span>
                          </span>
                        </td>
                        <td className="px-4 py-3.5 whitespace-nowrap text-ink-2">
                          {new Date(resume.created_at).toLocaleDateString(undefined, { dateStyle: 'medium' })}
                        </td>
                        <td className="px-4 py-3.5">
                          <span className="flex flex-wrap justify-end gap-1.5">
                            <Link to={`/documents/${encodeURIComponent(resume.resume_id)}/edit`}
                              aria-label={`Edit ${name} with AI`}
                              aria-disabled={busy}
                              className={button.soft}>
                              <SquarePen size={16} aria-hidden /> Edit with AI
                            </Link>
                            <button type="button" aria-expanded={previewing} disabled={busy}
                              onClick={() => setPreviewId(previewing ? null : resume.resume_id)}
                              aria-label={previewing ? `Close preview of ${name}` : `Preview ${name}`}
                              title={previewing ? 'Close preview' : 'Preview PDF'}
                              className={`${button.icon} ${previewing ? 'border-navy bg-mist text-navy' : ''}`}>
                              <Eye size={16} aria-hidden />
                            </button>
                            <button type="button" disabled={deleting !== null}
                              onClick={() => void remove(resume.resume_id, resume.filename || 'this resume')}
                              aria-label={`Delete ${name}`}
                              title={busy ? 'Deleting…' : 'Delete'}
                              className={`${button.icon} hover:border-red-200 hover:bg-red-50 hover:text-red-700`}>
                              <Trash2 size={16} aria-hidden />
                            </button>
                          </span>
                        </td>
                      </tr>
                      {session && previewing && (
                        <tr>
                          <td colSpan={3} className="px-4 pb-4">
                            <ResumePdfPreview key={`${session.user.id}/${resume.resume_id}`} userId={session.user.id}
                              resumeId={resume.resume_id} filename={resume.filename || 'resume.pdf'} />
                          </td>
                        </tr>
                      )}
                    </Fragment>
                  )
                })}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </Page>
  )
}
