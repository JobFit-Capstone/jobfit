import { Download, Eye, FileText, SquarePen, Trash2, Upload } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import ResumePdfPreview from '../components/ResumePdfPreview'
import { useAuth } from '../context/AuthContext'
import { ErrorMessage, LoadingMessage } from '../components/StatusMessage'
import { useApi } from '../hooks/useApi'
import { deleteResume, downloadResumeJsonl, getResumes } from '../services/api'
import { clearLastResume, loadLastResume } from '../services/lastResume'
import { removeResumePdf } from '../services/resumeStorage'
import { errorMessage } from '../utils/validation'

export default function DocumentsPage() {
  const { session } = useAuth()
  const [previewId, setPreviewId] = useState<string | null>(null)
  const { data, setData, error, retry, loading } = useApi(getResumes)
  const [downloading, setDownloading] = useState<string | null>(null)
  const [deleting, setDeleting] = useState<string | null>(null)
  const [failure, setFailure] = useState<string | null>(null)

  async function download(id: string) {
    setDownloading(id)
    setFailure(null)
    try {
      await downloadResumeJsonl(id)
    } catch (reason) {
      setFailure(errorMessage(reason, 'Could not download this resume.'))
    } finally {
      setDownloading(null)
    }
  }

  async function remove(id: string, filename: string) {
    const userId = session?.user.id
    if (!userId || deleting) return
    if (!window.confirm(`Permanently delete ${filename} and its associated analyses?`)) return

    setDeleting(id)
    setFailure(null)
    setPreviewId((current) => current === id ? null : current)
    try {
      // Keep the document available for retry if Storage rejects the deletion.
      await removeResumePdf(userId, id)
      await deleteResume(id)
      if (loadLastResume(userId)?.id === id) clearLastResume(userId)
      setData((current) => current && { items: current.items.filter((item) => item.resume_id !== id) })
    } catch (reason) {
      setFailure(errorMessage(reason, 'Could not delete this resume. Please try again.'))
    } finally {
      setDeleting(null)
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="flex items-center gap-2 text-2xl font-semibold"><FileText aria-hidden /> Documents</h1>
        <Link to="/upload" className="inline-flex items-center gap-2 rounded-md bg-gray-900 px-4 py-2 text-white">
          <Upload size={16} aria-hidden /> Upload resume
        </Link>
      </div>
      {loading && <LoadingMessage label="Loading documents…" />}
      {error && <ErrorMessage message={error} onRetry={retry} />}
      {failure && <ErrorMessage message={failure} />}
      {data?.items.length === 0 && <p>No resumes uploaded yet.</p>}
      {data?.items.map((resume) => (
        <article key={resume.resume_id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-gray-200 bg-white p-4">
          <div>
            <h2 className="font-semibold">{resume.filename || 'Resume'}</h2>
            <p className="text-sm text-gray-600">{new Date(resume.created_at).toLocaleDateString()}</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link to={`/documents/${encodeURIComponent(resume.resume_id)}/edit`}
              aria-label={`Edit ${resume.filename || 'resume'} with AI`}
              aria-disabled={deleting === resume.resume_id}
              className={`inline-flex items-center gap-2 rounded-md bg-gray-900 px-3 py-2 text-sm text-white hover:bg-gray-700 ${deleting === resume.resume_id ? 'pointer-events-none opacity-60' : ''}`}>
              <SquarePen size={16} aria-hidden /> Edit
            </Link>
            <button type="button" aria-expanded={previewId === resume.resume_id} disabled={deleting === resume.resume_id}
              onClick={() => setPreviewId(previewId === resume.resume_id ? null : resume.resume_id)}
              className="inline-flex items-center gap-2 rounded-md border border-gray-300 px-3 py-2 text-sm hover:bg-gray-100">
              <Eye size={16} aria-hidden /> {previewId === resume.resume_id ? 'Close preview' : 'Preview PDF'}
            </button>
            <button type="button" disabled={downloading !== null || deleting === resume.resume_id} onClick={() => void download(resume.resume_id)}
              className="inline-flex items-center gap-2 rounded-md border border-gray-300 px-3 py-2 text-sm hover:bg-gray-100 disabled:opacity-60">
              <Download size={16} aria-hidden /> {downloading === resume.resume_id ? 'Downloading…' : 'Download JSONL'}
            </button>
            <button type="button" disabled={deleting !== null || downloading === resume.resume_id}
              onClick={() => void remove(resume.resume_id, resume.filename || 'this resume')}
              aria-label={`Delete ${resume.filename || 'resume'}`}
              className="inline-flex items-center gap-2 rounded-md border border-red-200 px-3 py-2 text-sm text-red-700 hover:bg-red-50 disabled:opacity-60">
              <Trash2 size={16} aria-hidden /> {deleting === resume.resume_id ? 'Deleting…' : 'Delete'}
            </button>
          </div>
          {session && previewId === resume.resume_id && (
            <div className="w-full">
              <ResumePdfPreview key={`${session.user.id}/${resume.resume_id}`} userId={session.user.id}
                resumeId={resume.resume_id} filename={resume.filename || 'resume.pdf'} />
            </div>
          )}
        </article>
      ))}
    </div>
  )
}
