# Recommendation performance

HNSW integration is described in `vector-index-investigation.md`. The figures
below document the earlier exact-search optimization, before the live index.

The recommendations endpoint logs correlated timings to the Uvicorn terminal.
Match the browser's `X-Request-ID` response header to `request_id` in the logs.
Only GET and POST recommendations requests are timed; CORS preflights are omitted.

Stages include authentication, resume validation, resume/section loading, resume
embedding loading, candidate retrieval, candidate execution, candidate result
materialization, scoring/sorting, optional result saving, and total request time.
Nested stage durations overlap: do not add `candidate_retrieval` to its children.
The normal psycopg client buffers network results during execution, so
`candidate_execute` includes database execution and buffered network transfer;
`candidate_fetch_and_materialize` measures remaining conversion and ORM work.

## Read-only database profiling

From `backend/`, using the configured `.env` database connection:

```sh
python -m scripts.profile_recommendations --resume-id YOUR_RESUME_UUID --compare
```

This runs `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)`, measures execute and fetch
separately, and profiles recommendation generation. `--compare` also verifies all
100 candidate IDs, ordering, similarities, and scored responses against the
original query. Use `--full-payload` to explain and measure the original query;
the subsequent service profile always uses the current production query.

The transaction is read-only with a 60-second SQL statement timeout. EXPLAIN
ANALYZE executes the SELECT, so it consumes database resources and can warm data.
Printed plans omit SQL expressions, vector values, and user content. Connection
errors are summarized without printing credentials or bound parameters.

## Findings on November 18, 2026

The original plan ranked 17,198 eligible jobs, joined company data before the
limit, and returned full jobs plus 1,024-dimensional job vectors to Python.
The revised query ranks only job IDs and distances, then loads the selected
100 jobs' scoring fields, company names, and embedding metadata. Ranking stays
exact, and original/optimized candidate ordering, similarities, and scores were
verified identical for the tested resume.

| Measurement | Original | Revised |
| --- | --- | --- |
| First observed EXPLAIN execution | 7,220 ms | 3,898 ms |
| Second observed revised EXPLAIN execution | — | 5,825 ms |
| Shared buffer hits per plan | 116,154 | about 59,460 |
| Top-N sort memory | 175 KB | 37 KB |
| Subsequent candidate execute sample | 2,670 ms | 512–540 ms |
| Subsequent result materialization | 31 ms | about 5 ms |
| Candidate retrieval during profiled service run | 962 ms | 298–309 ms |
| Resume validation during profiled service run | 303 ms | 165–176 ms |
| Scoring during profiled service run | 724 ms | 740–935 ms |

These are sequential diagnostic samples, not a controlled benchmark or browser
load-time guarantee. Database load, repeated execution, and profiler overhead
affect the numbers. The exact vector scan remains and can still take several
seconds. Recheck first and repeated browser loads after restarting the app.

Resume loading now joins ordered sections in one query, removing one database
round trip. Embedding freshness and ownership checks remain. Scoring profiling
shows roughly 375–485 ms in pairwise TF-IDF and 315–391 ms in vocabulary skill
matching for 100 jobs. Hashing resume content is negligible in these samples.
Scoring formulas and candidate count are unchanged.

## Duplicate browser requests

The root enables React Strict Mode, and loading effects start reads on setup.
React runs an extra setup/cleanup cycle in development:
https://react.dev/reference/react/StrictMode

The API client now shares identical default GETs while pending, keyed by API URL,
path, and access token. This covers resumes, recommendations, job details, and
skill overlap. Results are removed on success or failure, so retries and later
visits fetch fresh data. Writes and reads with explicit request options retain
their existing behavior. Strict Mode stays enabled.

After reloading Jobs, confirm one actual recommendations GET in backend logs.
DevTools may still show both a service-worker entry and its forwarded network
entry for that single request. Initial resume loading still precedes recommendations.

## Verification

```sh
# From backend/
python -m pytest tests/matches/test_recommendations.py tests/auth/test_dependencies.py tests/jobs/test_job_router.py

# From frontend/ (Node supports native TypeScript stripping)
node --test tests/inFlight.test.mjs
npm run build
npm run lint
```
