-- Fresh-database definition. For an existing populated deployment, create the
-- same index concurrently first with `python -m scripts.create_vector_index`
-- from backend/. This migration then records the schema without rebuilding it.
-- CONCURRENTLY is intentionally omitted here because migrations may run inside
-- a transaction; the explicit deployment script handles concurrent live builds.
CREATE INDEX IF NOT EXISTS ix_embeddings_job_cosine_hnsw
    ON public.embeddings USING hnsw (embedding extensions.vector_cosine_ops)
    WITH (m = 16, ef_construction = 64)
    WHERE job_id IS NOT NULL;
