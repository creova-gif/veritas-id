# VeritasID Brand Guidelines

Version 1.0 · 2026-12-01

VeritasID proves whether media, voice, and agent requests come from a verified
human or an authorized AI agent. The identity is **dark-first "phosphor/
blacksite"** — void surfaces, blueprint grids, mono annotations — precise and
calm under pressure, like a well-run operations floor, not a startup flourish.

## 1. Positioning

- **Category:** cryptographic identity & internet trust infrastructure
- **Audience:** developers, security teams, newsroom tools, fintech KYC
- **Personality:** exact, forensic, unhurried. We state verdicts; we do not hype.
- **Tagline:** *"Prove what's real."*
- **One-liner:** *VeritasID verifies the origin of media, voice, and agents —
  cryptographic provenance plus multi-modal deepfake scoring behind one API.*

## 2. Logo

### The mark
A seal containing a **verified V** — the left arm of the V resolves into the
left stroke of a checkmark, and a small signal badge carries an explicit check.
It must never be redrawn, rotated, outlined differently, or combined with other
marks.

| File | Use |
|---|---|
| `veritas-mark.svg` | Full color, light backgrounds |
| `veritas-mark-mono.svg` | Single-color reproduction (ink on light) |
| `veritas-mark-reverse.svg` | Dark surfaces |
| `veritas-primary.svg` | Horizontal lockup, light backgrounds |
| `veritas-primary-reverse.svg` | Horizontal lockup, dark backgrounds |
| `veritas-stacked.svg` | Square formats, avatars, document covers |
| `favicon.svg` | Browser/app icon (16–512px) |

### Clear space & minimum size
- Clear space = the height of the "V" stroke (≈ the badge radius) on all sides.
- Minimum digital size: mark 24px, primary lockup 120px wide.
- Minimum print size: mark 10mm, lockup 30mm wide.

### Don'ts
- No gradients, shadows, outlines, or strokes added to the mark.
- No recoloring outside the approved palette (ink seal, signal glyph/badge,
  paper check).
- Never place the full-color mark on busy imagery without a paper plate.
- Never set the wordmark in a typeface other than Space Grotesk.

## 3. Color

Full token values live in `../tokens/tokens.json` and `../tokens/tokens.css`.

| Role | Token | Hex | Usage |
|---|---|---|---|
| Ink | `ink.900` | `#060A12` | Primary text, seals, dark surfaces |
| Paper | `paper.100` | `#F6F4EE` | Page background, inverse text |
| Signal | `signal.500` | `#E8A820` | Verified/valid, primary accent |
| Caution | `caution.500` | `#D97A1F` | Review, partial trust |
| Alert | `alert.600` | `#B3261E` | Invalid, tampered, errors |

**Verdict semantics (API-aligned, do not repurpose):**
`valid` → signal · `invalid_signature`/`untrusted_signer` → alert ·
`no_manifest`/`unsupported_format`/`parse_error` → neutral ink ·
reserved `trust_score` bands → signal (high) / caution (review) / alert (low).

Rules: ink-on-paper for body copy; signal is an accent, never body text at
small sizes; alert is reserved for genuine failures — never decorative.

## 4. Typography

| Role | Family | Use |
|---|---|---|
| Display | Space Grotesk 600 | Headlines, cover titles, pull quotes |
| Sans | Inter 400–700 | UI, body, navigation |
| Mono | JetBrains Mono 400–500 | Code, API fields, verdicts, labels, data |

- Headlines: Space Grotesk, `--leading-tight`, sentence case (not all-caps).
- Eyebrows/labels: JetBrains Mono, uppercase, `letter-spacing: 0.12em`, `--text-caption`.
- Body: Inter, `--leading-normal`, max measure ~65ch.
- Numbers, hashes, verdicts, endpoints: always JetBrains Mono.

## 5. Layout & grid

- 12-column grid, `--content-max` 72rem, gutters `clamp(1rem,4vw,2rem)`.
- Spacing on the 4pt scale (`--space-*`); section rhythm `--space-24` desktop.
- Radius: `--radius-md` for cards/inputs, `--radius-lg` for hero panels only.
- Borders over shadows: 1px `ink.200` rules; shadows only on floating UI.
- Motion: `--dur-fast`/`--dur-base` with `--ease-out`; no bounce, no parallax.

## 6. Imagery & iconography

- Photography: desaturated, high-contrast documentary stills; no stock "hacker"
  neon. Prefer texture, documents, seals, lab instrumentation.
- Iconography: 1.5px stroke geometric icons, ink or signal only.
- Data visuals: mono labels, signal/caution/alert semantics, thin rules.

## 7. Voice & tone

See `voice-and-tone.md`. Short version: forensic confidence. Verdicts first,
qualifiers second. Never "revolutionary", "seamless", or "AI-powered".

## 8. Accessibility

- WCAG 2.2 AA minimum: ink-900 on paper-100 ≈ 15:1; signal-500 on paper ≈ 4.6:1
  (large text/UI only); body links use ink-900 with signal underline.
- Verdict colors are always paired with text labels — never color alone.
- Focus ring: 2px signal-500 offset 2px. Respect `prefers-reduced-motion`.

## 9. File index

```
brand/
├── tokens/tokens.json      # canonical tokens (W3C DTCG format)
├── tokens/tokens.css       # CSS custom properties for web/print
├── logo/                   # SVG masters (see §2 table)
├── guidelines/             # this file + voice-and-tone.md
└── print/                  # print-ready HTML → PDF collateral
site/                       # marketing site + interactive verify demo
```
