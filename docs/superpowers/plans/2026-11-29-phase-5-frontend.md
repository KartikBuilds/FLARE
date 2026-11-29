# Phase 5 — Frontend Implementation Plan

> Executed inline (superpowers:executing-plans) by the builder session; one independent
> gate review of the whole branch at the end (qa-security-validation, different model).

**Goal:** A local web interface over the verified Phase 4 API that runs real scans and shows
real results, measured benchmark numbers and rule-backed recommendations.

**Architecture:** Local-first (D-01). A static single-page app (Vite + React + TypeScript)
is built into `flare/web/dist/` and served by the same FastAPI process under `/ui/`, so the
browser talks to the API on the same origin (no CORS, no second server). Three read-only
endpoints are added for data the UI needs: `GET /benchmark`, `GET /recommendations`,
and `format=pdf` on the existing report endpoint.

**Tech stack:** React 18, TypeScript, Vite, Vitest + Testing Library (unit), plain CSS with
design tokens (no CSS framework), fpdf2 for server-side PDF. All free/open source, pinned
exactly (`==` in pyproject, exact versions in package.json plus a lockfile).

**Spec:** README §8 Phase 5 (scope and exit criteria), FR-01, FR-02, FR-06–FR-09;
`docs/api/CONTRACT.md`; DECISIONS D-01, D-11, D-14–D-17.

## Global constraints

- No mock, sample or hard-coded findings or metrics. Benchmark figures come only from
  `benchmark/results/<label>/metrics.json`, which the frozen pipeline generated.
- The UI does not decide whether a finding is valid; it shows what the API returned.
- Failed or incomplete scans never show a level or a "clean" message.
- Source and analyzer output are rendered as text only (no `dangerouslySetInnerHTML`,
  no Markdown rendering of tool output).
- Submitted source is not kept by the UI after the request (no localStorage of source).
- No numeric risk score (SD-01).

## Rulings (builder decisions, open to owner override)

1. Branch base: `phase-5-frontend` is cut from `phase-2-4-closure` (PR #1, gate PASS) because
   `main` does not yet contain Phases 1–4 and merging is the owner's action. Once PR #1 is
   merged, this branch rebases cleanly onto `main`. Cost if wrong: one rebase.
2. FR-10 (fetch by contract address) is out of the release scope: it needs outbound network
   access to a third-party explorer, which the approved local-first architecture (D-01)
   and the sandbox posture exclude. Recorded as D-18. Cost if wrong: a later feature.
3. FR-07 PDF is generated server-side from the stored record only (same data as the
   Markdown report), so it "matches stored result data" by construction and is testable.
4. FR-09 recommendations are the versioned rule catalogue (`flare/rules.py`), each linked
   to its pattern in `research/patterns.md` (the RO5 research output). No extra prose.
5. `/` keeps returning the JSON service description (contract unchanged); the UI lives at `/ui/`.
6. The built UI is not committed; `npm run build` writes it. When it is missing, `/ui/`
   returns a 404 envelope that says how to build it.

## Tasks

1. Backend: `GET /recommendations` (rule catalogue), `GET /benchmark` (labels + metrics,
   404 `BENCHMARK_UNAVAILABLE` if none), `format=pdf`, `/ui` static serving, security
   headers (CSP, nosniff, no-referrer, frame-ancestors none). Tests in
   `tests/test_phase5_api.py`; update the old "returns 404" assertions in `tests/test_api.py`.
2. Frontend scaffold, API client with typed errors, routing (hash routes).
3. Scan page: paste or upload, client-side size/line/extension checks mirroring server
   limits (server stays authoritative), progress with elapsed time, all outcome states.
4. Result page: level, status, category breakdown over the five categories, findings with
   evidence and recommendation, unclassified output, not-checked list, analyzer coverage,
   sandbox status, disclaimer, exports (md/json/pdf).
5. Benchmark, Recommendations, About (privacy, limitations, not-a-security-audit) pages.
6. Unit tests for every state named in the exit criteria; XSS rendering test; build check;
   CI job `frontend`.
7. Docs: CONTRACT.md, RUNNING.md, KNOWN_LIMITATIONS.md, DECISIONS D-18/D-19.

## Review focus

1. A 200 response with `status: failed` must never render as "no issues".
2. Network failure / server down while scanning must show an error, not hang.
3. A finding description containing HTML must render as literal text.
4. A huge file must be rejected before upload with the same limits as the server.
5. Benchmark page with missing results must say so, not show zeros.
