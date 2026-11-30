# coleheine.com — landing page

The front door at coleheine.com: name, a short bio, and three picture links
(LinkedIn, colesurfs, Photography Portfolio). One static page, white type on
one dark blue. Python 3 standard library only; nothing to install.

The photography site it links to lives in its own repo (`../web-portfolio`,
planned address portfolio.coleheine.com).

## Editing

| To change | Edit |
| --- | --- |
| The bio | `bio.md` — blank line = new paragraph, `*italics*`, `[text](https://link)` |
| Links, card titles, emails | `src/index.html` |
| Colours, type, layout | `src/style.css` (`--blue` at the top sets the whole page) |
| Card pictures | `src/assets/` |

Then preview and build:

```bash
python3 serve.py
```

opens the page at http://localhost:5455 and rebuilds on every reload.
`http://localhost:5455/?blue=rrggbb` tries another blue without editing
anything. In this local preview the Photography Portfolio card points at the
local photo site (port 5454); the built page points at the real address.

```bash
python3 build.py
```

writes the finished site to `docs/`. Commit `docs/` along with your edits —
it is what gets published.

When the blue changes, also update the `theme-color` meta tag in
`src/index.html` and run `python3 tools/make_icon.py '#rrggbb'` (the
photography repo has the same tool for its sidebar icon).

## Publishing (not switched on yet)

The repo is on GitHub as `cheine22/coleheine_web`, private until the page is
ready. Intended host: GitHub Pages, serving the `docs/` folder of the `main`
branch, with the custom domain coleheine.com. To do when ready: make the repo
public (a free GitHub account can only publish Pages from a public repo),
enable Pages for `main` / `docs`, set
the custom domain (GitHub adds a `docs/CNAME` file; `build.py` leaves it in
place), and point the domain's DNS at GitHub. Until then pushing only stores
the code; nothing is served.

## Layout

```
bio.md            the bio text
src/              index.html (template), style.css, assets/
build.py          src + bio.md -> docs/
serve.py          local preview on :5455
docs/             the built site (committed; published by GitHub Pages)
tools/            make_icon.py + cph-letters.png (browser-tab icon)
```
