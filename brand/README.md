# Brand

VeritasID identity system — "phosphor/blacksite security-tech" direction (ADR-0003).

**Canonical design surface:** [Paper — "VeritasID — Brand Identity Kit"](https://app.paper.design/file/01M8S978HNXG6ZNN0MJ86GGXXA)
(6 pages: brand identity, print collateral, web, strategy/systems, launch assets, product UI).
The files here are the code-ready exports of that system — keep tokens in sync.

- `tokens/tokens.json` — canonical design tokens (color, type, space, motion)
- `tokens/tokens.css` — CSS custom properties for web/print
- `logo/` — SVG masters: mark, primary/stacked lockups, mono/reverse, favicon
- `guidelines/brand-guidelines.md` — full usage rules
- `guidelines/voice-and-tone.md` — copy rules and verdict language
- `print/` — print-ready HTML + rendered PDFs
  - `brand-book.html` / `brand-book.pdf` — 8-page identity book (A4)
  - `letterhead.html` / `letterhead.pdf` — A4 letterhead
  - `business-cards.html` / `business-cards.pdf` — 90×55mm front/back

Web surface lives in `../site/` (static, no build step). Regenerate print PDFs:

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  --headless --disable-gpu --no-pdf-header-footer \
  --print-to-pdf=brand/print/brand-book.pdf \
  "file://$PWD/brand/print/brand-book.html"
```
