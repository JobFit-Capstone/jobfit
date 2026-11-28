# Functional requirements

This is the repository's maintained requirements baseline. IDs FR-01 through
FR-16 are stable and correspond to the traceability table below. Actors are
unauthenticated visitors and authenticated job seekers. Career-field selection
and automatic application submission are outside the implemented scope.

## FR-01 — Create account

- Preconditions: the visitor is not signed in; Supabase Auth is configured.
- Behavior: register with email/password or sign in through configured Google OAuth.
- Postconditions: Supabase manages the identity and the application has an account profile;
  verification requirements follow the project's Supabase Auth settings.

## FR-02 — Log in and access account data

- Preconditions: an account or configured Google identity exists.
- Behavior: authenticate with Supabase; send its Bearer JWT to protected API routes.
  The backend verifies ES256 signatures through JWKS, project issuer, expiration,
  audience, and UUID subject.
- Postconditions: the user can access their own resumes, saved jobs, and analyses;
  unauthorized requests fail and other users' private records remain inaccessible.

## FR-03 — Upload a PDF resume

- Preconditions: the user is authenticated and selects a text-based PDF.
- Behavior: enforce PDF content/signature checks, 5 MB maximum, and a 10-page parsing limit.
- Postconditions: save an account-linked resume ID and extracted data. The frontend
  stores the PDF in private Supabase Storage; a storage failure is reported separately.
  Unsupported, encrypted, unreadable, or textless files return an actionable error.

## FR-04 — Extract resume information

- Preconditions: a valid PDF has passed upload validation.
- Behavior: PyMuPDF extracts text; rule-based parsing identifies ordered sections,
  listed skills, projects, education, and experience. Voyage creates a resume embedding
  when configured. This does not claim verified real-world qualifications or OCR.
- Postconditions: extracted text, sections, skills, and available embedding are linked
  to the resume in PostgreSQL. Extraction accuracy depends on the source layout.

## FR-05 — Present strengths and improvements

- Preconditions: parsed resume sections are available.
- Behavior: rule-based checks identify observable strengths and editing opportunities,
  with evidence where available, on upload and analysis results.
- Postconditions: display findings without claiming an LLM generated these panels.

## FR-06 — Provide a target job description

- Preconditions: an authenticated user has a resume.
- Behavior: select an indexed job or paste a title (1–120 characters) and description
  (100–20,000 characters) at `/analyze`.
- Postconditions: the comparison uses that target; pasted postings are private to the user.
  Career-field selection is not part of this requirement.

## FR-07 — Extract job requirements

- Coverage: partial; this is a recognized-pattern extractor, not a complete
  qualification-bullet assessment. See [limitations](../limitations.md).
- Preconditions: job text and resume text are available.
- Behavior: detect tracked skills, degree levels, and stated experience years using
  rules; distinguish required, preferred, and unspecified priorities where recognizable.
- Postconditions: display posting evidence and supported, limited, or unverified resume
  evidence. Unrecognized requirements and ambiguous qualifications require human review.
  The parser does not embed individual qualification/resume bullets, verify
  production experience or assess seniority. Unrecognized section headings may
  lose required/preferred context; suggested action order is not a reliable
  ranking of the employer's priorities.

## FR-08 — Compare keywords and semantic meaning

- Preconditions: the selected resume is owned and has scoreable text. Semantic
  comparison requires a current, nonzero vector from the configured model and a
  compatible job vector (stored or generated from pasted text).
- Behavior: compare tracked keywords, TF-IDF overlap, and cosine similarity when
  possible. Only the pasted posting is sent to Voyage; the resume vector is reused.
- Postconditions: comparable vectors use semantic scoring. Missing/stale/model-
  incompatible vectors, unset credentials, provider errors, or invalid/zero vectors
  make pasted analyses fall back to 60/40 keyword/TF-IDF with null semantic score.
  Indexed-job comparisons retain explicit 409 errors for unusable stored vectors.
  Ownership errors return 404 and invalid scoreable inputs return 422.

## FR-09 — Calculate and store a match score

- Preconditions: FR-08 succeeds.
- Behavior: combine 40% keyword coverage, 30% TF-IDF, and 30% semantic score;
  semantic score is `100 * clamp(cosine, 0, 1)`. Pasted-analysis fallback uses
  60% keyword and 40% TF-IDF with null semantic score.
- Postconditions: save a 0–100 score, component values, matched/missing keywords,
  model/cosine when available, scoring version, and any fallback reason in `match_results`. Metadata differences
  between an indexed and pasted posting can affect embeddings even with the same formula.
  Older history is not rewritten. Scores are similarities, not hiring probabilities.

## FR-10 — Identify missing skills

- Preconditions: the target posting has recognized vocabulary terms.
- Behavior: show matched and missing keywords and requirement evidence.
- Postconditions: users can inspect posting/resume excerpts. A missing term does not
  establish that the person lacks the skill; the starter vocabulary is not exhaustive.

## FR-11 — Provide improvement suggestions

