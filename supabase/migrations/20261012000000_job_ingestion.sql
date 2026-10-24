-- Extend the initial user-job schema for shared jobs fetched from ATS boards.
-- Requires 20261011000000_initial_schema.sql to have been applied first.

CREATE TABLE companies (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    name text NOT NULL,
    ats text NOT NULL,
    board_token text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT companies_ats_board_token_key UNIQUE (ats, board_token)
);

ALTER TABLE companies ENABLE ROW LEVEL SECURITY;

CREATE POLICY "read companies" ON companies
    FOR SELECT TO authenticated USING (true);

-- Ingested jobs are shared (user_id NULL); manually entered jobs remain tied
-- to their owner. The existing RLS policy continues to expose user-owned rows.
ALTER TABLE jobs ALTER COLUMN user_id DROP NOT NULL;
ALTER TABLE jobs ADD COLUMN company_id uuid REFERENCES companies(id);
ALTER TABLE jobs ADD COLUMN source_job_id text;
ALTER TABLE jobs ADD COLUMN description_html text;
ALTER TABLE jobs ADD COLUMN location text;
ALTER TABLE jobs ADD COLUMN is_remote boolean;
ALTER TABLE jobs ADD COLUMN department text;
ALTER TABLE jobs ADD COLUMN employment_type text;
ALTER TABLE jobs ADD COLUMN salary_text text;
ALTER TABLE jobs ADD COLUMN apply_url text;
ALTER TABLE jobs ADD COLUMN posting_url text;
ALTER TABLE jobs ADD COLUMN posted_at timestamptz;
ALTER TABLE jobs ADD COLUMN source_updated_at timestamptz;
ALTER TABLE jobs ADD COLUMN content_hash varchar(64);
ALTER TABLE jobs ADD COLUMN is_active boolean NOT NULL DEFAULT true;
ALTER TABLE jobs ADD COLUMN first_seen_at timestamptz;
ALTER TABLE jobs ADD COLUMN last_seen_at timestamptz;

ALTER TABLE jobs
    ADD CONSTRAINT jobs_source_posting_key UNIQUE (source_id, source_job_id);

CREATE INDEX ix_jobs_company_id ON jobs(company_id);
CREATE INDEX ix_jobs_active_posted ON jobs(is_active, posted_at);
