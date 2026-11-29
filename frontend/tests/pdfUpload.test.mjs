import assert from 'node:assert/strict'
import { test } from 'node:test'
import { MAX_UPLOAD_BODY_BYTES, pdfRejectionReason, preparePdfUpload } from '../src/services/pdfUpload.ts'

test('serialized PDF uploads round-trip with their filename, MIME type, and boundary intact', async () => {
  const file = new File(['%PDF-test-content'], 'Résumé "draft".pdf', { type: '' })
  const upload = await preparePdfUpload(file, file.name)
  assert.match(upload.contentType, /^multipart\/form-data; boundary=/)
  const parsed = await new Response(upload.body, { headers: { 'Content-Type': upload.contentType } }).formData()
  const pdf = parsed.get('file')
  assert.equal(pdf.type, 'application/pdf')
  assert.equal(await pdf.text(), '%PDF-test-content')
  // Native multipart encoding percent-escapes quotes in a filename.
  assert.match(pdf.name, /Résumé/)
  assert.ok(upload.body.size > file.size)
  assert.ok(upload.body.size <= MAX_UPLOAD_BODY_BYTES)
})

test('a 5 MiB file is rejected because its complete multipart request is too large', async () => {
  const file = new File([new Uint8Array(MAX_UPLOAD_BODY_BYTES)], 'resume.pdf', { type: 'application/pdf' })
  assert.match(await pdfRejectionReason(file), /5 MiB upload limit/)
  await assert.rejects(preparePdfUpload(file, file.name), /5 MiB upload limit/)
})

test('large filename headers count toward the same total request limit', async () => {
  const file = new File([new Uint8Array(MAX_UPLOAD_BODY_BYTES - 1024)], `${'é'.repeat(1024)}.pdf`, { type: 'application/pdf' })
  await assert.rejects(preparePdfUpload(file, file.name), /5 MiB upload limit/)
})

test('a slightly smaller PDF is accepted by both selection and upload preparation', async () => {
  const file = new File([new Uint8Array(MAX_UPLOAD_BODY_BYTES - 4096)], 'resume.pdf', { type: 'application/pdf' })
  assert.equal(await pdfRejectionReason(file), null)
  const upload = await preparePdfUpload(file, file.name)
  assert.ok(upload.body.size <= MAX_UPLOAD_BODY_BYTES)
})

test('empty and non-PDF files retain useful selection errors', async () => {
  assert.equal(await pdfRejectionReason(new File([], 'empty.pdf')), 'This file is empty.')
  assert.match(await pdfRejectionReason(new File(['text'], 'resume.txt', { type: 'text/plain' })), /isn't a PDF/)
})
