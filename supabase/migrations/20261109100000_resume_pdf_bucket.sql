-- Private bucket for original resume PDFs, stored as <user_id>/<resume_id>.pdf.
-- The delete policy lives in 20261106100000_resume_pdf_delete.sql.
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES ('resume-pdfs', 'resume-pdfs', false, 5242880, ARRAY['application/pdf'])
ON CONFLICT (id) DO NOTHING;

DROP POLICY IF EXISTS "Users can upload their own resume PDFs" ON storage.objects;
CREATE POLICY "Users can upload their own resume PDFs"
ON storage.objects
FOR INSERT TO authenticated
WITH CHECK (
    bucket_id = 'resume-pdfs'
    AND (storage.foldername(name))[1] = (SELECT auth.uid()::text)
);

DROP POLICY IF EXISTS "Users can read their own resume PDFs" ON storage.objects;
CREATE POLICY "Users can read their own resume PDFs"
ON storage.objects
FOR SELECT TO authenticated
USING (
    bucket_id = 'resume-pdfs'
    AND (storage.foldername(name))[1] = (SELECT auth.uid()::text)
);
