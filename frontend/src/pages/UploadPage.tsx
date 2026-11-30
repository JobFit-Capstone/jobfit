import { FileText, Upload } from 'lucide-react'
import { useRef, useState, type ChangeEvent, type DragEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import Page from '../components/PageHeader'
import ResumeSummary from '../components/ResumeSummary'
import { button } from '../components/ui'
import { ErrorMessage, SLOW_SERVER_MESSAGE } from '../components/StatusMessage'
import { useSlowRequest } from '../hooks/useSlowRequest'
import { useAuth } from '../context/AuthContext'
import { uploadResume } from '../services/api'
import { pdfRejectionReason } from '../services/pdfUpload'
import { storeResumePdf } from '../services/resumeStorage'
import type { ResumeUploadResponse } from '../types/api'
import { errorMessage } from '../utils/validation'

type Status = 'idle' | 'selected' | 'uploading' | 'success' | 'error'

function formatSize(bytes: number): string {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MiB`
}

export default function UploadPage() {
  const { session } = useAuth()
  const [params] = useSearchParams()
  const jobId = params.get('job')
  const inputRef = useRef<HTMLInputElement>(null)
  const selectionVersion = useRef(0)
  const [status, setStatus] = useState<Status>('idle')
  const [file, setFile] = useState<File | null>(null)
  const [rejection, setRejection] = useState<string | null>(null)
  const [dragging, setDragging] = useState(false)
  const [progress, setProgress] = useState(0)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [result, setResult] = useState<ResumeUploadResponse | null>(null)
  const [storingPdf, setStoringPdf] = useState(false)
  const [pdfError, setPdfError] = useState(false)
  const slow = useSlowRequest(status === 'uploading')

  async function selectFiles(files: FileList | null) {
    const version = ++selectionVersion.current
    if (!files || files.length === 0) return
    if (files.length > 1) {
      setRejection('Drop one file at a time.')
      return
    }
    const file = files[0]
    const reason = await pdfRejectionReason(file)
    if (version !== selectionVersion.current) return
    if (reason) {
      setRejection(reason)
      return
    }
    setRejection(null)
    setFile(file)
    setStatus('selected')
  }

  function reset() {
    selectionVersion.current += 1
    setPdfError(false)
    setFile(null)
    setResult(null)
    setRejection(null)
    setUploadError(null)
    setProgress(0)
    setStatus('idle')
    if (inputRef.current) inputRef.current.value = ''
  }

  async function upload() {
    if (!file || !session) return
    setStatus('uploading')
    setProgress(0)
    setUploadError(null)
    try {
      const resume = await uploadResume(file, setProgress)
      setResult(resume)
      setStatus('success')
      await savePdf(resume.resume_id, file)
    } catch (error) {
      setUploadError(errorMessage(error, 'Upload failed. Please try again.'))
      setStatus('error')
    }
  }

  async function savePdf(resumeId: string, pdf: File) {
    setStoringPdf(true)
    setPdfError(false)
    try {
      await storeResumePdf(resumeId, pdf)
    } catch {
      setPdfError(true)
    } finally {
      setStoringPdf(false)
    }
  }

  function handleDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault()
    setDragging(false)
    void selectFiles(event.dataTransfer.files)
  }

  function handleInputChange(event: ChangeEvent<HTMLInputElement>) {
    void selectFiles(event.target.files)
    event.target.value = ''
  }

  if (status === 'success' && result) {
    return (
      <Page
        eyebrow="Upload complete"
        title="Resume parsed"
        actions={<>
          <button
            type="button"
            onClick={reset}
            disabled={storingPdf}
            className={button.secondary}
          >
            Upload a different resume
          </button>
          <Link
            to={jobId ? `/documents/${result.resume_id}/edit?${new URLSearchParams({ job: jobId })}` : '/jobs'}
            aria-disabled={jobId && storingPdf ? true : undefined}
            onClick={(event) => { if (jobId && storingPdf) event.preventDefault() }}
            className={button.primary}
          >
            {jobId ? 'Tailor resume with AI' : 'Find jobs'}
          </Link>
        </>}
      >
        <p className="flex items-center gap-2 text-base font-bold text-ink-2">
          <FileText size={18} aria-hidden="true" />{result.filename ?? file?.name}
        </p>
        {storingPdf && <p role="status" className="text-sm text-muted">Saving the original PDF…</p>}
        {pdfError && session && file && (
          <ErrorMessage
            message="Your resume was parsed, but the original PDF could not be saved for preview."
            onRetry={() => void savePdf(result.resume_id, file)}
          />
        )}
        {!storingPdf && !pdfError && <Link to="/documents" className={`${button.link} text-sm`}>View PDF in Documents →</Link>}
        <ResumeSummary resume={result} />
      </Page>
    )
  }

  return (
    <Page
      eyebrow="Get started"
      title="Upload your resume"
      bodyClassName="mx-auto max-w-3xl space-y-6"
    >

      {(status === 'idle' || status === 'selected') && (
        <div
          onDragOver={(e) => {
            e.preventDefault()
            setDragging(true)
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={handleDrop}
          className={`flex flex-col items-center justify-center gap-3 rounded-3xl border-2 border-dashed px-6 py-14 text-center motion-safe:transition-colors ${
            dragging ? 'border-navy bg-mist' : 'border-line-strong bg-white'
          }`}
        >
          <span aria-hidden="true" className="flex size-16 -rotate-8 items-center justify-center rounded-[18px] bg-peach text-peach-ink">
            <Upload size={30} />
          </span>
          <p className="font-display text-[22px] font-extrabold">Drag and drop your resume here</p>
          <p className="text-sm text-muted">Upload a PDF that fits within the 5 MiB upload limit.</p>
          <p className="text-sm text-muted">or</p>
          <button
            type="button"
            onClick={() => inputRef.current?.click()}
            className={button.primary}
          >
            Choose file
          </button>
          <input
            ref={inputRef}
            type="file"
            accept="application/pdf,.pdf"
            onChange={handleInputChange}
            className="hidden"
          />
        </div>
      )}

      {rejection && (
        <p role="alert" className="rounded-xl bg-red-50 px-3.5 py-2.5 text-sm text-red-700">
          {rejection}
        </p>
      )}

      {file && status !== 'idle' && (
        <div className="rounded-[22px] border border-line bg-white p-5">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex min-w-0 items-center gap-3">
              <span aria-hidden="true" className="flex size-11 shrink-0 items-center justify-center rounded-xl bg-mist text-navy">
                <FileText size={22} />
              </span>
              <div className="min-w-0">
                <p className="truncate font-bold">{file.name}</p>
                <p className="text-sm text-muted">{formatSize(file.size)}</p>
              </div>
            </div>
            {status === 'selected' && (
              <div className="flex shrink-0 gap-2">
                <button
                  type="button"
                  onClick={reset}
                  className={button.secondary}
                >
                  Remove
                </button>
                <button
                  type="button"
                  onClick={upload}
                  className={button.primary}
                >
                  Upload
                </button>
              </div>
            )}
          </div>

          {status === 'uploading' && (
            <div className="mt-4" role="status">
              <div className="flex justify-between text-sm font-bold text-ink-2">
                <span>{progress < 100 ? 'Uploading…' : 'Analyzing your resume…'}</span>
                <span>{progress}%</span>
              </div>
              <div className="mt-2 h-2.5 overflow-hidden rounded-full bg-line">
                <div className="h-full rounded-full bg-navy motion-safe:transition-all" style={{ width: `${progress}%` }} />
              </div>
              {slow && <p className="mt-3 text-sm text-amber-700">{SLOW_SERVER_MESSAGE}</p>}
            </div>
          )}
        </div>
      )}

      {status === 'error' && uploadError && (
        <div className="space-y-3">
          <ErrorMessage message={uploadError} onRetry={upload} />
          <button type="button" onClick={reset} className="text-sm font-bold text-ink-2 underline">
            Choose a different file
          </button>
        </div>
      )}
    </Page>
  )
}
