import { useEffect, useState } from 'react'
import { PdfSkeleton } from './Skeleton'
import { loadResumePdf } from '../services/resumeStorage'

export default function ResumePdfPreview({ userId, resumeId, filename }: {
  userId: string
  resumeId: string
  filename: string
}) {
  const [url, setUrl] = useState<string | null>(null)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    let active = true
    let objectUrl: string | undefined
    void loadResumePdf(userId, resumeId).then(
      (pdf) => {
        if (!active) return
        objectUrl = URL.createObjectURL(pdf)
        setUrl(objectUrl)
      },
      () => { if (active) setFailed(true) },
    )
    return () => {
      active = false
      if (objectUrl) URL.revokeObjectURL(objectUrl)
    }
  }, [userId, resumeId])

  if (failed) return (
    <p role="alert" className="text-sm text-gray-700">
      Couldn’t open the original PDF. If this resume was uploaded before PDF storage was enabled, upload it again.
    </p>
  )
  if (!url) return <PdfSkeleton label="Loading PDF preview…" className="h-[70vh] rounded-md border border-gray-200" />

  return (
    <div className="space-y-2">
      <iframe title={`PDF preview of ${filename}`} src={url} className="h-[70vh] w-full rounded-md border border-gray-200" />
      <a href={url} download={filename} className="text-sm underline">Download original PDF</a>
    </div>
  )
}
