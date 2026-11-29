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


def build():
    with open(os.path.join(SRC, "index.html"), encoding="utf-8") as fh:
        page = fh.read()
    page = page.replace("<!--bio-->", bio_html())
    page = re.sub(r'(href|src)="((?:assets/|style\.css)[^"?]*)"', _stamp, page)
    os.makedirs(OUT, exist_ok=True)
    keep = set(["index.html", "style.css", "assets", "CNAME", ".nojekyll"])
    for name in os.listdir(OUT):
        if name not in keep:
            path = os.path.join(OUT, name)
            shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page)
    shutil.copyfile(os.path.join(SRC, "style.css"), os.path.join(OUT, "style.css"))
    assets = os.path.join(OUT, "assets")
    if os.path.isdir(assets):
        shutil.rmtree(assets)
    shutil.copytree(os.path.join(SRC, "assets"), assets)
    open(os.path.join(OUT, ".nojekyll"), "w").close()      # tell GitHub Pages to serve the files as they are
    return page


if __name__ == "__main__":
    build()
    print("built docs/")
