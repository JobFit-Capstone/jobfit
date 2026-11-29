-- The private resume-pdfs bucket and its read/upload policies are in 20261109100000_resume_pdf_bucket.sql.
DROP POLICY IF EXISTS "Users can delete their own resume PDFs" ON storage.objects;

CREATE POLICY "Users can delete their own resume PDFs"
ON storage.objects
FOR DELETE TO authenticated
USING (
    bucket_id = 'resume-pdfs'
    AND (storage.foldername(name))[1] = (SELECT auth.uid()::text)
);
