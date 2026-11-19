# Security review — November 19, 2026

Scope: source review of API auth, uploads, private-record access and Supabase
Storage policies, existing/added regression tests, and a read-only metadata
inventory of the configured Supabase database, followed by a hosted two-account
Storage HTTP check and a full local database test run. This is not a penetration test,
an OAuth acceptance run or proof that every hosted route is secure.

## Changes made

1. **JWT issuer validation:** signatures were verified with the configured
   project's JWKS, fixed ES256, audience and expiration, but `iss` was not
   checked. Verification now requires `iss = <SUPABASE_URL>/auth/v1` as well as
   `exp`, `aud` and a UUID `sub`. Tests reject a missing, different-project or
   malformed issuer. JWKS failure still returns a generic 503; invalid tokens
   return 401. Issuer checks supplement project signing-key verification.
2. **Existing bucket settings:** the original bucket migration's
   `ON CONFLICT DO NOTHING` did not repair a pre-existing public bucket or
   different upload limits. The new additive migration
   `20261119000000_resume_pdf_bucket_settings.sql` sets private visibility,
   5,242,880 bytes and PDF MIME restriction on both new and existing buckets.
   Existing objects/policies are preserved. The migration was applied to the
   hosted project after backing up metadata and all six PDFs (787,106 bytes).
   Post-migration bucket and policy queries confirmed the desired state.
3. **Regression coverage:** added cross-account checks for opening, rendering
   and chatting against a known resume UUID. Added opt-in database tests for
   bucket configuration, own-account metadata access and cross-account
   read/insert/delete denial. The latter require a disposable test database;
   they ran against a separate disposable local Supabase stack. A test guard now
   rejects non-loopback test database URLs. All 250 backend tests passed without
   skips. Hosted HTTP tests used two temporary accounts and test objects that
   were removed afterward; see [release evidence](testing/release-2026-11-19.md).

## Observed controls

| Boundary | Source / observation | Limit |
| --- | --- | --- |
| Auth | Fixed ES256, cached JWKS/key rotation, issuer, audience, expiration, UUID subject. Protected routes obtain the account from the verified token. | Real sign-in, redirect URLs, token refresh and provider configuration need acceptance testing. |
| Upload | Authenticated route; PDF MIME check; read capped at 5 MiB + 1 byte; service rejects oversize/signature mismatch; PyMuPDF rejects invalid, protected, textless or >10-page PDFs. | Multipart parsing precedes the bounded read and can spool to disk. No ingress cap, malware scanner or PDF worker timeout is claimed. |
| Private API records | Resume queries/deletion filter authenticated user; matching validates ownership before vectors/provider calls; history/detail filter user; editor load/render/chat check owned resume. Editor job context allows shared jobs or the user's own pasted jobs. Public job queries exclude private pasted jobs. | Backend connection bypasses RLS. Route/repository ownership checks are mandatory, including for future endpoints. |
| Storage | Configured bucket is private, limit 5,242,880 bytes, MIME `application/pdf`. Exactly three observed object policies scope SELECT/INSERT/DELETE to bucket `resume-pdfs` and first path segment equal to `auth.uid()`. | MIME metadata is not byte-level PDF validation. The API validates submitted bytes separately. SQL metadata inspection is not a two-account HTTP test. |
| Database | All 16 observed public tables have RLS enabled; observed policies on resumes, sections, skills, private jobs, matches and embeddings are account-scoped. | RLS enabled alone does not prove every grant or policy is correct. No live adversarial writes were attempted. |
| Rendering | Resume block text/metadata is HTML-escaped before server PDF rendering; editor DTOs bound block counts/text/history/jobs. | AI factual correctness and prompt-injection resistance are not guaranteed by authentication or escaping. |

The database inventory was made with `python -m scripts.audit_security`, which
sets a read-only transaction and outputs metadata rather than user rows or
credentials. The current database connection has `BYPASSRLS`; it is not an
authenticated end-user session. Both observed security-definer functions
(`handle_new_user`, `rls_auto_enable`) have fixed search paths and execute grants
to anon/authenticated. Their trigger context means an execute grant alone is
not evidence that a user can call them as ordinary functions; review grants as
part of deployment least-privilege work rather than treating this as a proven
exploit.

## Verified follow-up and remaining release work

- Hosted account B could not read A's object, list A's folder, delete A's file
  or upload into A's folder. The no-token public URL was denied. List/delete
  returned HTTP 200 with empty results, so absence of disclosure/mutation was
  checked explicitly rather than requiring a 403. Own-account read/upload/delete
  positive controls passed. Cache-busting reads avoided a stale cached download
  when verifying owner deletion.
- Bucket-level non-PDF MIME and >5 MiB uploads returned Storage error codes 415
  and 413 respectively (transport HTTP 400). Policies were unchanged after the
  settings migration. These are actual HTTP checks, not only metadata inspection.
- The private pre-migration backup is under
  `.release-private/2026-11-19/bucket-backup/`, excluded from Git. Its manifest
  contains original settings, policy definitions, object paths, file sizes and
  hashes. Preserve it securely; do not attach it to a public issue or commit.
- Credential replacement is conditional on credentials having been shared beyond
  authorized recipients; this review did not establish public exposure or misuse.
  See [rotation steps](deployment/credential-rotation.md) if needed. Frontend env keys,
  production bundle and commit candidates were scanned without finding current
  backend credentials. A clean scan does not invalidate copies in an old ZIP.
- Keep database/service/provider credentials server-side; configure an ingress
  body-size limit, timeouts and per-account request/provider quotas. Application
  rate limiting is not implemented. CORS is not an authorization boundary.
- Exercise deletion partial-failure recovery. The UI deletes the Storage PDF
  before the database resume; these are separate operations. Direct API resume
  deletion does not independently remove the Storage object.

See [deployment](deployment/backend.md), [test plan](testing/test-plan.md) and
[analysis limitations](limitations.md). Neither deployment, CI execution nor
individual ownership of resume project claims is inferred from source files.
