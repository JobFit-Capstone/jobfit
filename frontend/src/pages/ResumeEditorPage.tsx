import { ArrowLeft, CheckCheck, Download, Eye, FileText, Loader2, Save } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import EditorChat from '../components/editor/EditorChat'
import ResumePreview from '../components/editor/ResumePreview'
import { ErrorMessage, LoadingMessage } from '../components/StatusMessage'
import { useAuth } from '../context/AuthContext'
import { useSavedJobs } from '../context/SavedJobsContext'
import { useApi } from '../hooks/useApi'
import { useResumeEditor } from '../hooks/useResumeEditor'
import { useSlowRequest } from '../hooks/useSlowRequest'
import { openResumeEditor, renderResumePdf } from '../services/api'
import { loadResumePdf } from '../services/resumeStorage'
import type { EditorDocumentResponse, ResumeBlock } from '../types/editor'
import { highlightOf, markAllReviewed } from '../utils/resumeDocument'
import { errorMessage } from '../utils/validation'

export default function ResumeEditorPage() {
  const { id } = useParams()
  const { session } = useAuth()
  const userId = session?.user.id
  if (!id || !userId) return <LoadingMessage />
  return <EditorLoader key={`${userId}/${id}`} resumeId={id} userId={userId} />
}

function EditorLoader({ resumeId, userId }: { resumeId: string; userId: string }) {
  const load = useCallback(async () => {
    // Older resumes may have no stored PDF; the backend then uses the saved text.
    const pdf = await loadResumePdf(userId, resumeId).catch(() => null)
    return openResumeEditor(resumeId, pdf)
  }, [resumeId, userId])
  const { data, error, retry } = useApi(load)
  const slow = useSlowRequest(!data && !error)

  if (error) {
    return (
      <div className="space-y-4">
        <ErrorMessage message={error} onRetry={retry} />
        <Link to="/documents" className="text-sm underline">Back to documents</Link>
      </div>
    )
  }
  if (!data) return <LoadingMessage label="Preparing your resume…" slow={slow} />
  return <ResumeEditor resumeId={resumeId} userId={userId} opened={data} />
}

// Renders the actual PDF for the "PDF" view, refreshing shortly after edits.
function usePdfPreview(resumeId: string, blocks: ResumeBlock[], active: boolean) {
  const [state, setState] = useState<{ url: string | null; error: string | null }>({ url: null, error: null })
  const urlRef = useRef<string | null>(null)

  useEffect(() => () => { if (urlRef.current) URL.revokeObjectURL(urlRef.current) }, [])

  useEffect(() => {
    if (!active) return
    let cancelled = false
    const timer = window.setTimeout(() => {
      renderResumePdf(resumeId, { blocks }).then(
        (pdf) => {
          if (cancelled) return
          const previous = urlRef.current
          urlRef.current = URL.createObjectURL(pdf)
          setState({ url: urlRef.current, error: null })
          // Give the frame a moment to switch before releasing the old file.
          if (previous) window.setTimeout(() => URL.revokeObjectURL(previous), 1000)
        },
        (reason: unknown) => { if (!cancelled) setState((current) => ({ ...current, error: errorMessage(reason) })) },
      )
    }, 500)
    return () => {
      cancelled = true
      window.clearTimeout(timer)
    }
  }, [resumeId, blocks, active])

  return state
}

