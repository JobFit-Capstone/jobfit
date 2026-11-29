# Test plan and acceptance coverage

## Automated checks

- Backend: `cd backend && python -m pytest -q -rs`. Covers token verification,
  ownership, upload validation/parsing, scoring, provider failure, matching,
  ingestion/search, requirements, feedback, and editor tools/routes.
- Frontend: `cd frontend && npm test`. Runs Node utility tests and Vitest DOM
  component/integration tests with mocked API boundaries. Includes request
  deduplication, document review/restoration, tailoring defaults, tagged jobs,
  selected/pasted analysis routing, and user-visible API errors.
- Frontend static/build checks: `npm run lint` and `npm run build`.

Database tests are gated by `TEST_DATABASE_URL` in
`backend/tests/jobs/test_job_repository.py` and
`backend/tests/test_database_integration.py`, plus the Storage policy checks in
`backend/tests/test_storage_security.py`. Without it, pytest prints the
explicit reason `TEST_DATABASE_URL not set`. Use only a disposable migrated test
database on a loopback host: fixtures create/delete auth users, jobs, resumes, and matches. Hosted test targets are rejected by `conftest.py`. Real
Voyage/Claude calls are mocked. These tests do not validate production secrets,
external service availability, OAuth redirect configuration, or live storage RLS.
Storage SQL tests verify policies as the `authenticated` role with rolled-back
object metadata fixtures, not uploaded file bytes. Run the two-account Storage
HTTP acceptance case separately. The metadata-only security inventory in
`scripts.audit_security` makes no fixture writes and can check a configured
database without claiming end-to-end isolation.

## Manual black-box acceptance checklist

These are procedures to execute in a running staging app; their presence does
not mean they have all passed. Record browser, build/commit, date, expected/actual
results, and evidence before submission.

| Case | Steps | Expected behavior |
| --- | --- | --- |
| BB-01 Account | Register, satisfy configured verification, sign in/out with email and Google. | Session persists correctly; protected pages require authentication. |
| BB-02 Upload | Upload a text PDF, invalid file, oversized file, and image-only PDF. | Valid extraction; bounded actionable errors; no failed-upload records. |
| BB-03 PDF privacy | Preview/download as owner, then try the same object/record as another test account. | Owner access works; other-account access is denied. |
| BB-04 Pasted comparison | Paste a valid posting, run analysis, inspect score/history. | Semantic score is populated; the match is private and persisted. |
| BB-05 Selected comparison | Pick a shared posting/resume and run comparison. | Exact pair scoring; saved result and evidence correspond to the selection. |
| BB-06 Provider failure | In staging, disable Voyage or simulate an outage during pasted comparison. | A complete 60/40 keyword/TF-IDF result is saved with null semantic score and fallback metadata; the semantic meter is hidden. |
| BB-07 Recommendations | Open Jobs with/without a resume and revisit after navigation. | Correct For You/empty/error state; one concurrent recommendations GET; record first/repeat timings. |
| BB-08 Editor | Open Tailor from a job or Fix in editor from an analysis; verify target chip and the prefilled prompt, then request edits, stop/undo/restore. | The suggestion waits for Send; job context (including owned pasted postings) is retained; user edits survive; review operations behave predictably. |
| BB-09 Save version | Save/export an edited resume, reopen Documents and compare versions. | New PDF and parsed resume exist; original remains; storage errors are reported. |
| BB-10 Apply/search | Search, paginate, save/unsave, and inspect external apply destinations. | Correct posting links and owned saved state; provider notices do not break local results. |
| BB-11 Accessibility | Use keyboard for forms, editor suggestions, mentions, review and navigation; check narrow viewport. | Focus, labels, errors, and controls remain usable. This is not a formal accessibility certification. |
| BB-12 Active resume | Upload two resumes, choose the older one on Profile, sign out/in, and check Jobs and Analyze defaults. Attempt to select another test account's resume, then delete the chosen owned resume. | The choice persists and drives defaults; cross-account selection returns 404; deletion falls back to the newest remaining resume without deleting the profile. |
| BB-13 Streaming and follow-up | Through the staging ingress, send a job-specific editor request that needs clarification, answer the follow-up, and review/revert an edit. | Streamed edits appear before completion; questions and answers render correctly; the resumed turn keeps the job context; manual edits and review controls remain usable. |

