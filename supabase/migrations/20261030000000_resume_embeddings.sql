-- Resume embeddings use the existing 1024-dimensional pgvector table.
-- Job embeddings are intentionally not part of this migration's feature scope.
ALTER TABLE embeddings
    ADD COLUMN IF NOT EXISTS content_hash varchar(64);

CREATE UNIQUE INDEX IF NOT EXISTS uq_embeddings_resume_id
    ON embeddings (resume_id)
    WHERE resume_id IS NOT NULL;
