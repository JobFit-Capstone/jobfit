# User stories

| ID | As a job seeker, I want to… | Acceptance criteria | FR |
| --- | --- | --- | --- |
| US-01 | Create an account | Supabase registration/Google flow handles configured verification and creates an account profile. | 01 |
| US-02 | Sign in securely | Valid sessions access owned data; invalid/expired tokens are rejected. | 02 |
| US-03 | Upload my PDF | Valid PDFs produce a resume ID; invalid/oversized/textless files show an error; PDF storage success/failure is visible. | 03 |
| US-04 | Inspect extracted information | Sections, skills, education, experience, and projects are shown when recognizable. | 04 |
| US-05 | See strengths and improvements | Findings include specific evidence when detected and do not invent qualifications. | 05 |
| US-06 | Choose a target job | I can select a posting or paste a valid title/description; career-field selection is not offered. | 06 |
| US-07 | Understand job requirements | Recognized skills, degree levels, and years show priorities and evidence statuses. | 07 |
| US-08 | Compare meaning as well as keywords | Both paths support compatible embeddings; pasted analysis remains available with null semantic score and 60/40 weighting when vectors are unavailable. | 08 |
| US-09 | Receive a consistent score | Comparable vectors use 40/30/30; the pasted-analysis 60/40 fallback is saved with a distinct scoring version. | 09 |
| US-10 | Inspect missing terms | Matched/missing vocabulary terms show posting/resume excerpts where available. | 10 |
| US-11 | Improve my resume | I can read rule-based guidance and optionally ask Claude for truthful edits. | 11 |
| US-12 | Find relevant openings | Search and feeds show shared available jobs with source/apply links and provider notices. | 12 |
| US-13 | Receive personalized recommendations | For You uses the active resume I choose on my profile (else my newest) and displays ranked candidates or clear empty/error states. | 13 |
| US-14 | Compare one chosen job | Selecting a posting/resume creates a detailed exact-pair analysis. | 14 |
| US-15 | Revisit results | History and analysis detail show only my saved comparisons. | 15 |
| US-16 | Tailor and save a new version | Selected jobs prefill tailoring; general cleanup stays available; edits can be reviewed/undone/exported and saved without replacing the original. | 16 |