Automated browser end-to-end and broad cross-browser coverage are not currently
implemented. DOM tests cover user-facing component behavior but cannot prove real
Supabase OAuth, Storage policies, external provider calls, or browser navigation.

The one-off [November 19 release pass](release-2026-11-19.md) exercised a real
Chromium browser, local Supabase Auth/Storage, the FastAPI server and real Voyage
calls. Separately, two temporary hosted accounts exercised Storage HTTP policies.
This is recorded acceptance evidence, not a continuously running E2E test suite.

## Develop-to-main release gate — November 28, 2026

Decision: **GO for the source merge**, with the validated release fixes included.
The candidate starts from `develop` merge `17b5503`; `main` at `91615dd` is its
ancestor. The remote heads were checked before the gate and the audit scope was
`git diff main...develop`, together with the release fixes in this checkout.
This decision does not certify a hosted deployment.

### Previous critical blockers

| Blocker | Result and evidence |
| --- | --- |
| Upload limits and auth before multipart | PASS. Tests reject missing tokens before parser/spool activity, reject oversized declared and streamed/lying-length bodies before multipart receives file data, and retain PDF validation and worker deadlines. Covered by `tests/resumes/test_router.py`, `test_pdf_upload.py` and editor router tests. |
| Database parameters and exception-log privacy | PASS. Synchronous/asynchronous production engines retain `hide_parameters=True`; synthetic PII is absent from database/provider responses and exception logs, without logged tracebacks. Covered by `tests/test_database_config.py`, `test_provider_logging.py` and editor-agent tests. |
| Ingestion error isolation | PASS. Malformed listings, persistence failures and failed boards preserve valid siblings; incomplete snapshots do not deactivate missing jobs. Covered by `tests/ingestion/test_ingest_orchestrator.py` and `test_persistence_isolation.py`. |
| Voyage retries and stale-vector backfill | PASS. Retries have explicit timeouts, bounded attempts/backoff and no nested SDK retries; provider outages do not trigger bisection storms. Legacy non-null stale hashes, model changes and null hashes are selected, with scanning beyond current rows and exclusion of private/inactive jobs. Covered by `tests/ingestion/test_embeddings.py` and `test_stale_embeddings.py`. |
| Server-side PDF deletion | PASS. Ownership is established before privileged Storage access, Storage deletion precedes database deletion/commit, Storage failure retains the row for retry, and concurrent/delayed PDF uploads are serialized or rejected. Covered by `tests/resumes/test_deletion.py`, `test_pdf_upload.py`, database integration and Storage policy tests. |
| Production/development Docker separation | PASS. Rendered production config has no published host ports, source mounts, reload command or local database; it uses production env configuration, UID 10001, read-only root and dropped capabilities. Explicit development overrides restore reload, a source bind mount, development env configuration and loopback-only ports. |

### Full validation

- Backend: all **366 tests passed, zero skips**, against a freshly migrated,
  disposable Supabase PostgreSQL database. The full suite passed on the host and
  again under the production image's **Python 3.11**. Ruff also passed in both
  environments. The container run used a source-only, read-only snapshot and
  temporary test tools, without changing the shipped application dependencies.
- Frontend: clean **Node 24** `npm ci`, linter, test type check, **14 utility and
  46 UI tests**, application type check and production build all passed. Host
  checks passed as well. CI placeholder settings were used; no local env files
  or existing node_modules were copied into the clean container.
- All 13 migrations applied successfully. Active-resume tests verify ownership
  through the API and direct authenticated SQL, deletion fallback, Storage-failure
  preservation, upgrade data preservation and HTTP 503 for a missing active-resume
  column. No test database fixtures were written to hosted Supabase.
- The final production image built and passed import/spaCy checks under UID 10001,
  a read-only root, dropped capabilities, no network and a bounded temporary
  filesystem. Runtime env files, tests, scripts and development tools were absent.
  Both system and virtualenv packaging tools were verified as patched.
