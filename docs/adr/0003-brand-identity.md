# ADR-0003: VeritasID brand identity — "phosphor/blacksite" direction

- Status: Accepted (2026-12-01)
- Context: Wave 1 API is shipping; the venture needs a global-market identity —
  print collateral and a high-fidelity marketing surface — before external
  design-partner outreach (TASKS.md Wave 3). No prior brand assets existed.

## Decision

Adopt a single identity system under `brand/` + `site/`:

- **Aesthetic:** dark-first "phosphor/blacksite" security-tech — void ink
  surfaces, blueprint grid + registration-mark detailing, mono annotations;
  Space Grotesk display + Inter + JetBrains Mono; phosphor signal accent;
  verdict-semantic colors (signal/caution/alert) mapped 1:1 to the API
  verdict enum. Supersedes the earlier light editorial direction.
- **Mark:** a seal containing a "verified V" (V resolving into a check) with a
  signal badge; SVG masters in `brand/logo/`.
- **Tokens:** canonical W3C-style `brand/tokens/tokens.json` mirrored to CSS
  custom properties; print and web consume the same values.
- **Deliverables:** `site/` static marketing page (no build step, progressive
  enhancement, WCAG 2.2 AA) and `brand/print/` print-ready HTML rendered to PDF
  (brand book, letterhead, business cards).
- **Design surface:** the visual system is authored in Paper
  ("VeritasID — Brand Identity Kit",
  https://app.paper.design/file/01M8S978HNXG6ZNN0MJ86GGXXA) — 6 pages covering
  identity, print, web, strategy/motion, launch assets, and product UI. The
  repo's `brand/` + `site/` are code-ready exports; Paper tokens mirror
  `brand/tokens/tokens.json`.
- **Honesty constraint:** pricing and `trust_score` are labeled
  indicative/reserved — brand claims must match deferral status in
  PROJECT_SPEC.md and TASKS.md.

## Alternatives Considered

- **Pure dev-tool aesthetic (dark neon, mono-only):** adopted in revised form —
  the final direction *is* dark security-tech, tempered by Space Grotesk
  display type and phosphor (not neon) signal so it still reads credible to
  newsroom/fintech buyers and print.
- **Consumer-friendly gradient/3D:** rejected — undermines forensic credibility.
- **Buy a brand kit / agency:** deferred — open-core pre-launch budget;
  revisit if design-partner feedback demands a bespoke identity.

## Consequences & Failure Modes

- SVG wordmarks use `<text>` with font stacks — fine on web; for commercial
  print runs, outline text to paths before plate output.
- Google Fonts CDN means print PDFs embed subsetted fonts at render time;
  regenerate PDFs if fonts change.
- Site links to `../docs/THREAT_MODEL.md` and `../brand/` assume the repo
  structure; if `site/` is deployed standalone, copy assets or adjust paths.
- Verdict color semantics are contractual with the API enum — changing them
  requires updating `verdicts.py` docs, this ADR, and the site together.
