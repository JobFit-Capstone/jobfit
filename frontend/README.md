# JobFit frontend

React/TypeScript with Vite, React Router, Tailwind CSS, and Supabase Auth/Storage.
See the [root README](../README.md) for backend/schema setup and data handling.

Create `.env.local` with `VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, and the project's
public `VITE_SUPABASE_ANON_KEY`. Do not add database or provider secrets here.

```sh
npm install
npm run dev
npm test
npm run lint
npm run build
```

`npm test` runs Node utility tests and Vitest/React Testing Library DOM tests.
`npm run test:unit` and `npm run test:ui` run them separately. The test DOM replaces
layout observers and mocks API boundaries; provider calls are not made.

Coverage includes request deduplication, document edit/review/restoration,
job-aware tailoring defaults, saved-job mentions, editor job IDs in requests,
pasted/selected analysis submission, failure/retry, and empty-resume states.
These tests do not constitute a real browser end-to-end suite. Run the
[manual acceptance checklist](../docs/testing/test-plan.md) in staging for OAuth,
Storage policies, actual PDFs, provider credentials, and cross-page workflows.

Main routes are `/upload`, `/jobs`, `/jobs/:id`, `/analyze`, `/analyses/:id`,
`/history`, `/saved`, `/documents`, and `/documents/:id/edit`. Protected routes
require a Supabase session. Both analysis entry paths use the backend's shared
40/30/30 scorer when vectors are comparable. Pasted jobs fall back to 60/40
keyword/TF-IDF and a null semantic score when vectors are unavailable. The editor uses Claude
through backend SSE; no provider API key is exposed to the browser.
