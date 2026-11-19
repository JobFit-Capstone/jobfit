-- Repair existing bucket settings as well as configuring fresh installations.
-- The original ON CONFLICT DO NOTHING left any pre-existing public bucket or
-- missing size/MIME restriction unchanged. Policies remain account-scoped.
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES ('resume-pdfs', 'resume-pdfs', false, 5242880, ARRAY['application/pdf'])
ON CONFLICT (id) DO UPDATE
SET public = false,
    file_size_limit = EXCLUDED.file_size_limit,
    allowed_mime_types = EXCLUDED.allowed_mime_types;
