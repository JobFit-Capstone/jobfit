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

Automated browser end-to-end and broad cross-browser coverage are not currently
implemented. DOM tests cover user-facing component behavior but cannot prove real
Supabase OAuth, Storage policies, external provider calls, or browser navigation.

The one-off [November 19 release pass](release-2026-11-19.md) exercised a real
Chromium browser, local Supabase Auth/Storage, the FastAPI server and real Voyage
calls. Separately, two temporary hosted accounts exercised Storage HTTP policies.
This is recorded acceptance evidence, not a continuously running E2E test suite.
