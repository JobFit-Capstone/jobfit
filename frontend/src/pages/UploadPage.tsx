import { useRef, useState, type ChangeEvent, type DragEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import ResumeSummary from '../components/ResumeSummary'
import { ErrorMessage, SLOW_SERVER_MESSAGE } from '../components/StatusMessage'
import { useSlowRequest } from '../hooks/useSlowRequest'
import { useAuth } from '../context/AuthContext'
import { downloadResumeJsonl, uploadResume } from '../services/api'
import { storeResumePdf } from '../services/resumeStorage'
import { saveLastResume } from '../services/lastResume'
import type { ResumeUploadResponse } from '../types/api'
import { errorMessage } from '../utils/validation'

const MAX_BYTES = 5 * 1024 * 1024

type Status = 'idle' | 'selected' | 'uploading' | 'success' | 'error'

function formatSize(bytes: number): string {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

function rejectionReason(file: File): string | null {
  const isPdf = file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf')
  if (!isPdf) return `"${file.name}" isn't a PDF. Only PDF files are supported.`
  if (file.size > MAX_BYTES) return `This file is ${formatSize(file.size)}. The limit is 5 MB.`
  if (file.size === 0) return 'This file is empty.'
  return null
}

export default function UploadPage() {
  const { session } = useAuth()
  const [params] = useSearchParams()
  const jobId = params.get('job')
  const inputRef = useRef<HTMLInputElement>(null)
  const [status, setStatus] = useState<Status>('idle')
  const [file, setFile] = useState<File | null>(null)
  const [rejection, setRejection] = useState<string | null>(null)
  const [dragging, setDragging] = useState(false)
  const [progress, setProgress] = useState(0)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [downloading, setDownloading] = useState(false)
  const [downloadError, setDownloadError] = useState<string | null>(null)
  const [result, setResult] = useState<ResumeUploadResponse | null>(null)
  const [storingPdf, setStoringPdf] = useState(false)
  const [pdfError, setPdfError] = useState(false)
  const slow = useSlowRequest(status === 'uploading')

  function selectFiles(files: FileList | null) {
    if (!files || files.length === 0) return
    if (files.length > 1) {
      setRejection('Drop one file at a time.')
      return
    }
    const reason = rejectionReason(files[0])
    if (reason) {
      setRejection(reason)
      return
    }
    setRejection(null)
    setFile(files[0])
    setStatus('selected')
  }

  function reset() {
    setDownloadError(null)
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
    const userId = session?.user.id
    if (!file || !userId) return
    setStatus('uploading')
    setProgress(0)
    setUploadError(null)
    try {
      const resume = await uploadResume(file, setProgress)
      saveLastResume(userId, { id: resume.resume_id, filename: resume.filename ?? file.name })
      setResult(resume)
      setStatus('success')
      await savePdf(userId, resume.resume_id, file)
    } catch (error) {
      setUploadError(errorMessage(error, 'Upload failed. Please try again.'))
      setStatus('error')
    }
  }

  async function savePdf(userId: string, resumeId: string, pdf: File) {
    setStoringPdf(true)
    setPdfError(false)
    try {
      await storeResumePdf(userId, resumeId, pdf)
    } catch {
      setPdfError(true)
    } finally {
      setStoringPdf(false)
    }
  }

  async function downloadJsonl() {
    if (!result) return
    setDownloading(true)
    setDownloadError(null)
    try {
      await downloadResumeJsonl(result.resume_id)
    } catch (error) {
      setDownloadError(errorMessage(error, 'Download failed. Please try again.'))
    } finally {
      setDownloading(false)
    }
  }

  function handleDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault()
    setDragging(false)
    selectFiles(event.dataTransfer.files)
  }

  function handleInputChange(event: ChangeEvent<HTMLInputElement>) {
    selectFiles(event.target.files)
    event.target.value = ''
  }

  if (status === 'success' && result) {
    return (
      <div className="space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="text-2xl font-semibold">Resume parsed</h1>
            <p className="mt-1 text-gray-600">{result.filename ?? file?.name}</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={downloadJsonl}
              disabled={downloading}
              className="rounded-md border border-gray-300 bg-white px-4 py-2 text-sm font-medium hover:bg-gray-100 disabled:opacity-50"
            >
              {downloading ? 'Downloading…' : 'Download parsed resume'}
            </button>
            <button
              type="button"
              onClick={reset}
              disabled={storingPdf}
              className="rounded-md border border-gray-300 bg-white px-4 py-2 text-sm font-medium hover:bg-gray-100"
            >
              Upload a different resume
            </button>
            <Link
              to={jobId ? `/documents/${result.resume_id}/edit?${new URLSearchParams({ job: jobId })}` : '/jobs'}
              aria-disabled={jobId && storingPdf ? true : undefined}
              onClick={(event) => { if (jobId && storingPdf) event.preventDefault() }}
              className="rounded-md bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-800"
            >
              {jobId ? 'Tailor resume with AI' : 'Find jobs'}
            </Link>
          </div>
        </div>
        {downloadError && <ErrorMessage message={downloadError} onRetry={downloadJsonl} />}
        {storingPdf && <p role="status" className="text-sm text-gray-600">Saving the original PDF…</p>}
        {pdfError && session && file && (
          <ErrorMessage
            message="Your resume was parsed, but the original PDF could not be saved for preview."
            onRetry={() => void savePdf(session.user.id, result.resume_id, file)}
          />
        )}
        {!storingPdf && !pdfError && <Link to="/documents" className="text-sm underline">View PDF in Documents</Link>}
        <ResumeSummary resume={result} />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Upload your resume</h1>
        <p className="mt-1 text-gray-600">Upload your resume as a PDF, up to 5 MB.</p>
      </div>

      {(status === 'idle' || status === 'selected') && (
        <div
          onDragOver={(e) => {
            e.preventDefault()
            setDragging(true)
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={handleDrop}
          className={`flex flex-col items-center justify-center gap-3 rounded-xl border-2 border-dashed px-6 py-12 text-center transition-colors ${
            dragging ? 'border-gray-900 bg-gray-100' : 'border-gray-300 bg-white'
          }`}
        >
          <p className="font-medium">Drag and drop your resume here</p>
          <p className="text-sm text-gray-500">or</p>
          <button
            type="button"
            onClick={() => inputRef.current?.click()}
            className="rounded-md border border-gray-300 bg-white px-4 py-2 text-sm font-medium hover:bg-gray-100"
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
        <p role="alert" className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">
          {rejection}
        </p>
      )}

      {file && status !== 'idle' && (
        <div className="rounded-lg border border-gray-200 bg-white p-4">
          <div className="flex items-center justify-between gap-4">
            <div className="min-w-0">
              <p className="truncate font-medium">{file.name}</p>
              <p className="text-sm text-gray-500">{formatSize(file.size)}</p>
            </div>
            {status === 'selected' && (
              <div className="flex shrink-0 gap-2">
                <button
                  type="button"
                  onClick={reset}
                  className="rounded-md border border-gray-300 px-3 py-1.5 text-sm hover:bg-gray-100"
                >
                  Remove
                </button>
                <button
                  type="button"
                  onClick={upload}
                  className="rounded-md bg-gray-900 px-4 py-1.5 text-sm font-medium text-white hover:bg-gray-800"
                >
                  Upload
                </button>
              </div>
            )}
          </div>

          {status === 'uploading' && (
            <div className="mt-4" role="status">
              <div className="flex justify-between text-sm text-gray-600">
                <span>{progress < 100 ? 'Uploading…' : 'Analyzing your resume…'}</span>
                <span>{progress}%</span>
              </div>
              <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-gray-200">
                <div className="h-full rounded-full bg-gray-900 transition-all" style={{ width: `${progress}%` }} />
              </div>
              {slow && <p className="mt-3 text-sm text-amber-700">{SLOW_SERVER_MESSAGE}</p>}
            </div>
          )}
        </div>
      )}

      {status === 'error' && uploadError && (
        <div className="space-y-3">
          <ErrorMessage message={uploadError} onRetry={upload} />
          <button type="button" onClick={reset} className="text-sm text-gray-600 underline">
            Choose a different file
          </button>
        </div>
      )}
    </div>
  )
}
