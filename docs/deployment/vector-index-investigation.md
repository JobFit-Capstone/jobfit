# Vector index investigation — November 18, 2026

## Findings

The connected database uses pgvector 0.8.2 in the `extensions` schema. It contains
17,486 job vectors and four resume vectors for `voyage-4-lite`. All five existing
embeddings indexes are valid B-tree ID indexes; none indexes vector distance.
The recommendation query therefore computes distances across 17,198 eligible
jobs before limiting to 100.

Two temporary-copy benchmarks confirmed that HNSW can accelerate this search.
Both were rolled back, including their temporary tables and indexes. No live
index, application setting, or recommendation behavior was changed.

## Latest benchmark

Three executions per configuration, same resume and activity/expiry/model/shared
job predicates, retaining distance-plus-job-ID ordering:

| Search | Median client time | PostgreSQL EXPLAIN execution | Exact top-100 overlap |
| --- | ---: | ---: | ---: |
| Exact scan, no vector index | 599 ms | 492 ms | 100/100 |
| HNSW, ef_search=100 | 166 ms | 9.2 ms | 96/100 |
| HNSW, ef_search=200 | 90 ms | 9.2 ms | 97/100 |
| HNSW, ef_search=400 | 96 ms | 14.2 ms | 100/100 |
| HNSW, ef_search=800 | 105 ms | 22.1 ms | 100/100 |

`ef_search=400` is the proposed starting setting: all exact candidates were found
in both index builds for the tested resume. This is one-resume evidence, not a
guarantee of perfect recall for every query. HNSW remains approximate. Test more
resumes and changed job inventories before treating the setting as settled.

The first of the three ef_search=400 executions took 542 ms, followed by 96 and
94 ms. The first benchmark had a 732 ms exact median versus 92 ms for HNSW at 400.
Repeated execution and database state affect these measurements. This is not a
prediction that the browser's current 7.5-second stage will always become 96 ms.

The benchmark also explained the **entire application candidate SELECT**, with
post-limit metadata/job/company loading pointed at the temporary vector copy.
PostgreSQL selected HNSW without planner-forcing settings and executed that
query in 33.8 ms. It used incremental sort for the secondary UUID ordering, so
the current two-column sort did not prevent index use on this server.

The temporary HNSW index used m=16 and ef_construction=64, took about 13–15 seconds
to build, and occupied 143,106,048 bytes (about 136.5 MiB). A production build can
take longer, especially with concurrent index creation or competing workload.

The temporary copy has a different physical layout, statistics, and caching
behavior from `public.embeddings`. Existing job/company tables were joined live,
but live-table plans and complete API/browser timings still need verification
after an intentional rollout. Scoring and resume-validation costs remain.

## Proposed rollout

1. Prepare a configurable application search mode with an exact fallback. Its
   exact branch must explicitly avoid HNSW, not merely lower or omit ef_search.
   Otherwise adding the index can silently change current queries to ANN.
2. Build the proposed partial cosine HNSW index concurrently using
   `job_embeddings_hnsw.sql` as standalone statements. The predicate excludes
   resume vectors. Check `indisvalid` and `indisready` before enabling it.
3. For recommendations, set transaction-local `hnsw.ef_search=400` and
   `hnsw.iterative_scan=strict_order`. Retain the model, shared-job, active, and
   expiry predicates. Keep the selected-job matching path exact. If filtered
   ANN returns too few candidates, use the exact fallback.
4. Compare multiple resumes' ANN candidates and final recommendations against
   an explicitly forced exact reference, then measure the real endpoint.
5. Enable the new mode only after those checks. Keep query timing and candidate
   count logs to detect regressions as the job inventory grows.

Do not apply the index by itself: pgvector's default ef_search is 40, below this
app's 100-candidate shortlist. Iterative scans help fill filtered result sets;
strict ordering orders the found candidates but does not guarantee exact recall.
See the [pgvector HNSW and filtering documentation](https://github.com/pgvector/pgvector#hnsw).

The SQL helper supports concurrent creation on a populated deployment. The
`20261118000000_job_vector_hnsw.sql` migration defines the same index for fresh
databases. Create the index concurrently before applying that migration on a
populated database; its `IF NOT EXISTS` then avoids rebuilding the index.

## Application integration

The backend now defaults to `RECOMMENDATION_SEARCH_MODE=hnsw` with
`RECOMMENDATION_HNSW_EF_SEARCH=400` (validated range 100–1000). Recommendation
requests configure ef_search and strict iterative scanning transaction-locally.
Single-job matching stays exact. Underfilled ANN lists retry with an explicitly
exact query. Setting `RECOMMENDATION_SEARCH_MODE=exact` and restarting the backend
bypasses ANN even when the HNSW index exists; no index removal is required.

Create or verify the live index with `python -m scripts.create_vector_index`
from `backend/`. The script uses autocommit for concurrent creation, bounded
timeouts, and checks index validity/readiness. It refuses to silently accept
an invalid index from an interrupted build. Index creation is an explicit
deployment step, not a startup hook. A matching migration covers fresh databases.

For live, read-only plan and accuracy verification:

```sh
python -m scripts.verify_vector_index --resume-id YOUR_RESUME_UUID
```

This checks up to five resumes belonging to the selected resume's owner. It
compares ANN candidates and final top-12 recommendations against forced exact
search, reports query timings, and requires the full candidate plan to use the
live HNSW index. No user content or resume identifiers are printed.

## Live rollout result

The live `ix_embeddings_job_cosine_hnsw` index was created concurrently on
November 18, 2026. PostgreSQL reports `indisvalid=true` and `indisready=true`.
Creation/verification took 71.5 seconds; the index occupies 143,106,048 bytes.

Read-only live verification tested the available resume belonging to the chosen
owner. The full query plan used the HNSW index. It returned all 100 candidates,
with 100/100 overlap against forced exact search and identical top-12 membership
after final scoring. Candidate retrieval took 2,971 ms on its first HNSW execution,
then 263 and 274 ms (274 ms median). Exact retrieval in that run took 10,151 ms.
The full plan executed inside PostgreSQL in 9.9 ms after warming, and recommendation
service generation took 1,166 ms. These are CLI/service timings, not a browser
page-load guarantee; they exclude the initial resumes request and HTTP authentication.
One tested resume does not establish perfect recall for all future recommendations.

## Reproduce

From `backend/`:

```sh
# Inspect only; read-only transaction.
python -m scripts.benchmark_vector_index

# Temporary table/index benchmark; application tables remain unmodified.
python -m scripts.benchmark_vector_index --benchmark --resume-id YOUR_RESUME_UUID --output /tmp/vector-index-report.json
```

The benchmark uses a transaction-local temporary copy of job vectors, a
180-second per-statement timeout, and 128 MB maintenance_work_mem. It always
rolls back. It prints plans/counts/timings, not vectors, resume text, or IDs.
