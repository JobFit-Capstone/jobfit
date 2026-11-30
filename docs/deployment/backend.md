# Backend deployment

The current release supports authentication, resume upload/listing, and job search.
Stored-vector matching and recommendations are implemented; see [Matching](matching.md)
for endpoints, scoring rules, and frontend integration status.

## 1. Configure the backend

Copy the root `.env.example` to `backend/.env` for local use. On a hosting
provider, set the same values in its environment settings:

- `DATABASE_URL`: the target Supabase database connection string. Include the
  SSL mode required by the project. Use a direct or session-pooler connection;
  transaction-pooler support has not been verified. The backend role needs
  access to shared job tables despite RLS. Keep it server-side.
- `SUPABASE_URL`: the matching project's URL.
- `SUPABASE_SERVICE_ROLE_KEY`: server-only Supabase service-role JWT or `sb_secret_`
  key, required for original-PDF uploads and resume deletion. Never put it in a `VITE_` variable. The backend
  verifies ownership, deletes the original PDF with bounded Storage retries, then
  commits the database deletion. Storage failure returns 503 and keeps the row for
  retry; a missing PDF is safe to delete again. Missing/public keys fail closed.
- `SUPABASE_JWKS_URL`: `<project-url>/auth/v1/.well-known/jwks.json`. Authentication
  expects Supabase ES256 signing keys, audience `authenticated`, expiration and
  a UUID subject. Issuer must exactly match `<SUPABASE_URL>/auth/v1` (the base URL
  may have a trailing slash). Keep the project URL and JWKS endpoint consistent.
- `CORS_ORIGINS`: a JSON array, for example `["https://jobfit.example.com"]`.
  Use exact frontend origins with no path or trailing slash.
- `VOYAGE_API_KEY`: required for generating vectors; uploads and ingestion skip
  vectors when unset. Pasted-description analysis falls back to 60/40 keyword/TF-IDF
  with null semantic score when a comparable vector is unavailable. Indexed-job
  comparisons still require current vectors. The database expects 1024 dimensions.
- `JSEARCH_API_KEY`: required only for live provider searches; cached/local job
  search works without it.
- `ANTHROPIC_API_KEY`: enables Claude editor chat. Analysis feedback is rule-based;
  preview/manual editing/export/save do not require this key.
- `RECOMMENDATION_SEARCH_MODE`: `hnsw` by default; `exact` explicitly bypasses ANN.
  `RECOMMENDATION_HNSW_EF_SEARCH` defaults to 400. See the vector-index rollout notes.

If the database password was shared beyond authorized recipients, replace it in
the Supabase dashboard. Update every service using that password and restart it.
Do not put credentials in source files, shell history, or frontend variables.

