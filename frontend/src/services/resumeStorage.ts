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
