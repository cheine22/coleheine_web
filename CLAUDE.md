# coleheine.com landing page

Cole's front-door page: one static HTML page built from `src/` + `bio.md`
into `docs/`. Split out of the photography repo (`../web-portfolio`) on 2026-11-29; see
README.md. Both live in the plain folder `~/coleheine.com` beside Cole's
other site repos. The other sites run on the Mac mini; this page is served
by GitHub Pages, not the mini. **This repo is public**: no machine paths,
hostnames other than surfreport / portfolio, or secrets.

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
- **`docs/down.html` and `docs/404.html`** are copies of the page that
  `build.py` makes (`VARIANTS`): one extra line under the bio, `noindex`, and
  every file loaded from `https://coleheine.com`. `down.html` is what visitors
  see on surfreport / portfolio while the Mac mini is down, served by the
  Cloudflare Worker in `cloudflare/` (setup, plus the old-Adobe-URL redirects
  and Search Console, in `cloudflare/README.md`). The Worker needs the page
  live on GitHub Pages, so the landing page must not move to the mini.
- **Cloudflare Web Analytics stays on** (Cole's choice, 2026-12-16). The edge
  injects its beacon, so the CSP in `src/index.html` allows
  `script-src https://static.cloudflareinsights.com` and
  `connect-src https://cloudflareinsights.com`; keep both when the CSP changes.
- **Link previews show only the CPH icon** (Cole's choice): no `og:image`,
  an `apple-touch-icon`, and every `<img>` on the page keeps `alt=""`.
  Without `og:image`, Apple's LinkPresentation (iMessage) takes the first
  `<img>` that has alt text as a large preview, so the headshot came up.
- The colesurfs card image is a capture of his dashboard's wind map (21 Oct
  2026, 11 AM, zoom 6 centred 39.28, -69.95) that he chose himself.
- GitHub: `cheine22/coleheine_web`, public since 2026-12-15 so GitHub Pages
  can serve it (the local folder is still named `coleheine-landing`). Pages
  publishes `main` / `docs/`, so a push to `main` is a deploy. DNS cutover
  from Adobe: `cloudflare/README.md`. Push only when asked.
