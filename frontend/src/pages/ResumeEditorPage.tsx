import {
  CheckCheck, Download, Eye, FileText, Loader2, PanelRightClose, Pencil, Save, Sparkles,
} from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import EditorChat from '../components/editor/EditorChat'
import { headerActions, headerBand, headerInner, headerRow, pageTitle } from '../components/PageHeader'
import ResumePreview from '../components/editor/ResumePreview'
import { EditorSkeleton, PdfSkeleton } from '../components/Skeleton'
import { ErrorMessage } from '../components/StatusMessage'
import { useAuth } from '../context/AuthContext'
import { useSavedJobs } from '../context/useSavedJobs'
import { useApi } from '../hooks/useApi'
import { MAX_FILENAME_LENGTH, useResumeEditor } from '../hooks/useResumeEditor'
import { useSlowRequest } from '../hooks/useSlowRequest'
import { button, eyebrow, sectionTitle } from '../components/ui'
import { getAnalysisDetail, getJob, openResumeEditor, renderResumePdf } from '../services/api'
import { editorHandoff } from '../utils/analysisPresentation'
import { loadResumePdf } from '../services/resumeStorage'
import type { JobOut } from '../types/api'
import type { EditorDocumentResponse, ResumeBlock } from '../types/editor'
import { highlightOf, markAllReviewed } from '../utils/resumeDocument'
import { errorMessage } from '../utils/validation'

export default function ResumeEditorPage() {
  const { id } = useParams()
  const [params] = useSearchParams()
  const jobId = params.get('job')
  const analysisId = params.get('analysis')
  const actionId = params.get('action')
  const { session } = useAuth()
  const userId = session?.user.id
  if (!id || !userId) return <EditorSkeleton label="Loading…" />
  return <EditorLoader key={`${userId}/${id}/${jobId ?? ''}/${analysisId ?? ''}/${actionId ?? ''}`} resumeId={id} userId={userId} jobId={jobId} analysisId={analysisId} actionId={actionId} />
}

function EditorLoader({ resumeId, userId, jobId, analysisId, actionId }: {
  resumeId: string; userId: string; jobId: string | null; analysisId: string | null; actionId: string | null
}) {
  const load = useCallback(async () => {
    const handoff = analysisId && actionId
      ? editorHandoff(await getAnalysisDetail(analysisId), resumeId, actionId) : null
    const targetJob = handoff?.targetJob ?? (jobId ? await getJob(jobId) : undefined)
    // Older resumes may have no stored PDF; the backend then uses the saved text.
    const pdf = await loadResumePdf(userId, resumeId).catch(() => null)
    const opened = await openResumeEditor(resumeId, pdf)
    return { opened, targetJob, initialPrompt: handoff?.initialPrompt }
  }, [jobId, resumeId, userId, analysisId, actionId])
  const { data, error, retry } = useApi(load)
  const slow = useSlowRequest(!data && !error)

  if (error) {
    return (
      <div className="space-y-4 p-4 sm:p-6">
        <ErrorMessage message={error} onRetry={retry} />
        {(jobId || analysisId) && <Link to={`/documents/${resumeId}/edit`} className="block text-sm font-bold underline">Open editor without a suggestion</Link>}
        <Link to="/documents" className="text-sm font-bold underline">Back to documents</Link>
      </div>
    )
  }
  if (!data) return <EditorSkeleton label="Preparing your resume…" slow={slow} />
  return <ResumeEditor resumeId={resumeId} opened={data.opened} targetJob={data.targetJob} initialPrompt={data.initialPrompt} />
}

