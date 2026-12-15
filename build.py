#!/usr/bin/env python3
"""Build the landing page:  src/ + bio.md  ->  docs/

    python3 build.py

docs/ is the finished site (plain files, nothing to run) and is what GitHub
Pages publishes. Standard library only.
"""
import hashlib
import html
import os
import re
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")
OUT = os.path.join(ROOT, "docs")
SITE = "https://coleheine.com"
EXTRA_FILES = ("robots.txt", "sitemap.xml")

# Copies of the page with one more line under the bio. down.html is served by
# the Cloudflare Worker in cloudflare/ on the Mac mini's hosts while the mini is
# unreachable, so it loads everything from coleheine.com (GitHub Pages).
VARIANTS = {
    "down.html": "my self-hosted web server is currently down, so colesurfs and my portfolio "
                 "are currently down \u2014 repairs are in progress",
    "404.html": "That page doesn\u2019t exist. Here\u2019s my home page instead.",
}


def bio_html():
    """bio.md -> paragraphs. A deliberately tiny Markdown: blank line = new
    paragraph, *italics*, [text](link); HTML comments are notes."""
    with open(os.path.join(ROOT, "bio.md"), encoding="utf-8") as fh:
        text = re.sub(r"<!--.*?-->", "", fh.read(), flags=re.S)
    out = []
    for para in re.split(r"\n\s*\n", text):
        para = " ".join(para.split())
        if not para:
            continue
        para = html.escape(para, quote=False)
        para = re.sub(r"\[([^\]]+)\]\(((?:https?://|mailto:)[^\s)\"]+)\)", r'<a href="\2">\1</a>', para)
        para = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", para)
        out.append('<p class="bio">%s</p>' % para)
    return "\n  ".join(out)


def _stamp(match):
    """Add ?v=<content hash> to a local file reference so browsers refetch it when it changes."""
    attr, ref = match.group(1), match.group(2)
    path = os.path.join(SRC, ref)
    if not os.path.isfile(path):
        return match.group(0)
    with open(path, "rb") as fh:
        return '%s="%s?v=%s"' % (attr, ref, hashlib.sha256(fh.read()).hexdigest()[:8])


def variant(page, line):
    """The finished page, standalone at any address: absolute asset URLs, kept
    out of search results, with `line` under the bio."""
    page = re.sub(r'(href|src)="((?:assets/|style\.css)[^"]*)"', r'\1="%s/\2"' % SITE, page)
    csp_old = "img-src 'self' data:; style-src 'self' "
    assert csp_old in page, "update variant() to match the CSP in src/index.html"
    page = page.replace(csp_old, "img-src 'self' %s data:; style-src 'self' %s " % (SITE, SITE))
    page = re.sub(r'<link rel="canonical"[^>]*>\n', "", page)
    page = page.replace('<meta name="viewport"', '<meta name="robots" content="noindex">\n<meta name="viewport"', 1)
    nav = '  <nav class="links"'
    assert page.count(nav) == 1
    return page.replace(nav, '  <p class="notice">%s</p>\n\n%s' % (html.escape(line), nav))


def build():
    with open(os.path.join(SRC, "index.html"), encoding="utf-8") as fh:
        page = fh.read()
    page = page.replace("<!--bio-->", bio_html())
    page = re.sub(r'(href|src)="((?:assets/|style\.css)[^"?]*)"', _stamp, page)
    os.makedirs(OUT, exist_ok=True)
    keep = set(["index.html", "style.css", "assets", "CNAME", ".nojekyll"]) | set(EXTRA_FILES) | set(VARIANTS)
    for name in os.listdir(OUT):
        if name not in keep:
            path = os.path.join(OUT, name)
            shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page)
    for name, line in VARIANTS.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
            fh.write(variant(page, line))
    for name in ("style.css",) + EXTRA_FILES:
        shutil.copyfile(os.path.join(SRC, name), os.path.join(OUT, name))
    assets = os.path.join(OUT, "assets")
    if os.path.isdir(assets):
        shutil.rmtree(assets)
    shutil.copytree(os.path.join(SRC, "assets"), assets)
    open(os.path.join(OUT, ".nojekyll"), "w").close()      # tell GitHub Pages to serve the files as they are
    return page


if __name__ == "__main__":
    build()
    print("built docs/")