- Preconditions: resume or analysis findings are available.
- Behavior: show rule-based improvement guidance; optionally open the Claude editor
  for conversational, job-specific suggestions and truthful edits.
- Postconditions: suggestions reference available content. The editor is instructed
  not to invent skills, employment, dates, credentials, or metrics.

## FR-12 — Identify relevant jobs

- Preconditions: shared postings have been ingested/indexed, or live search is configured.
- Behavior: retrieve Greenhouse, Lever, and Ashby postings; support local keyword
  search and optional authenticated JSearch refreshes with provider quota protections.
- Postconditions: display available active/unexpired shared jobs and external apply links.
  Private pasted postings are excluded from public feeds and recommendations.

## FR-13 — Recommend jobs

- Preconditions: the active resume (chosen on the profile, else the newest) has a usable
  vector and compatible shared jobs exist.
- Behavior: retrieve up to 100 vector candidates with HNSW (configurable exact mode),
  validate content freshness, and rank candidates by FR-09. Underfilled ANN lists retry exact search.
- Postconditions: display personalized For You results, or clear empty/unavailable states.
  Approximate candidates are not an exhaustive combined-score ranking of every job.

## FR-14 — Select a job for detailed comparison

- Preconditions: the user selects a shared active job and an owned resume.
- Behavior: compare that specific pair through `POST /api/resumes/{resume_id}/matches/{job_id}`.
- Postconditions: append an owned analysis and open its details. Single-job matching
  stays exact; inactive/private/unavailable jobs and incompatible vectors fail explicitly.

## FR-15 — Display results and history

- Preconditions: a comparison has completed, or recommendations are available.
- Behavior: show overall/component scores, keyword evidence, requirements, and resume
  feedback; list the user's past analyses and allow reopening their details.
- Postconditions: results correspond to the selected analysis and are account scoped.

## FR-16 — Update a resume

- Preconditions: the user owns a resume; Claude is configured for AI chat; a target
  job may be selected. Manual editing/preview/save remain available without Claude.
- Behavior: edit text/structure, request cleanup or tailoring, stream AI changes into
  a live preview, review/restore versions, undo the latest AI turn, and export a PDF.
  Tagged jobs are sent to the backend for ownership checks and description loading.
- Postconditions: on an explicit save, upload a new parsed resume/embedding and store
  its PDF as a separate document, retaining the original. Report provider/render/storage
  errors; never imply that an unsaved preview changed the original resume.

## Traceability

Paths are relative to the repository root. This maps implementation and automated
checks; manual acceptance cases are in [the test plan](../testing/test-plan.md).

| FR | Implementation | Evidence/checks |
| --- | --- | --- |
| 01 | `frontend/src/context/AuthContext.tsx`, auth pages, Supabase profile trigger | Manual account/OAuth acceptance; deployed provider setup required |
| 02 | `backend/auth/dependencies.py` | `backend/tests/auth/test_dependencies.py` |
| 03 | `backend/services/resume_service.py`, `frontend/src/services/resumeStorage.ts` | `backend/tests/resumes/test_router.py`, opt-in DB integration |
| 04 | `backend/libraries/resumes/`, `backend/services/embedding_service.py` | `backend/tests/resumes/test_pipeline.py`, `test_sections.py` |
| 05 | `backend/libraries/resumes/feedback.py`, `ResumeFeedbackPanel.tsx` | `backend/tests/matches/test_requirements.py`, upload tests |
| 06 | `frontend/src/pages/AnalyzePage.tsx`, `backend/routers/match_router.py` | `frontend/tests/AnalyzePage.test.tsx`, backend route tests |
| 07 (partial) | `backend/libraries/jobs/requirements.py` | `backend/tests/matches/test_requirements.py`; whole-qualification and seniority checks are not implemented |
| 08 | `ManualAnalysisService.analyze_description` and `RecommendationService.match` | `backend/tests/matches/test_manual_analysis.py`, `test_recommendations.py` |
| 09 | `backend/services/match_scoring_service.py`, `MatchRepository.save` | Recommendation tests, opt-in DB persistence tests |
| 10 | `AnalysisDetailPage.tsx`, `JobBrowser.tsx` | `backend/tests/matches/test_history_router.py`, job router tests |
| 11 | `feedback.py`, `resume_edit_agent.py` | Requirements and editor-agent tests |
| 12 | Job providers, search/ingestion services | `backend/tests/ingestion/`, `backend/tests/jobs/` |
| 13 | `ForYouJobs.tsx`, `recommendation_service.py` | Recommendation/candidate tests; manual For You acceptance |
| 14 | `AnalyzePage.tsx`, `match_router.py` | Frontend analysis and backend recommendation tests |
| 15 | Analysis/history pages, history router | History router tests; manual result navigation |
| 16 | `EditorChat.tsx`, `useResumeEditor.ts`, editor service/agent | `frontend/tests/EditorChat.test.tsx`, `resumeDocument.test.mjs`, backend editor tests |