// Renders the actual PDF for the "PDF" view, refreshing shortly after edits.
function usePdfPreview(resumeId: string, blocks: ResumeBlock[], active: boolean, singlePage: boolean) {
  const [state, setState] = useState<{ url: string | null; error: string | null }>({ url: null, error: null })
  const urlRef = useRef<string | null>(null)

  useEffect(() => () => { if (urlRef.current) URL.revokeObjectURL(urlRef.current) }, [])

  useEffect(() => {
    if (!active) return
    let cancelled = false
    const timer = window.setTimeout(() => {
      renderResumePdf(resumeId, { blocks }, singlePage).then(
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
  }, [resumeId, blocks, active, singlePage])

  return state
}

const CHAT_OPEN_KEY = 'jobfit:editorChatOpen'

// Remembers whether the chat sidebar was collapsed. Storage can be unavailable.
function useChatOpen(startOpen: boolean) {
  const [open, setOpen] = useState(() => {
    if (startOpen) return true
    try {
      return localStorage.getItem(CHAT_OPEN_KEY) !== 'false'
    } catch {
      return true
    }
  })
  function update(next: boolean) {
    setOpen(next)
    try {
      localStorage.setItem(CHAT_OPEN_KEY, String(next))
    } catch {
      // Ignore; the choice just won't be remembered.
    }
  }
  return [open, update] as const
}

function ResumeEditor({ resumeId, opened, targetJob, initialPrompt }: {
  resumeId: string; opened: EditorDocumentResponse; targetJob?: JobOut; initialPrompt?: string
}) {
  const [singlePage, setSinglePage] = useState(opened.source_page_count === 1)
  const editor = useResumeEditor({ resumeId, opened, targetJob, singlePage })
  const { jobs: savedJobs } = useSavedJobs()
  const [chatOpen, setChatOpen] = useChatOpen(Boolean(targetJob || initialPrompt))
  const [view, setView] = useState<'preview' | 'pdf'>('preview')
  const [showChanges, setShowChanges] = useState(true)
  const [focus, setFocus] = useState<{ blockId: string; at: number } | null>(null)
  const [downloading, setDownloading] = useState(false)
  const [downloadError, setDownloadError] = useState<string | null>(null)
  const pdf = usePdfPreview(resumeId, editor.tracked.blocks, view === 'pdf', singlePage)
  const { tracked, setTracked } = editor
  const exportError = downloadError ?? (!chatOpen ? editor.saveError : null)

  const pending = tracked.removed.length
    + tracked.blocks.filter((block) => highlightOf(tracked, block.id) !== null).length

  async function download() {
    setDownloading(true)
    setDownloadError(null)
    try {
      const blob = await renderResumePdf(resumeId, { blocks: tracked.blocks }, singlePage)
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = editor.pdfName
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

  // The page header sits above a grid of the resume and the chat column, whose
  // width animates between open and closed on large screens.
  return (
    <div className="flex flex-col lg:h-full">
      <header className={`${headerBand} shrink-0`}>
        <div className={headerInner}>
          <div className={headerRow}>
            <div className="min-w-0 space-y-1.5">
              <p className={eyebrow}>AI resume editor</p>
              <h1 className="sr-only">Improve {opened.filename || 'resume'}</h1>
              <FilenameField value={editor.filename} disabled={editor.saving}
                onChange={editor.setFilename} onCommit={editor.commitFilename} />
            </div>
            <div className={headerActions}>
              <p className="w-full text-sm text-muted" role="status">
                Copy of {opened.filename || 'your resume'} · {editor.saving ? 'Saving…' : editor.dirty ? 'Unsaved changes' : 'No unsaved changes'}
              </p>
              <div role="group" aria-label="View" className="inline-flex rounded-full bg-chip p-1 text-sm">
                {(['preview', 'pdf'] as const).map((option) => (
                  <button key={option} type="button" aria-pressed={view === option} onClick={() => setView(option)}
                    className={`inline-flex min-h-9 items-center gap-1 rounded-full px-3.5 font-bold ${view === option ? 'bg-navy text-white' : 'text-ink-2 hover:text-navy'}`}>
                    {option === 'preview' ? <><Eye size={14} aria-hidden /> Changes</> : <><FileText size={14} aria-hidden /> PDF</>}
                  </button>
                ))}
              </div>
              <label className="inline-flex items-center gap-1.5 text-sm font-semibold text-ink-2">
                <input type="checkbox" checked={singlePage} disabled={editor.streaming || editor.saving || downloading}
                  onChange={(event) => setSinglePage(event.target.checked)} />
                Fit to one page
              </label>
              {view === 'preview' && (
                <label className="inline-flex items-center gap-1.5 text-sm font-semibold text-ink-2">
                  <input type="checkbox" checked={showChanges} onChange={(event) => setShowChanges(event.target.checked)} />
                  Highlight changes
                </label>
              )}
              {view === 'preview' && showChanges && pending > 0 && (
                <button type="button" className={button.secondary} disabled={editor.streaming}
                  onClick={() => setTracked(markAllReviewed)}>
                  <CheckCheck size={16} aria-hidden /> Mark all reviewed ({pending})
                </button>
              )}
              <button type="button" className={button.secondary} disabled={downloading} onClick={() => void download()}>
                {downloading ? <Loader2 size={16} className="animate-spin" aria-hidden /> : <Download size={16} aria-hidden />} Download
              </button>
              <button type="button" disabled={editor.saving || editor.streaming} onClick={() => void editor.save()}
                className={button.primary}>
                <Save size={16} aria-hidden /> Save resume
              </button>
              {!chatOpen && (
                <button type="button" onClick={() => setChatOpen(true)} aria-expanded={false} aria-controls="editor-chat"
                  aria-label={editor.streaming ? 'Open the AI editor (working)' : 'Open the AI editor'} title="Open the AI editor"
                  className="relative flex size-11 items-center justify-center rounded-full bg-orange text-navy hover:bg-orange-light">
                  <Sparkles size={18} aria-hidden />
                  {editor.streaming && (
                    <span className="absolute -right-1 -top-1 flex h-3 w-3" aria-hidden>
                      <span className="absolute h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75" />
                      <span className="relative h-3 w-3 rounded-full border-2 border-white bg-emerald-500" />
                    </span>
                  )}
                </button>
              )}
            </div>
          </div>
        </div>
      </header>

      <div className={`grid min-h-0 flex-1 grid-cols-1 lg:grid-rows-[minmax(0,1fr)] lg:transition-[grid-template-columns] lg:duration-300 lg:ease-in-out motion-reduce:transition-none ${
        chatOpen ? 'lg:grid-cols-[minmax(0,1fr)_460px] xl:grid-cols-[minmax(0,1fr)_520px]' : 'lg:grid-cols-[minmax(0,1fr)_0px]'}`}>
        <section aria-label="Resume preview" className="relative h-[75vh] min-h-0 lg:h-auto">
          {exportError && <div className="absolute inset-x-4 top-3 z-10"><ErrorMessage message={exportError} /></div>}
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
            <PdfSkeleton label="Rendering PDF…" className="h-full" />
          )}
        </section>

        {/* Its contents keep their width and are clipped as the column narrows, so
            the chat slides out to the right. It stays mounted while closed, so a
            draft message survives. */}
        <aside id="editor-chat" aria-label="AI editor chat" inert={!chatOpen}
          className={`flex min-h-0 min-w-0 flex-col overflow-hidden transition-opacity duration-300 motion-reduce:transition-none ${
            chatOpen ? 'opacity-100' : 'pointer-events-none opacity-0 max-lg:hidden'}`}>
          <div className="flex shrink-0 items-center justify-between gap-3 border-y border-line bg-white px-5 py-4 lg:w-[460px] lg:border-t-0 lg:border-l xl:w-[520px]">
            <h2 className={`flex items-center gap-3.5 ${sectionTitle}`}>
              <span aria-hidden className="flex size-11 -rotate-6 items-center justify-center rounded-xl bg-sky text-sky-ink"><Sparkles size={20} /></span>
              AI editor
            </h2>
            <button type="button" onClick={() => setChatOpen(false)} aria-expanded aria-controls="editor-chat"
              aria-label="Collapse the AI editor" title="Collapse the AI editor"
              className={button.icon}>
              <PanelRightClose size={18} aria-hidden />
            </button>
          </div>
          <div className="flex h-[80vh] min-h-0 flex-col border-line bg-surface lg:h-auto lg:flex-1 lg:w-[460px] lg:border-l xl:w-[520px]">
            <EditorChat
              initialPrompt={initialPrompt}
              messages={editor.messages}
              aiEnabled={opened.ai_enabled}
              streaming={editor.streaming}
              saving={editor.saving}
              savedJobs={savedJobs}
              targetJobs={editor.targetJobs}
              maxTargetJobs={editor.maxTargetJobs}
              undoableTurnId={editor.undoableTurnId}
              pendingQuestionsId={editor.pendingQuestionsId}
              onSend={(text) => void editor.send(text)}
              onAnswer={(turnId, answers) => void editor.answer(turnId, answers)}
              onStop={editor.stop}
              onAddJob={editor.addTargetJob}
              onRemoveJob={editor.removeTargetJob}
              onUndo={editor.undoTurn}
              onFocusBlock={focusBlock}
            />
          </div>
        </aside>
      </div>
    </div>
  )
}

// The save name, edited in place. The field sizes itself to its text.
function FilenameField({ value, disabled, onChange, onCommit }: {
  value: string
  disabled: boolean
  onChange: (value: string) => void
  onCommit: () => void
}) {
  const text = pageTitle
  // -my-px cancels the field's 1px border, so the header is as tall as other pages'.
  return (
    <div className="-my-px flex min-w-0 items-center">
      <label htmlFor="resume-filename" className="sr-only">File name</label>
      <span className="inline-grid min-w-0 max-w-full">
        <span aria-hidden className={`invisible col-start-1 row-start-1 overflow-hidden whitespace-pre border border-transparent pl-1.5 pr-0.5 ${text}`}>
          {value || ' '}
        </span>
        <input id="resume-filename" value={value} disabled={disabled} maxLength={MAX_FILENAME_LENGTH}
          spellCheck={false} placeholder="File name"
          onChange={(event) => onChange(event.target.value)}
          onBlur={onCommit}
          onKeyDown={(event) => { if (event.key === 'Enter') event.currentTarget.blur() }}
          title="Rename the saved file"
          className={`col-start-1 row-start-1 w-full min-w-[4ch] rounded-xl border border-transparent bg-transparent pl-1.5 pr-0.5 ${text} hover:border-line-strong focus:border-navy focus:bg-white focus:outline-none`} />
      </span>
      <span className={`${text} text-gray-400`}>.pdf</span>
      <Pencil size={22} className="ml-2 shrink-0 text-gray-400" aria-hidden />
    </div>
  )
}
