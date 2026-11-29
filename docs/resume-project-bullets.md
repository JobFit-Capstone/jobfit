# JobFit resume wording for author review

These are draft replacements for the JobFit section. No personal resume file
has been changed: confirm the author owns the work described before copying a
bullet, particularly work shared among teammates. Do not claim the whole team's
implementation or test suite as individual work without evidence.

**JobFit — Resume Scoring & Job Recommendation Platform**

React, TypeScript, Python, FastAPI, PostgreSQL, pgvector

Choose the bullets that describe your own contribution:

- Built FastAPI REST services for resume scoring that combine skill coverage,
  TF-IDF overlap and embedding similarity into a 0–100 text-match score, with
  excerpt-based resume evidence and improvement suggestions.
- Developed embedding-based job recommendations using pgvector HNSW search;
  measured candidate retrieval at about 0.27 seconds warm versus 10.15 seconds
  with exact search on a November 18 sample of 17,198 eligible postings.
- Implemented JWT verification and account-scoped access to resume analyses,
  with automated tests for invalid tokens, ownership and upload validation.
- Developed React/TypeScript analysis pages and a Claude-powered resume editor
  with live preview, change review and PDF export.

The current backend suite passes 250 tests, including database/Storage checks
against a disposable local Supabase stack. Use “contributed to a 250-test backend
suite” only if that is accurate; use “wrote” only for tests you personally wrote.
Avoid freezing a whole-suite count into a personal bullet without attribution.

The job inventory and query timings above are dated benchmark observations.
They are not a current job-count claim or an end-to-end latency guarantee. The
first HNSW query in that run took about 2.97 seconds. Real Voyage calls also add
latency to pasted analyses. The release demo uses synthetic data and is not a
production performance benchmark.

Omit spaCy, Node.js backend services, CI and deployment claims unless separate
evidence exists. Node currently supplies frontend tooling. A Dockerfile is
container setup, not proof of a hosted deployment. Building a Claude feature
does not by itself establish use of AI coding tools during development.
