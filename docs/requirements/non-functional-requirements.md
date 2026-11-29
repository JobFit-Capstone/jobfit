# Non-functional requirements

These are implementation constraints and acceptance expectations, not a claim
that every deployed environment has passed a complete audit.

| ID | Requirement | Verification and limits |
| --- | --- | --- |
| NFR-01 | Authenticate protected requests and scope private records by account. | ES256/JWKS/issuer/audience/expiration tests; ownership route tests; manually verify deployed Supabase Auth and Storage policies. The configured backend connection bypasses RLS, so API ownership predicates are essential. |
| NFR-02 | Validate bounded inputs. | PDFs: 5 MB, PDF signature, 10 pages, extractable text. Pasted jobs: 120-character title and 100–20,000-character description. Malformed inputs return 4xx responses. |
| NFR-03 | Keep credentials server-side and private PDFs account-scoped. | Blank `.env.example` templates; ignored real env files; private `resume-pdfs` bucket policies. Only Supabase public URL/anon key and API URL are frontend configuration. |
| NFR-04 | Preserve correctness on provider failure. | Indexed comparisons reject missing/stale embeddings. Pasted analyses save a complete 60/40 keyword/TF-IDF result with null semantic score and fallback metadata when comparable vectors are unavailable. Upload transactions roll back on configured embedding-provider failures. Storage failure after backend save is reported separately. |
| NFR-05 | Make latency observable. | Correlated recommendation stage logs, candidate counts/search mode/fallback, and read-only query profilers. Record first/repeat timings; published measurements are samples, not a universal latency SLA. |
| NFR-06 | Keep ranking and scoring explainable and reproducible. | Shared 40/30/30 scoring when vectors are comparable; pasted analyses use a versioned 60/40 fallback when they are not; keyword evidence and freshness hashes. ANN is approximate; retain exact mode and compare candidate recall. |
| NFR-07 | Support usable loading, error, keyboard, and review flows. | Frontend DOM tests and manual keyboard/viewport checks. Screen-reader/accessibility conformance and cross-browser testing are not claimed without a separate audit. |
| NFR-08 | Maintain repeatable tests and schema setup. | Pytest, frontend unit/DOM tests, lint, build, and timestamped Supabase migrations. DB suites require a disposable migrated `TEST_DATABASE_URL`; external providers are mocked. |
| NFR-09 | Preserve originals when editing. | Changes stay in the editor until save; saving creates a new resume/PDF. Version restoration and latest-turn undo have utility/component/backend coverage and manual acceptance cases. |

See [test plan](../testing/test-plan.md) for automated versus manual coverage and
[backend deployment](../deployment/backend.md) for environment-specific checks.
