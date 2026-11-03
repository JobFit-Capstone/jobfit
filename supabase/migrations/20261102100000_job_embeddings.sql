-- Store one current vector per shared job posting. Resume vectors remain
-- keyed by resume_id and continue to use the same 1024-dimensional column.
ALTER TABLE embeddings
    ADD COLUMN IF NOT EXISTS content_hash varchar(64);

CREATE UNIQUE INDEX IF NOT EXISTS uq_embeddings_job_id
    ON embeddings (job_id)
    WHERE job_id IS NOT NULL;