The frontend separately needs `VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, and
`VITE_SUPABASE_ANON_KEY`. Rebuild it after changing these values.

## 2. Review database migrations

### AI chat cost-control rollout

Before deploying the AI cost-control release, apply
`20261129000000_ai_chat_usage.sql` to the confirmed target after reviewing the
existing migration history. This adds a backend-only `ai_usage` table; the API
health check returns 503 if it is missing. No prompts or resume content are stored
in the usage table. Browser roles cannot change the allowance.

The backend reserves one chat action atomically before streaming or calling
Claude, across all workers/replicas. The daily allowance resets at midnight UTC.
After ownership/job validation, admitted attempts count even if token preflight,
the provider, or the client connection subsequently fails; they are not refunded.
Preview, manual edits, PDF rendering and downloads do not consume chat allowance.

Only one AI request per account may run at a time. A second request returns 429
before consuming quota; the slot is released after completion, failure, or client
disconnect. This guard is in memory: keep Railway at **one replica and one
Uvicorn worker**. The daily database quota works across processes, but the
in-flight guard does not. Replace the guard with a database/distributed lock
before scaling beyond one process.

Set these backend-only variables on Railway or your chosen API host:

```ini
ANTHROPIC_API_KEY=your-dedicated-demo-key
ANTHROPIC_MODEL=claude-sonnet-5-5
AI_DAILY_CHAT_LIMIT=10
AI_MAX_ROUNDS=6
AI_MAX_TOKENS=16000
AI_MAX_TOTAL_OUTPUT_TOKENS=30000
AI_MAX_TOTAL_INPUT_TOKENS=200000
CORS_ORIGINS=["https://your-demo.vercel.app"]
```

Use the real frontend origin. Values are read when the backend starts; restart or
redeploy after changing them. Out-of-range limits fail settings validation.
Per-action input budgets count all rounds, including cached input. Each round is
preflighted with Anthropic's token-count endpoint before generation; counts are
estimates, so they do not establish an exact monetary cap. The output allowance
shrinks across rounds. SDK retries are disabled and provider requests have a
60-second timeout. Logs contain model, rounds and token totals, never prompt text;
incomplete rounds may have billed tokens absent from the log.

The default model is Sonnet 5.5, with `ANTHROPIC_MODEL` available to override it.
Validate quality on synthetic demo resumes before launch. Set a separate workspace
spend cap below the $20 balance (for example, $10), keep auto-reload off, and
monitor Console usage. Measure 3–5 real tailoring actions from the token logs
before choosing a daily allowance: users × daily allowance × cost per action
should fit the available budget. These per-account limits do
not prevent abuse across many accounts and do not replace IP rate limits,
verified-email/signup controls, or a user-facing third-party processing disclosure.

### General migration checks

From the repository root, use the Supabase CLI to link the intended **staging**
project, then inspect its history and preview the changes:

```bash
supabase link --project-ref YOUR_STAGING_PROJECT_REF
supabase migration list
supabase db push --dry-run
```

Confirm the project reference before applying anything. If the database already
has tables but lacks migration history, compare that schema against the SQL
files before marking versions as applied. History repair only changes records;
it does not run SQL or fix an incomplete schema. Do not blindly repair history
or reset a hosted database. Keep previously applied migration files unchanged;
use a new migration for corrections.

After reviewing the preview and backing up any data that matters, apply pending
migrations with `supabase db push`. Coordinate this with the application release.
Repeat the review against production before its deployment.

The `20261127000000_active_resume.sql` migration must be applied before starting
the backend version with active resume selection, including the first deployment.
It adds `profiles.active_resume_id`, prevents references to another account's
resume, and clears the selection when its resume is deleted. It preserves existing
profiles and resumes; accounts without a choice fall back to their newest resume.
Follow any prerequisites for older pending migrations before applying the batch.
After applying migrations, run the database check below before deploying the
backend, verify `/health` and authenticated resume selection, then deploy the
frontend. A successful local migration test does not apply SQL to hosted Supabase.

From `backend/`, check the database selected by `DATABASE_URL`:

```bash
python -m scripts.check_database
```

This command only reads the database. It returns a failing exit code for missing
required tables/columns, missing migration history, or mismatched migration
versions. Matching version numbers do not prove that old SQL files were unchanged,
and a schema check does not prove write permissions or end-to-end functionality.

The additive `20261119000000_resume_pdf_bucket_settings.sql` migration ensures
an existing `resume-pdfs` bucket is private and enforces a 5 MiB size limit and
`application/pdf` MIME restriction. It repairs settings that the original
`ON CONFLICT DO NOTHING` would preserve. It does not remove existing objects or
replace account-scoped policies. It was applied to the configured hosted project
on November 19 after backing up settings, policy definitions and all six existing
PDFs. Post-migration SQL and two-account Storage HTTP checks passed; see
[release evidence](../testing/release-2026-11-19.md).

The `20261125000000_resume_pdf_upload_guard.sql` migration is required for the
server-controlled PDF upload flow. Coordinate it with the active-resume schema
prerequisite above using the cutover below. Once the guard is applied,
browser writes to `resume-pdfs` are denied;
older browser tabs must reload. Browser reads remain account-scoped. PDF writes
now use authenticated `POST /api/resumes/{resume_id}/pdf` with the same 5 MiB
complete-body limit. The PDF must match the saved resume's extracted text.

For a first deployment or an upgrade with several pending migrations, use a
maintenance cutover:

1. Confirm the target project and backup, compare actual schema with migration
   history, and review `supabase db push --dry-run`. Resolve history gaps before
   applying SQL; an existing policy or index does not by itself prove an entire
   migration was applied.
2. Pause user traffic and writes. On a populated database, create the HNSW index
   concurrently using `python -m scripts.create_vector_index` before applying its
   migration, as described in that migration's header.
3. Apply the reviewed pending migrations, including both the PDF guard and
   active-resume migration, then run `python -m scripts.check_database`.
4. Start the new backend with its server-only Storage key, verify `/health`,
   and deploy the rebuilt frontend. Require old browser tabs to reload.
5. Run staging acceptance for login, upload/read/delete isolation, active-resume
   selection and deletion fallback, real providers, and editor streaming before
   reopening traffic.

If the compatible backend endpoint and all its required schema are already
deployed, the PDF guard can instead be applied before switching the frontend.
Do not start the new backend without its active-resume column, or leave the
old browser-write client serving users after the guard is applied.

The backend serializes PDF upload and deletion on the resume row. The Storage
metadata trigger independently checks the owned parent using a compatible row
lock, so late privileged uploads cannot attach to a deleted resume. Do not remove
the trigger or browser-write restrictions while deploying these application
changes. Existing objects are preserved; audit historical orphans separately
through the Storage API, not by deleting Storage SQL metadata directly.

The hosted acceptance script now requires `--api-base-url` as well as
`--project-ref` and `--output-dir`; it tests the backend upload/delete flow and
rejects a delayed upload after deletion. Run it only against the intended test
project after deploying the migration and backend.

Job backfill (`python -m scripts.embed_jobs --limit 1000` from `backend/`) compares
each active shared job's current embedding input hash and model with its stored
vector metadata, including legacy non-null hashes. It scans in 200-row keyset
pages and loads no vector payloads during selection. `--limit` bounds selected
embedding attempts; finding them may require scanning more already-current jobs.
Run with `VOYAGE_API_KEY` configured to replace stale vectors. Matching job and
resume IDs and existing match history are preserved.

To inventory actual policy metadata without changing the database:

```bash
python -m scripts.audit_security
```

This reports RLS flags, policies, bucket settings, connection bypass status and
security-definer function permissions. It reads no resume contents, auth tokens
or file bytes. Metadata alone does not prove two-account Storage HTTP isolation;
see [security review](../security-review.md) for the checks still needed.

CLI reference: https://supabase.com/docs/reference/cli/supabase-db-push

## 3. Build and run the production container

Use Docker Compose 2.24.4 or newer. Copy the root `.env.example` to
`backend/.env.production` and replace every local connection/auth URL, CORS
origin, and required credential with the intended production values. Include
SSL settings in the database URL as required by the provider. This ignored host
file is loaded at runtime and excluded from the Docker build. It may be absent
for CI config/build, which require no secrets; it must be configured before
starting a deployed API.

```bash
docker compose -f docker-compose.yml config --quiet
docker compose -f docker-compose.yml build
docker compose -f docker-compose.yml up -d
```

Selecting `-f docker-compose.yml` is essential: plain `docker compose` merges the
development override, which enables reload, source mounts and loopback ports.
The production base publishes no host ports and has no local database service.
Connect your TLS reverse proxy to the Compose network and route it to
`backend:8000`. Configure ingress body limits/timeouts to match the API limits.

The image runs as UID/GID 10001 with a read-only root filesystem, a bounded
writable `/tmp`, dropped capabilities and a `/health` check. Its explicit runtime
file allowlist excludes env files, tests, scripts, and development dependencies.
Run migration/ingestion/maintenance commands separately from a checkout with its
backend dependencies; do not expect scripts to be present in the runtime image.

## 4. Run backend tests

From `backend/`:

```bash
python -m ruff check .
python -m pytest -q
```

Unit tests use placeholder configuration and mock external providers. Database
tests skip unless `TEST_DATABASE_URL` is set. For the full suite, set that variable
to a **disposable local Supabase database** with all migrations applied,
then run the same command. Tests insert temporary auth users and job records;
never use a production database. Paid provider calls are mocked even in database
tests. Tests do not apply migrations themselves.
The shared test configuration rejects a non-loopback `TEST_DATABASE_URL` before
tests run; hosted targets are not permitted.
`tests/test_storage_security.py` also checks bucket settings and account-scoped
object metadata policies using `SET LOCAL ROLE authenticated`; it rolls back
all fixtures and requires a test role permitted to assume that role.

The committed GitHub Actions workflow creates a disposable database using the
pinned Supabase CLI and `.github/ci/supabase.toml`, then applies all migrations
before running this suite. It needs no hosted project or repository secrets.
The workflow runs for pushes and pull requests targeting `main` or `develop`.
Independent frontend and production-image jobs run in the same workflow. Require
`Backend checks`, `Frontend checks`, and `Production image` in the `main` and
`develop` branch rulesets; workflow configuration does not change organization
branch protections.

## 5. Verify the deployed services

Start the backend from `backend/` with `uvicorn main:app --host 0.0.0.0 --port 8000`
(or the host's assigned port). Check `/health`: it must return HTTP 200 and
`{"status":"healthy","database":"ok","schema":"ok"}`. An unavailable database
or missing required schema should produce HTTP 503 without exposing SQL details.

In the deployed frontend:

1. Sign in as a test user with no resumes. Confirm the Upload landing page.
2. Upload a small text-based PDF. Confirm parsed sections and saved resume.
3. Sign out and back in. Confirm the Jobs landing page.
4. Search cached jobs, then explicitly request live search if configured.
5. In staging, test an unavailable provider/auth service and confirm the error
   notice and Retry behavior. Restore the service and confirm retry succeeds.
6. Delete an owned resume through the API and confirm both its PDF and database
   row are gone. Simulate a Storage failure and confirm the row remains for retry.
7. Confirm an unapproved web origin is rejected by CORS.

Upload requests are capped at 5 MiB for the complete body, including multipart
overhead, before multipart receives bytes; JWT validation precedes form parsing.
The body-read deadline is 15 seconds. PDF parsing runs in a disposable process
with a 10-second deadline and a 200,000-character extraction cap. Configure
matching ingress limits and per-account request/provider quotas at the hosting
layer as well; application quotas and hosted deployment are not supplied here.

The local integration suite verifies persistence, vectors, upload rollback/retry,
health, and cached search. It overrides authentication and mocks Voyage, so it
does not verify deployed Supabase login, real provider credentials, frontend
routing, or actual provider-generated vector quality.
