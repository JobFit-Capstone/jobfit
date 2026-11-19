-- Live rollout helper. Alternatively run from backend:
-- python -m scripts.create_vector_index
-- Run as standalone statements: CONCURRENTLY cannot run inside a
-- transaction block. Existing application traffic can continue during creation.
-- Coordinate with the application rollout first: adding this index alone can
-- change existing queries to approximate search with the default ef_search=40.
CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_embeddings_job_cosine_hnsw
    ON public.embeddings USING hnsw (embedding extensions.vector_cosine_ops)
    WITH (m = 16, ef_construction = 64)
    WHERE job_id IS NOT NULL;

-- Check both flags before enabling ANN requests. IF NOT EXISTS does not repair
-- an invalid index left by an interrupted build.
SELECT indexrelid::regclass AS index_name, indisvalid, indisready
FROM pg_index
WHERE indexrelid = to_regclass('public.ix_embeddings_job_cosine_hnsw');

-- The application now sets these transaction-local HNSW settings before
-- retrieving recommendations (not the one-job exact matching path):
-- SET LOCAL hnsw.ef_search = 400;
-- SET LOCAL hnsw.iterative_scan = strict_order;
-- Keep all existing model, shared-job, activity, and expiry predicates.
-- Recheck EXPLAIN against the live table and measure end-to-end request timing.

-- To return to exact search, set RECOMMENDATION_SEARCH_MODE=exact and restart
-- the backend. That branch explicitly bypasses HNSW; removing the index is not
-- necessary. An underfilled ANN shortlist also retries with exact search.
