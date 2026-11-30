# coleheine.com landing page

Cole's front-door page: one static HTML page built from `src/` + `bio.md`
into `docs/`. Split out of the photography repo (`../web-portfolio`) on 2026-11-29; see
README.md. Both live in the plain folder `~/coleheine.com` beside `colesurfs`
and `anki-dashboard`.

## Rules

- **Standard library only**, system Python 3.9. No packages, no Node.
- **`docs/` is generated** by `build.py` and committed (GitHub Pages will
  publish it). Never hand-edit `docs/`; edit `src/` or `bio.md` and rebuild.
  `build.py` preserves `docs/CNAME` and `docs/.nojekyll`.
- **The look is settled:** always dark blue (`--blue`, currently `#1e2a4c`)
  with white type, Newsreader + Inter, three picture cards in the order
  LinkedIn, colesurfs, Photography Portfolio; footer pinned to the bottom of
  the screen on phones. Cole rejected a dark monospace version, a beige one,
  and anything busier (tags, research tables, GitHub link). Keep it spare.
- Paths in `src/index.html` are relative (`style.css`, `assets/…`) so the page
  works at a GitHub Pages project URL as well as the custom domain; `build.py`
  appends `?v=<hash>` to them.
- The colesurfs card image is a capture of his dashboard's wind map (21 Oct
  2026, 11 AM, zoom 6 centred 39.28, -69.95) that he chose himself.
- GitHub: `cheine22/coleheine_web` (private since 2026-11-29 at Cole's request,
  until he is sure the page is ready; do not make it public unless asked. The
  local folder is still named `coleheine-landing`). GitHub Pages is NOT enabled and DNS still points at
  Adobe — do not enable Pages or touch DNS unless asked. Push only when asked.
