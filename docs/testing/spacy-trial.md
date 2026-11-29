# Local spaCy trial — November 19, 2026

## Production rollout — November 25, 2026

spaCy is now the production skill extractor, pinned in `requirements.txt` and
included in Docker and CI. Analysis, recommendations, skill overlap and
requirement evidence share the same canonical vocabulary and alias-aware spans.
The English blank tokenizer, `PhraseMatcher`, and narrow token-context rules for
Go require no model download or external API. Matcher configuration is cached;
resume and job inputs are not cached or logged by the extractor.

New scores use `spacy-phrases-v1-keyword40-tfidf30-semantic30-v2` or the semantic
fallback `spacy-phrases-v1-keyword60-tfidf40-v2`. Weights remain 40/30/30 or 60/40.
Existing saved scores, versions and embeddings are preserved. Requirement and
keyword evidence is computed from the currently stored text on read. Score bands
remain similarity display bands; the broader vocabulary is not a calibrated
measure of qualification. Structural PDF/section/date/degree checks still use
regex where appropriate.

The results below document the earlier offline experiment. That experiment
changed both the vocabulary and matching method, so it did not isolate spaCy's
contribution or establish an accuracy improvement. The comparison script now
labels its two outputs `legacy_regex` and `production_spacy`; its old regex
implementation lives only in the offline script, excluded from the runtime image.

## Run it

From `backend/`:

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q tests/test_nlp_analyzer.py
python -m scripts.compare_skill_matchers --cosine 0.6
python -m scripts.compare_skill_matchers --resume-file resume.txt --job-file posting.txt --cosine 0.5926
```

Without files, the script uses two explicitly synthetic examples. Files must
contain UTF-8 plain text. The script makes no database or external API calls.
`--cosine` supplies the same existing semantic value to both scorers; it does
not generate an embedding. Omit it to compare the 60/40 keyword/TF-IDF fallback.
Inputs must be paired and empty/unscoreable text is rejected by the shared scorer.

For the original Figma example, private extracted inputs and comparison JSON
are saved locally in `.release-private/spacy-trial/`, excluded from Git. From
`backend/`, substitute `../.release-private/spacy-trial/resume.txt` and
`../.release-private/spacy-trial/posting.txt` above to reproduce it. These files
are not part of a fresh checkout; do not publish them with source or logs.

spaCy 3.8.18 is pinned in the runtime requirements file. The tokenizer is
`spacy.blank("en")` with a case-insensitive `PhraseMatcher`; no trained model
download is needed. This is dictionary phrase matching, not trained entity
extraction or a semantic model. See the official
[blank-pipeline documentation](https://spacy.io/usage/models/) and
[PhraseMatcher API](https://spacy.io/api/phrasematcher).

## Corrections and coverage

- Removed bare `c` and `assembly` patterns and the `torch` alias; C++/C# no
  longer imply C, and assembly-line/flashlight prose does not imply programming.
- Prefer complete matched product phrases: GitHub Copilot does not imply GitHub;
  an independently mentioned GitHub repository still counts.
- Added explicit aliases including plural REST/RESTful APIs and a 56-skill
  trial vocabulary covering Express, Spring, PHP, MariaDB, JWT, bcrypt, Postman,
  Svelte, Go, Ruby and WebAssembly. Ordinary Express/Spring/Go prose is excluded.
  Go has narrow language-list/work-context rules in addition to phrase aliases.
- Import and tokenizer initialization are lazy and cached. Importing the module
  alone does not import spaCy. The dependency is now mandatory at runtime and
  extraction tests no longer skip when it is missing.
- Fixed `_normalize_text`'s misplaced docstring.

Eighteen regression cases cover matching/false positives, aliases, input
validation, import safety and unchanged 40/30/30 or fallback 60/40 weighting.
The full backend suite with spaCy installed passed **252 tests**, with the same
16 database-dependent tests skipped because `TEST_DATABASE_URL` was unset.
`pip check` reported no broken dependencies. These counts describe the original trial run; production verification is run
again after the rollout changes.

## Comparison results

The previously shared original Figma analysis was read by its specific UUID in
a read-only database transaction. Text stayed on this machine. The recorded
semantic score, 59.26, was held fixed using cosine 0.5926 for both scorers.

| Measure | Current regex | spaCy trial |
| --- | --- | --- |
| Resume skills detected | 13 | 25 |
| Posting skills detected | 5 | 9 |
| Matching posting skills | 5 | 5 |
| Keyword coverage | 100 | 55.56 |
| TF-IDF | 31.85 | 31.85 |
| Semantic score | 59.26 | 59.26 |
| Overall score | 67.33 | 49.56 |

Extra detected posting terms were GitHub Copilot, Go, Ruby and WebAssembly.
Added resume terms included CSS, HTML, GitHub, MongoDB, REST API, Express, PHP,
MariaDB, JWT, bcrypt, Postman and Svelte. None of the original 13 resume skills
were lost. This measures extraction differences on one pair, not accuracy on a
labeled evaluation set. The vocabulary/aliases changed alongside the tokenizer;
the result does not isolate spaCy itself as the cause of every improvement.

In the synthetic alias example, coverage rose from 25 to 100 because Python3,
Postgres, JS and RESTful APIs were recognized. In the synthetic additional-gap
example, coverage fell from 100 to 50 because Ruby and WebAssembly were counted.
Both directions are expected; the purpose is recognition, not increasing scores.

One real-pair timing sample was 16.5 ms for baseline scoring and 19.21 ms for
trial scoring, after an 822 ms one-time tokenizer initialization. This is not a
load test or a page latency benchmark; do not infer production performance.

## Remaining extraction limitations

The trial does not understand required versus preferred skills, alternatives,
proficiency or full qualification bullets. A missing Copilot term does not mean
the applicant fails a requirement allowing several AI tools. All recognized
terms still receive equal keyword weight. The 49.56 is an experimental score,
not a validated measure of qualification, and existing score-band thresholds
have not been calibrated for the larger vocabulary.

Production now uses one shared extractor for scoring, recommendations, skill
overlap and requirement evidence, with alias-aware excerpts and new scoring
versions. Broader labeled precision/recall evaluation and score-band calibration
remain future work; the original single-pair comparison is not that evaluation.