function ResumeEditor({ resumeId, userId, opened }: { resumeId: string; userId: string; opened: EditorDocumentResponse }) {
  const editor = useResumeEditor({ resumeId, userId, opened })
  const { jobs: savedJobs } = useSavedJobs()
  const [view, setView] = useState<'preview' | 'pdf'>('preview')
  const [showChanges, setShowChanges] = useState(true)
  const [focus, setFocus] = useState<{ blockId: string; at: number } | null>(null)
  const [downloading, setDownloading] = useState(false)
  const [downloadError, setDownloadError] = useState<string | null>(null)
  const pdf = usePdfPreview(resumeId, editor.tracked.blocks, view === 'pdf')
  const { tracked, setTracked } = editor

  const pending = tracked.removed.length
    + tracked.blocks.filter((block) => highlightOf(tracked, block.id) !== null).length

  async function download() {
    setDownloading(true)
    setDownloadError(null)
    try {
      const blob = await renderResumePdf(resumeId, { blocks: tracked.blocks })
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `${editor.defaultFilename()}.pdf`
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (reason) {
      setDownloadError(errorMessage(reason, 'Could not create the PDF.'))
    } finally {
      setDownloading(false)
    }
  }

  function focusBlock(blockId: string) {
    setView('preview')
    setShowChanges(true)
    setFocus({ blockId, at: Date.now() })
  }

  const toolbarButton =
    'inline-flex items-center gap-1.5 rounded-md border border-gray-300 bg-white px-3 py-1.5 text-sm hover:bg-gray-100 disabled:opacity-50'

  return (
    <div className="flex flex-col gap-3 lg:h-[calc(100dvh-6.5rem)]">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <Link to="/documents" className="inline-flex items-center gap-1 text-sm text-gray-600 hover:text-gray-900">
          <ArrowLeft size={16} aria-hidden /> Documents
        </Link>
        <div className="min-w-0 flex-1">
          <h1 className="truncate text-lg font-semibold" title={opened.filename ?? undefined}>
            Improve {opened.filename || 'resume'}
          </h1>
          <p className="text-xs text-gray-500" role="status">
            {editor.saving ? 'Saving…' : editor.dirty ? 'Unsaved changes' : 'No unsaved changes'}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div role="group" aria-label="View" className="inline-flex rounded-md border border-gray-300 bg-white p-0.5 text-sm">
            {(['preview', 'pdf'] as const).map((option) => (
              <button key={option} type="button" aria-pressed={view === option} onClick={() => setView(option)}
                className={`inline-flex items-center gap-1 rounded px-2.5 py-1 ${view === option ? 'bg-gray-900 text-white' : 'hover:bg-gray-100'}`}>
                {option === 'preview' ? <><Eye size={14} aria-hidden /> Changes</> : <><FileText size={14} aria-hidden /> PDF</>}
              </button>
            ))}
          </div>
          {view === 'preview' && (
            <label className="inline-flex items-center gap-1.5 text-sm">
              <input type="checkbox" checked={showChanges} onChange={(event) => setShowChanges(event.target.checked)} />
              Highlight changes
            </label>
          )}
          {view === 'preview' && showChanges && pending > 0 && (
            <button type="button" className={toolbarButton} disabled={editor.streaming}
              onClick={() => setTracked(markAllReviewed)}>
              <CheckCheck size={16} aria-hidden /> Mark all reviewed ({pending})
            </button>
          )}
          <button type="button" className={toolbarButton} disabled={downloading} onClick={() => void download()}>
            {downloading ? <Loader2 size={16} className="animate-spin" aria-hidden /> : <Download size={16} aria-hidden />} Download
          </button>
          <button type="button" disabled={editor.saving || editor.streaming} onClick={() => void editor.save()}
            className="inline-flex items-center gap-1.5 rounded-md bg-gray-900 px-3 py-1.5 text-sm text-white hover:bg-gray-700 disabled:opacity-50">
            <Save size={16} aria-hidden /> Save resume
          </button>
        </div>
      </div>
      {downloadError && <ErrorMessage message={downloadError} />}

      <div className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-xl border border-gray-200 bg-white lg:flex-row">
        <section aria-label="Resume preview" className="h-[70vh] min-h-0 lg:h-auto lg:flex-1">
          {view === 'preview' ? (
            <ResumePreview
              tracked={tracked}
              onChange={setTracked}
              showChanges={showChanges}
              readOnly={editor.streaming}
              lastEdit={editor.lastEdit}
              follow={editor.streaming}
              focus={focus}
            />
          ) : pdf.error ? (
            <div className="p-4"><ErrorMessage message={pdf.error} /></div>
          ) : pdf.url ? (
            <iframe title="PDF preview of the edited resume" src={pdf.url} className="h-full w-full" />
          ) : (
            <LoadingMessage label="Rendering PDF…" />
          )}
        </section>
        <section aria-label="AI editor chat"
          className="flex h-[70vh] min-h-0 flex-col border-t border-gray-200 bg-gray-50 lg:h-auto lg:w-[400px] lg:border-l lg:border-t-0">
          <EditorChat
            messages={editor.messages}
            aiEnabled={opened.ai_enabled}
            streaming={editor.streaming}
            saving={editor.saving}
            savedJobs={savedJobs}
            targetJobs={editor.targetJobs}
            maxTargetJobs={editor.maxTargetJobs}
            undoableTurnId={editor.undoableTurnId}
            onSend={(text) => void editor.send(text)}
            onStop={editor.stop}
            onAddJob={editor.addTargetJob}
            onRemoveJob={editor.removeTargetJob}
            onUndo={editor.undoTurn}
            onFocusBlock={focusBlock}
          />
        </section>
      </div>
    </div>
  )
}
