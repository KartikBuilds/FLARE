# Phase 5 UI design

**Subject:** a local triage tool that answers "can funds get permanently stuck in this
Solidity contract, and where?" **Audience:** Solidity developers and reviewers running FLARE
on their own machine. **Primary job:** paste or upload a contract, then see which of the five
fund-lock categories it hits, where, and what to change.

## Tokens

| Token | Light | Dark | Role |
|---|---|---|---|
| Paper / ink | White `#FFFFFF` / Black `#000000` | Black `#000000` / White `#FFFFFF` | page and text (official palette) |
| Accent | Violet `#7D39EB` | Lime `#C6FF33` | links, focus ring, actions (official palette) |
| Highlight | Lime `#C6FF33` behind black text | same | "None found" chip, sandbox OK badge (official palette) |
| High (functional) | `#B3261E` on `#FBE4E2` | `#FF8F86` on `#3A1513` | High severity |
| Medium (functional) | `#8A5A00` on `#F8ECD4` | `#E6B85C` on `#33270C` | Medium severity, warnings |

Severity colours are functional, not brand, and never the only signal. Contrast is checked by
`frontend/tests/palette.test.ts`. Lime is never used as text on white (1.18:1).



**Type:** Atkinson Hyperlegible (body and headings; designed for legibility, bundled locally
through Fontsource, OFL) and JetBrains Mono only for things that are code: the source editor,
rule IDs, identifiers, hashes. Scale 1.25 (14, 16, 20, 25, 31, 39 px). Sentence case
throughout; no all-caps labels.

## Layout

Left-aligned single column, text measure 68ch, results widen to 1080px.

```
┌ FLARE  Scan  Recommendations  Benchmark  About ─── sandbox: strict ✓ ┐
│                                                                      │
│ Can funds get stuck in this contract?                                │
│ [ file name .sol ] [ Upload .sol ]                                   │
│ ┌ source editor (mono) ─────────────────────────────────────────┐  │
│ └────────────────────────────────────────────── 1,204 / 3,000 lines ┘ │
│ [ Run scan ]                                                         │
└──────────────────────────────────────────────────────────────────────┘
Result
│ Locked.sol — High            complete · solc 0.8.24 · 1.9 s          │
│ ┌LD──┬WF──┬MR──┬ST──┬TL──┐  ← the lock strip (memorable element)   │
│ │ 0  │ 0  │ 1H │ 0  │ 1M │                                          │
│ └────┴────┴────┴────┴────┘                                          │
│ Findings (2)  ▸ FL-MR-001 Missing Recovery · High · lines 4–9        │
│ Not classified (n) · Not checked · Analyzer runs · Sandbox · Export  │
```

**The lock strip** is the one bold element: the five categories as five joined
compartments, each showing the count and highest severity found there. It is the category
breakdown the spec requires, shaped like the compartments of a vault so "where" reads at a
glance. Everything else stays quiet: hairline separators only between real groups, one
radius (4px) for inputs and buttons, no shadows, no gradients.

## Motion

One moment: when a result arrives, the strip compartments fill left to right (300 ms
total). Disabled under `prefers-reduced-motion`. Nothing else animates except the busy
indicator while a scan runs.

## States (each has copy and a test)

- Idle, file too large / too many lines / wrong extension (blocked before sending).
- Scanning (elapsed seconds, cancel not offered: the API is synchronous and cancelling the
  request would not stop the server-side scan; the copy says so).
- Complete with findings; complete with none found ("No fund-lock pattern found. This is not
  a guarantee the contract is safe."); failed (COMPILE_FAILED, ANALYZER_FAILED,
  UNSUPPORTED_COMPILER); incomplete (TIMEOUT). Failed and incomplete show no level.
- 413/422 input errors, 429 busy, 503 sandbox unavailable (lists missing controls),
  500 internal (shows request ID), network failure.
- Benchmark unavailable; result not found; invalid result link.

## Copy rules

Actions say what happens: "Run scan", "Download PDF". Errors say what happened and what to
do. Never "safe", "secure" or "audited" for a result.
