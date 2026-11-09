import { supabase } from './supabase'

const bucket = supabase.storage.from('resume-pdfs')

export async function storeResumePdf(userId: string, resumeId: string, file: File) {
  const { error } = await bucket.upload(`${userId}/${resumeId}.pdf`, file, {
    contentType: 'application/pdf',
    cacheControl: '0',
  })
  // A retry after a lost response can find the original upload already stored.
  if (error && !('statusCode' in error && String(error.statusCode) === '409')) throw error
}

export async function loadResumePdf(userId: string, resumeId: string) {
  const { data, error } = await bucket.download(`${userId}/${resumeId}.pdf`, {}, { cache: 'no-store' })
  if (error) throw error
  return data.slice(0, data.size, 'application/pdf')
}

export async function removeResumePdf(userId: string, resumeId: string) {
  const filename = `${resumeId}.pdf`
  const { data, error } = await bucket.remove([`${userId}/${filename}`])
  if (error) throw error
  if (data.length > 0) return

  // An empty result can mean the file was never stored or DELETE was denied by RLS.
  const { data: files, error: listError } = await bucket.list(userId, { search: filename })
  if (listError) throw listError
  if (files.some((file) => file.name === filename)) {
    throw new Error('The original PDF could not be deleted from storage.')
  }
}
