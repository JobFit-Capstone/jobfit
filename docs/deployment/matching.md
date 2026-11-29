# Resume matching

## Data flow

1. The browser sends the PDF as multipart form data to `POST /api/resumes/upload`.
2. FastAPI reads bounded PDF bytes, parses once, and stores extracted text,
   sections, and skills. The response is ordinary JSON for the UI.
3. When Voyage is configured, the backend embeds resume content as a query and
   saves its vector. Job ingestion embeds job content as documents with the same
   model and dimension. The backend does not store PDF bytes in PostgreSQL.
4. Recommendations and indexed-job matches reuse stored vectors with pgvector
   cosine distance. Pasted-description analyses call Voyage once for a compatible
   job document vector and compare it with the stored resume vector. Neither path
   reparses the PDF or calls Claude for a score.
5. After parsing succeeds, the browser sends the original PDF to authenticated
   `POST /api/resumes/{resume_id}/pdf`. The backend verifies ownership and that
   the PDF text matches the saved resume, then writes it to private Supabase
   Storage for preview and download in Documents. Browser reads remain
   account-scoped; direct browser inserts and updates are denied by the
   `20261125000000` migration.

Authentication completes before multipart parsing. Upload middleware bounds the
complete request body, including multipart overhead, to 5 MiB with a 15-second
body-read deadline before passing bytes to the multipart parser. PDF parsing runs
in a disposable process with a 10-second deadline and a 200,000-character
extraction cap. See [deployment guidance](backend.md) for migration ordering and
ingress configuration.

## Endpoints

All endpoints require the authenticated user's Bearer token and verify resume
ownership. Other users' resume IDs return 404.

| Method | Path | Behavior |
| --- | --- | --- |
| GET | `/api/resumes/{resume_id}/recommendations?limit=20` | Computes recommendations without writing history |
| POST | `/api/resumes/{resume_id}/recommendations?limit=20` | Computes recommendations and saves returned results to `match_results` |
| POST | `/api/resumes/{resume_id}/matches/{job_id}` | Scores a clicked shared job and saves the result |
| POST | `/api/resumes/{resume_id}/analyses` | Embeds a pasted title/description, uses the shared scorer, and saves a private job and analysis; returns the analysis UUID |

POST requests append history records; they are not deduplicated. Match responses
return `match_id`; pasted analyses return the saved UUID directly. The existing `match_results` table stores keyword/semantic
scores and matched/missing skills; its JSONB `recommendations` column stores the
TF-IDF score, raw cosine similarity, embedding model, and scoring version. No new
migration is required. The backend role needs write access to this table.

## Ranking and scores

The database retrieves at most 100 active, unexpired shared jobs with vectors
from the same model as the resume. That candidate set is ranked by the combined
score, and the requested top 1–50 jobs are returned. This is a shortlist, not an
exhaustive combined-score ranking of every stored job.

The score is `40% keyword + 30% TF-IDF + 30% semantic`, using existing scoring
weights. Semantic score is `100 * clamp(cosine_similarity, 0, 1)`. Responses also
include raw cosine similarity (-1 to 1), matching/missing vocabulary skills,
company, title, model, and scoring version. These are similarity measures, not
hiring probabilities. Keyword detection uses spaCy's English tokenizer and
case-insensitive `PhraseMatcher` with the shared 56-skill vocabulary and aliases.
Postgres/PostgreSQL, JS/JavaScript and similar aliases map to one canonical skill.
Complete product phrases take precedence (GitHub Copilot does not imply GitHub),
and bare Go needs programming context. Coverage gives all recognized posting
skills equal weight; required/preferred labels belong to the separate requirement
checks. A skill mention does not establish proficiency or years of experience.

Indexed matches and pasted comparisons with comparable vectors use this formula.
Pasted analysis lives in `services/manual_analysis_service.py`. It sends only the
pasted job document to Voyage, then computes cosine against the stored resume vector.
The resume vector must have the configured model and a current content hash.

For pasted descriptions, a missing, stale, incompatible, invalid, or zero resume
vector; an unset Voyage key; a Voyage failure; or an invalid/zero posting vector
uses the existing 60% keyword / 40% TF-IDF scorer with `semantic_score=null`.
The analysis is still saved as an owned private job and history row. Metadata
records null cosine/model, `spacy-phrases-v1-keyword60-tfidf40-v2`, and `semantic_fallback_reason`.
Comparable vectors record the shared `spacy-phrases-v1-keyword40-tfidf30-semantic30-v2` version.
A valid cosine of zero is a semantic score of zero, not a fallback.

Ownership errors remain 404 and invalid/empty scoreable input remains 422.
The endpoint continues to return a UUID with HTTP 201; the frontend already hides
null semantic meters. Indexed recommendations and selected-job matching retain
their existing stricter missing/stale-vector errors.
Private pasted postings are excluded from shared search and recommendations.

When semantic scoring is available the formulas match, but indexed postings may include company, location, and other
metadata absent from pasted text; those embedding inputs can differ. Earlier
keyword-only pasted analyses remain unchanged in history and may have null semantic
scores. Analysis feedback and requirement evidence are rule-based, not Claude output.

New analyses, recommendations, job skill-overlap and requirement evidence use
the same spaCy vocabulary, including Ruby and contextual Go. Excerpts quote the
actual alias found in the document. Skill extraction no longer uses the legacy
regex matcher; regex still handles structural text/date/degree checks.

New scores carry the spaCy version above; earlier saved scores, skill lists and
version metadata are not rewritten. Evidence is generated from the current
stored text when an analysis is opened. Existing embeddings remain valid because
embedding text/model/hash construction is unchanged. Re-running an analysis
creates a new result with the current extractor; it can change scores and ranking.
The larger vocabulary has not been calibrated against a labeled hiring dataset.

The score breakdown
shows the named/recognized count from the original analysis and its stored
scoring-version weights. Outcome suggestions prefer resume bullets with greater
wording overlap with the posting; this is a local relevance heuristic, not an LLM judgment.

Match labels and colors share frontend score bands: below 50 weak, 50 to below
75 moderate, and 75 or above strong. These are display bands for text similarity.

For indexed-job matching and recommendations, missing, stale, or invalid resume
vectors return 409 rather than a misleading zero score. Recommendation lists skip stale/invalid job candidates and report
`skipped_candidates`. A selected job with no compatible/current vector returns
409. Inactive, expired, private, and nonexistent selected jobs return 404.
Generate/backfill job vectors with `python -m scripts.embed_jobs --limit 1000`
from `backend/`, or refresh them during ingestion. Re-upload a resume that was
created without an embedding. Ensure Voyage is configured first.

The **For You** section on the Jobs page shows recommendations based on the user's
active resume, falling back to the newest resume when none is chosen.
**Compare my resume** opens the analysis form with the posting and resume
preselected. Submitting the form calls the match endpoint and opens the saved
result. Job search uses the entered query.

## Verification

Run `python -m pytest -q` from `backend/`. The unit suite covers ownership,
missing/stale vectors, score calculation, ranking, response authentication,
and provider-free matching. With a dedicated migrated `TEST_DATABASE_URL`, the
integration suite also tests the actual pgvector operator and persisted results.
