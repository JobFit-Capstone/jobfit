-- PDF writes go through the backend's JWT/ownership checks and row lock.
-- Restrictive policies keep other permissive policies from reopening browser writes.
DROP POLICY IF EXISTS "Users can upload their own resume PDFs" ON storage.objects;
CREATE POLICY "Resume PDF inserts require backend" ON storage.objects
AS RESTRICTIVE FOR INSERT TO anon, authenticated
WITH CHECK (bucket_id <> 'resume-pdfs');
CREATE POLICY "Resume PDF updates require backend" ON storage.objects
AS RESTRICTIVE FOR UPDATE TO anon, authenticated
USING (bucket_id <> 'resume-pdfs') WITH CHECK (bucket_id <> 'resume-pdfs');

-- RLS alone does not constrain service-role writes. An upstream upload can
-- complete after an HTTP timeout, so enforce parent existence at the actual
-- Storage metadata write too. KEY SHARE blocks deletion until insertion commits.
CREATE FUNCTION public.validate_resume_pdf_owner()
RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path = '' AS $$
DECLARE
    owner_id uuid;
    resume_id uuid;
BEGIN
    IF NEW.bucket_id <> 'resume-pdfs' THEN
        RETURN NEW;
    END IF;
    IF NEW.name !~* '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\.pdf$' THEN
        RAISE EXCEPTION 'Invalid resume PDF path' USING ERRCODE = '23514';
    END IF;
    owner_id := pg_catalog.split_part(NEW.name, '/', 1)::uuid;
    resume_id := pg_catalog.left(pg_catalog.split_part(NEW.name, '/', 2), 36)::uuid;
    PERFORM 1 FROM public.resumes r
      WHERE r.id = resume_id AND r.user_id = owner_id
      FOR KEY SHARE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Resume PDF requires an existing owned resume' USING ERRCODE = '23503';
    END IF;
    RETURN NEW;
END;
$$;
REVOKE ALL ON FUNCTION public.validate_resume_pdf_owner() FROM PUBLIC, anon, authenticated;
CREATE TRIGGER validate_resume_pdf_owner
BEFORE INSERT OR UPDATE OF bucket_id, name ON storage.objects
FOR EACH ROW EXECUTE FUNCTION public.validate_resume_pdf_owner();
