import { supabase } from './supabase'
import { uploadResumePdf } from './api'

const bucket = supabase.storage.from('resume-pdfs')

export function storeResumePdf(resumeId: string, file: File) {
  return uploadResumePdf(resumeId, file)
}

export async function loadResumePdf(userId: string, resumeId: string) {
  const { data, error } = await bucket.download(`${userId}/${resumeId}.pdf`, {}, { cache: 'no-store' })
  if (error) throw error
  return data.slice(0, data.size, 'application/pdf')
}
