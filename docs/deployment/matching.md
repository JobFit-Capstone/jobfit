# Resume matching and JSONL export

## Data flow

1. The browser sends the PDF as multipart form data to `POST /api/resumes/upload`.
2. FastAPI reads bounded PDF bytes, parses once, and stores extracted text,
   sections, and skills. The response is ordinary JSON for the UI.
3. When Voyage is configured, the backend embeds resume content as a query and
   saves its vector. Job ingestion embeds job content as documents with the same
   model and dimension. The original PDF is not saved in S3 or a database.
4. Recommendation/match requests use those stored vectors with pgvector cosine
   distance. They do not call Voyage or reparse the PDF.
5. A user may download one JSONL record via the authenticated export endpoint.
   The backend constructs this text in memory from stored parsed data; the browser
   downloads the returned bytes. It does not independently parse or serialize the
   resume. JSONL contains one JSON object per line, with embedded newlines escaped.

PDF request handling uses FastAPI's `UploadFile`; its multipart implementation may
spool uploads to temporary disk. There is no application-managed permanent PDF
storage. The JSONL export is created in memory and includes the user's resume
text, so treat the downloaded file as personal data. It excludes embedding vectors.

## Endpoints

All endpoints require the authenticated user's Bearer token and verify resume
ownership. Other users' resume IDs return 404.

| Method | Path | Behavior |
| --- | --- | --- |
| GET | `/api/resumes/{resume_id}/jsonl` | Downloads parsed data as a `.jsonl` attachment; no database changes |
| GET | `/api/resumes/{resume_id}/recommendations?limit=20` | Computes recommendations without writing history |
| POST | `/api/resumes/{resume_id}/recommendations?limit=20` | Computes recommendations and saves returned results to `match_results` |
| POST | `/api/resumes/{resume_id}/matches/{job_id}` | Scores a clicked shared job and saves the result |

POST requests append history records; they are not deduplicated. Each saved result
returns its `match_id`. The existing `match_results` table stores keyword/semantic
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
hiring probabilities. Keyword detection uses a small starter vocabulary and does
not distinguish required versus preferred skills.

Missing, stale, or invalid resume vectors return 409 rather than a misleading
zero score. Recommendation lists skip stale/invalid job candidates and report
`skipped_candidates`. A selected job with no compatible/current vector returns
409. Inactive, expired, private, and nonexistent selected jobs return 404.
Generate/backfill job vectors with `python -m scripts.embed_jobs --limit 1000`
from `backend/`, or refresh them during ingestion. Re-upload a resume that was
created without an embedding. Ensure Voyage is configured first.

The frontend upload page offers the JSONL download. Each job search result has
a Compare my resume button that uses the selected resume (or the latest saved
resume) and calls the real match endpoint. The recommendation feed is available
through the API but is not yet shown as a separate frontend page. Existing job
search remains query-based and does not automatically become personalized.

## Verification

Run `python -m pytest -q` from `backend/`. The unit suite covers ownership,
missing/stale vectors, score calculation, ranking, response authentication, JSONL,
and provider-free matching. With a dedicated migrated `TEST_DATABASE_URL`, the
integration suite also tests the actual pgvector operator and persisted results.
