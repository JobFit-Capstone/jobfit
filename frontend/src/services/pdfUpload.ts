// Matches the backend's complete request-body cap, including multipart headers.
export const MAX_UPLOAD_BODY_BYTES = 5 * 1024 * 1024
const TOO_LARGE = 'This PDF exceeds the 5 MiB upload limit. Choose a slightly smaller file.'

export async function preparePdfUpload(file: Blob, filename: string) {
  if (file.size > MAX_UPLOAD_BODY_BYTES) throw new Error(TOO_LARGE)
  const form = new FormData()
  form.append('file', file.slice(0, file.size, 'application/pdf'), filename)
  const response = new Response(form)
  // Preserve the original boundary's casing; Blob.type can lowercase MIME values.
  const contentType = response.headers.get('Content-Type')!
  const body = await response.blob()
  if (body.size > MAX_UPLOAD_BODY_BYTES) {
    throw new Error(TOO_LARGE)
  }
  return { body, contentType }
}

export async function pdfRejectionReason(file: File): Promise<string | null> {
  if (file.type !== 'application/pdf' && !file.name.toLowerCase().endsWith('.pdf')) {
    return `"${file.name}" isn't a PDF. Only PDF files are supported.`
  }
  if (file.size === 0) return 'This file is empty.'
  if (file.size > MAX_UPLOAD_BODY_BYTES) {
    return TOO_LARGE
  }
  try {
    await preparePdfUpload(file, file.name)
    return null
  } catch (error) {
    return error instanceof Error ? error.message : 'Could not prepare this PDF for upload.'
  }
}