- The browser configuration/build/commit secret scan reported zero findings.
  Clean frontend installation reported zero npm advisories. The production Python
  inventory's zero-advisory result is recorded in the
  [November 28 security audit](../security-review.md#develop-audit--november-28-2026).
- Git whitespace checks passed. The only backend warning was an upstream
  Starlette TestClient deprecation warning; no tests failed or skipped.

The release fixes include missing-column health detection, permanent active-resume
database regression coverage, CI for `develop`, patched Docker packaging tools and
the documented migration-before-backend deployment sequence. No additional critical
blocker regression was found during this gate.

GitHub-hosted required checks must still pass on the pushed PR commit. Before the
first backend deployment, review/apply the intended Supabase migrations and perform
the hosted/browser acceptance steps above. Those operational steps remain separate
from this source-merge decision; this gate did not merge or deploy the application.

## Operational follow-up — November 28, 2026

Read-only checks were performed against GitHub and the hosted Supabase database
configured in `backend/.env`. The user has not yet identified that project as the
intended staging or production target. No migrations, history repairs, hosted
data changes, branch rules, or deployment changes were made during this follow-up.

### CI on the PR head

[PR #9](https://github.com/JobFit-Capstone/jobfit/pull/9) points to
`74a262385730cd62cb7cd28ed629621c8d98fdeb`. Its latest
[pull-request CI run](https://github.com/JobFit-Capstone/jobfit/actions/runs/46221738162)
completed successfully: `Backend checks`, `Frontend checks`, and `Production image`
all passed. The push workflow also passed on that SHA. Subsequent commits require
their own passing checks; these results do not cover uncommitted documentation.

### Required branch checks

Both `main` and `develop` report `protected: false`. The authenticated account has
repository administration permission, but GitHub denies ruleset and required-check
access with HTTP 403: "Upgrade to GitHub Pro or make this repository public to
enable this feature." Configuring enforcement requires an eligible repository
plan or a separate owner-approved visibility change. No visibility or billing
change was made. The intended required checks remain `Backend checks`,
`Frontend checks`, and `Production image`.

### Hosted schema and migration history

`python -m scripts.check_database` confirms required API tables and columns exist,
but exits unsuccessfully because four local migration versions are not recorded:

| Version | Observed hosted state | Follow-up |
| --- | --- | --- |
| `20261106100000` | Account-scoped PDF delete policy exists. | Compare the full definition before considering history reconciliation; blindly replaying `CREATE POLICY` can fail. |
| `20261109100000` | Private PDF bucket and owner-scoped read/insert policies exist; bucket limits are correct. | Compare all migration effects before recording the version as applied. |
| `20261118000000` | Partial job-vector HNSW index exists with `m=16` and `ef_construction=64`. | Verify index health and the full definition, then reconcile history as appropriate. |
| `20261125000000` | PDF guard function/trigger and restrictive insert/update policies are absent; the earlier browser insert policy remains. | Apply the reviewed migration during the coordinated backend/frontend cutover. |

The active-resume migration is recorded, and its composite ownership foreign key
and unique constraint are present. Schema metadata does not establish authenticated
browser behavior or prove that all earlier migration effects match the repository.
The [deployment procedure](../deployment/backend.md#2-review-database-migrations)
now describes a maintenance cutover that satisfies the PDF guard and active-resume
prerequisites together. Target confirmation, backup, dry-run review and migration
history reconciliation remain necessary before executing that plan.

### Staging acceptance

No new real OAuth, Voyage, JSearch, Claude streaming, Storage HTTP isolation, or
active-resume browser acceptance result is claimed. The configured frontend uses
`http://localhost:8000` for the API; staging frontend/API URLs and test accounts
have not been confirmed. The resolved local backend settings have no
`SUPABASE_SERVICE_ROLE_KEY`, so the backend-controlled original-PDF flow needs
that server-only credential before acceptance. Use BB-01 through BB-13 and the
updated `scripts.release_storage_check` against the confirmed staging target.

### Production ingress and quotas

No production host, proxy configuration, deployed endpoint, or quota values have
been identified, and `backend/.env.production` is absent in this checkout.
Production ingress, TLS, upload limits, streaming behavior, timeouts and request/
provider quotas therefore remain unconfigured and unverified in this follow-up.
Choose the hosting target and limits before applying provider-specific changes.

### Documentation corrections

Matching guidance now describes backend-controlled PDF writes, upload boundaries,
and active-resume defaults. The security review labels its November 19 table as
historical and adds current source controls. Limitations now acknowledge the
committed CI workflow while distinguishing it from enforcement and successful runs.
