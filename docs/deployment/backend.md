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
- `SUPABASE_JWKS_URL`: `<project-url>/auth/v1/.well-known/jwks.json`. Authentication
  currently expects Supabase ES256 signing keys.
- `CORS_ORIGINS`: a JSON array, for example `["https://jobfit.example.com"]`.
  Use exact frontend origins with no path or trailing slash.
- `VOYAGE_API_KEY`: required for generating vectors; uploads and ingestion skip
  vectors when unset. The database expects 1024 dimensions.
- `JSEARCH_API_KEY`: required only for live provider searches; cached/local job
  search works without it.

Rotate the database password previously exposed during troubleshooting in the
Supabase dashboard. Update every service using that password and restart it.
Do not put credentials in source files, shell history, or frontend variables.

The frontend separately needs `VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, and
`VITE_SUPABASE_ANON_KEY`. Rebuild it after changing these values.

## 2. Review database migrations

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

From `backend/`, check the database selected by `DATABASE_URL`:

```bash
python -m scripts.check_database
```

This command only reads the database. It returns a failing exit code for missing
required tables/columns, missing migration history, or mismatched migration
versions. Matching version numbers do not prove that old SQL files were unchanged,
and a schema check does not prove write permissions or end-to-end functionality.

CLI reference: https://supabase.com/docs/reference/cli/supabase-db-push

## 3. Run backend tests

From `backend/`:

```bash
python -m pytest -q
```

Unit tests use placeholder configuration and mock external providers. Database
tests skip unless `TEST_DATABASE_URL` is set. For the full suite, set that variable
to a **dedicated disposable Supabase test database** with all migrations applied,
then run the same command. Tests insert temporary auth users and job records;
never use a production database. Paid provider calls are mocked even in database
tests. Tests do not apply migrations themselves.

## 4. Verify the deployed services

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
6. Confirm an unapproved web origin is rejected by CORS.

The local integration suite verifies persistence, vectors, upload rollback/retry,
health, and cached search. It overrides authentication and mocks Voyage, so it
does not verify deployed Supabase login, real provider credentials, frontend
routing, or actual provider-generated vector quality.
