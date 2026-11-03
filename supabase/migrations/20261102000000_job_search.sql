-- Search metadata for the existing shared jobs schema.
ALTER TABLE jobs
    ADD COLUMN IF NOT EXISTS expires_at timestamptz,
    ADD COLUMN IF NOT EXISTS search_tsv tsvector GENERATED ALWAYS AS (
        to_tsvector('english', coalesce(title, '') || ' ' || coalesce(description, ''))
    ) STORED;

CREATE INDEX IF NOT EXISTS ix_jobs_search_tsv ON jobs USING gin (search_tsv);
CREATE INDEX IF NOT EXISTS ix_jobs_expires_at ON jobs (expires_at);

-- Keep each provider's identity and apply URL while jobs remains the canonical
-- record. source_job_id and job_sources already identify the current ATS row.
CREATE TABLE IF NOT EXISTS job_source_links (
    id bigserial PRIMARY KEY,
    job_id uuid NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    source text NOT NULL,
    external_id text NOT NULL,
    source_company_slug text NOT NULL DEFAULT '',
    publisher text,
    apply_url text NOT NULL,
    canonical_url text NOT NULL DEFAULT '',
    is_direct boolean NOT NULL DEFAULT false,
    posted_at timestamptz,
    expires_at timestamptz,
    is_active boolean NOT NULL DEFAULT true,
    last_seen timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uq_job_source_links_source_external UNIQUE (source, external_id)
);
CREATE INDEX IF NOT EXISTS ix_job_source_links_job_id ON job_source_links (job_id);
CREATE INDEX IF NOT EXISTS ix_job_source_links_canonical_url ON job_source_links (canonical_url);
CREATE INDEX IF NOT EXISTS ix_job_source_links_snapshot
    ON job_source_links (source, source_company_slug, is_active);

-- Backfill source links for existing ingested ATS jobs.
INSERT INTO job_source_links (
    job_id, source, external_id, source_company_slug, apply_url, canonical_url,
    is_direct, posted_at, expires_at, is_active, last_seen
)
SELECT j.id, s.name, j.source_job_id, coalesce(c.board_token, ''), j.apply_url,
       j.apply_url, s.name IN ('greenhouse', 'lever', 'ashby'), j.posted_at,
       j.expires_at, j.is_active, coalesce(j.last_seen_at, now())
FROM jobs j
JOIN job_sources s ON s.id = j.source_id
LEFT JOIN companies c ON c.id = j.company_id
WHERE j.source_job_id IS NOT NULL
  AND j.apply_url IS NOT NULL
ON CONFLICT (source, external_id) DO NOTHING;

CREATE TABLE IF NOT EXISTS search_queries (
    query_key text PRIMARY KEY,
    params jsonb NOT NULL,
    status text NOT NULL DEFAULT 'idle',
    claimed_at timestamptz,
    last_fetched_at timestamptz,
    retry_after timestamptz,
    result_count integer NOT NULL DEFAULT 0,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS search_query_results (
    query_key text NOT NULL REFERENCES search_queries(query_key) ON DELETE CASCADE,
    job_id uuid NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    rank integer NOT NULL,
    PRIMARY KEY (query_key, job_id)
);

CREATE TABLE IF NOT EXISTS api_usage (
    month date NOT NULL,
    provider text NOT NULL,
    request_count integer NOT NULL DEFAULT 0,
    PRIMARY KEY (month, provider)
);

-- Backend uses a direct database connection. Keep these tables unavailable
-- through the Supabase client API unless explicit policies are added later.
ALTER TABLE job_source_links ENABLE ROW LEVEL SECURITY;
ALTER TABLE search_queries ENABLE ROW LEVEL SECURITY;
ALTER TABLE search_query_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE api_usage ENABLE ROW LEVEL SECURITY;
