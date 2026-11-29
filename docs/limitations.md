# Known analysis limitations

The overall match score measures text similarity. It does not establish
eligibility, seniority, production readiness or likelihood of hiring.

## Qualification coverage is partial

`backend/libraries/jobs/requirements.py` uses rules for a fixed skill vocabulary,
degree levels and explicit years of experience. Recognized section categories
and phrases provide required/preferred labels; unsupported headings can lose
that context and yield `unspecified`. It does not extract and assess every
qualification bullet. A list such as “We'd love to hear from you” and “plus” can
therefore contain important requirements that are missed or misprioritized.

Production delivery and maintenance, cross-functional collaboration, product
judgment, AI coding-tool use and implied seniority are not independently checked.
A nearby action verb plus a named skill is a heuristic for visible evidence,
not proof of proficiency. “Supported” is not a verified professional claim.
Required versus preferred labels are not incorporated into the overall score,
and the first suggested action is not necessarily the most important employer
requirement. A preferred skill such as C++ can precede an unmet production
experience requirement. Review the actual posting before acting on suggestions.

Voyage provides whole-document resume/posting vectors, not semantic matches
between individual qualification and resume bullets. Local TF-IDF overlap helps
choose an outcome-feedback bullet relevant to the posting, but cannot establish
that the chosen bullet meets a qualification. A score such as 67 is compatible
with missing core qualifications, even when the recognized-skill count is full.
Salary alone is not used to infer seniority or disqualify a candidate.

Ruby and context-specific Go recognition improve displayed evidence coverage;
they do not make the vocabulary exhaustive or recalculate historical scores.
Saved score versions and original recognized-keyword counts remain available.

A complete qualification feature would need heading-aware bullet extraction,
required/preferred provenance, compatible bullet embeddings, evidence thresholds,
and evaluation against labeled postings/resumes. It is not implemented here.

## Performance and project claims

The November 18 vector investigation records 17,198 eligible jobs at that time,
not a guaranteed current inventory. The recorded exact query took about 10.15 s;
warm HNSW query samples took 263–274 ms, while the first HNSW query took about
2.97 s. These are candidate-query observations, not end-to-end page or pasted
analysis latency promises. See [the original measurements](deployment/vector-index-investigation.md).

Pasted analysis can call Voyage, and its latency must be measured separately
before claiming “under 3 seconds.” Count tests with
`cd backend && python -m pytest --collect-only -q`; distinguish collected,
passing and skipped tests. Database and Storage policy tests need a disposable
migrated `TEST_DATABASE_URL`. A collection count is not a passing-test count.

The backend is Python/FastAPI; Node is used for frontend tooling. Resume parsing
is PyMuPDF plus rules, and embeddings use Voyage, not spaCy or RoBERTa. React and
TypeScript implement the frontend. Claude powers the resume editor. Building
that AI feature does not establish that an individual used AI coding tools.
`backend/Dockerfile` and `docker-compose.yml` provide container setup; they do not
prove deployment. The committed `.github/workflows/ci.yml` runs backend checks,
frontend checks, and production-image checks for pushes and pull requests targeting
`main` or `develop`. A committed workflow does not establish that the current PR
passed CI or that required checks are enabled in repository rulesets.

Resume bullets should describe only the contributor's own work. Repository
features, total test counts, team commits and sampled benchmarks do not prove
individual authorship. No personal resume PDF or attribution claims were edited
as part of this review.
