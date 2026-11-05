-- Keep parsed job-description sections alongside the display-ready text.
-- Requires 20261012000000_job_ingestion.sql to have been applied first.

ALTER TABLE jobs
    ADD COLUMN description_sections jsonb NOT NULL DEFAULT '[]'::jsonb;
