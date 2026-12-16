#!/usr/bin/env python3
"""Edit the landing page's text in the browser:  python3 edit.py  ->  http://localhost:5456

The page appears as it will look, with every piece of text editable in place.
Save (button or Cmd/Ctrl+S) writes the changes back to the source files and
rebuilds docs/:

  * the bio paragraphs     -> bio.md          (italics and links kept as *…* and [text](url))
  * everything else        -> src/index.html  (name, card titles and captions, footer)

Nothing is committed or pushed. Local only; standard library only.
"""
import hashlib
import html
import json
import mimetypes
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

import build

PORT = int(os.environ.get("LANDING_EDIT_PORT", "5456"))
BIO = os.path.join(build.ROOT, "bio.md")
INDEX = os.path.join(build.SRC, "index.html")

# An element whose whole content is plain text, e.g. <strong>LinkedIn</strong>.
LEAF = re.compile(r"<(h1|h2|h3|p|strong|em|span|a|li|small)(\s[^>]*)?>([^<]*[^<\s][^<]*)</\1>")


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def digest(*paths):
    h = hashlib.sha256()
    for p in paths:
        h.update(read(p).encode("utf-8"))
    return h.hexdigest()[:16]


def body_span(src):
    start = src.index("<body")
    return start, src.index("</body>", start)


def mark_leaves(src):
    """Tag each plain-text element in <body> with data-ek="<n>" (preview only)."""
    start, end = body_span(src)
    counter = [0]

    def tag(m):
        n = counter[0]
        counter[0] += 1
        attrs = m.group(2) or ""
        return '<%s%s data-ek="%d">%s</%s>' % (m.group(1), attrs, n, m.group(3), m.group(1))

    return src[:start] + LEAF.sub(tag, src[start:end]) + src[end:]


def apply_leaves(src, edits):
    """edits: {"<n>": "new text"} -> src with those leaves' text replaced."""
    start, end = body_span(src)
    counter = [0]
    changed = [0]

    def sub(m):
        n = str(counter[0])
        counter[0] += 1
        if n not in edits:
            return m.group(0)
        new = " ".join(edits[n].split())
        if not new or new == " ".join(html.unescape(m.group(3)).split()):
            return m.group(0)
        changed[0] += 1
        return "<%s%s>%s</%s>" % (m.group(1), m.group(2) or "", html.escape(new, quote=False), m.group(1))

    out = src[:start] + LEAF.sub(sub, src[start:end]) + src[end:]
    return out, changed[0]


def apply_bio(md_paragraphs):
    """Keep bio.md's leading comment block, replace the text after it."""
    text = read(BIO)
    m = re.match(r"\s*(<!--.*?-->\s*)", text, flags=re.S)
    head = m.group(1).rstrip() + "\n\n" if m else ""
    paras = [" ".join(p.split()) for p in md_paragraphs]
    paras = [p for p in paras if p]
    new = head + "\n\n".join(paras) + "\n"
    if new == text:
        return 0
    write(BIO, new)
    return 1


def editor_page():
    """The built page, with leaves tagged, the bio wrapped, and the editor added."""
    src = read(INDEX)
    page = mark_leaves(src).replace(
        "<!--bio-->", '<div id="__bio" data-bio>%s</div>' % build.bio_html())
    page = re.sub(r'(href|src)="((?:assets/|style\.css)[^"?]*)"', build._stamp, page)
    # The page's CSP would block the editor's requests and styles; drop it here only.
    page = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>\n?', "", page)
    page = page.replace("</head>", '<link rel="stylesheet" href="/__editor.css">\n</head>')
    page = page.replace(
        "</body>",
        '<script>window.__EDIT_VERSION=%s;</script>\n<script src="/__editor.js"></script>\n</body>'
        % json.dumps(digest(BIO, INDEX)))
    return page


EDITOR_CSS = r"""
#__bar { position: fixed; top: 12px; left: 50%; transform: translateX(-50%); z-index: 1000;
  display: flex; align-items: center; gap: 8px; padding: 8px 10px 8px 14px; border-radius: 10px;
  background: #fff; color: #1e2a4c; font: 500 13px/1 -apple-system, BlinkMacSystemFont, "Inter", sans-serif;
  box-shadow: 0 6px 24px rgba(0,0,0,.35); white-space: nowrap; }
#__bar .status { min-width: 150px; color: #5a6380; }
#__bar .status.dirty { color: #a15c00; }
#__bar .status.ok { color: #1f7a3d; }
#__bar .status.err { color: #b3261e; }
#__bar button { font: inherit; border: 1px solid #cfd4e2; background: #f5f6fa; color: #1e2a4c;
  border-radius: 7px; padding: 6px 10px; cursor: pointer; }
#__bar button:hover { background: #e9ecf4; }
#__bar button.primary { background: #1e2a4c; border-color: #1e2a4c; color: #fff; }
#__bar button.primary:disabled { opacity: .45; cursor: default; }
#__bar .sep { width: 1px; align-self: stretch; background: #e1e4ee; margin: 0 2px; }
body { padding-top: 40px; }
[contenteditable] { outline: 1px dashed rgba(255,255,255,.22); outline-offset: 3px; border-radius: 2px; cursor: text; }
[contenteditable]:hover { outline-color: rgba(255,255,255,.5); }
[contenteditable]:focus { outline: 1px solid rgba(255,255,255,.85); }
#__bio .bio { outline: 0; }
.card { cursor: default; }
.card:hover, .card:focus-visible { transform: none; }
"""

EDITOR_JS = r"""
(function () {
  var version = window.__EDIT_VERSION, dirty = false;
  var bio = document.getElementById('__bio');
  var leaves = Array.prototype.slice.call(document.querySelectorAll('[data-ek]'));

  bio.contentEditable = 'true';
  leaves.forEach(function (el) { el.contentEditable = 'true'; el.spellcheck = true; });

  // Bar
  var bar = document.createElement('div');
  bar.id = '__bar';
  bar.innerHTML = '<span class="status">Click any text to edit</span>' +
    '<span class="sep"></span>' +
    '<button type="button" data-act="italic" title="Italic (bio only), Cmd+I"><em>I</em></button>' +
    '<button type="button" data-act="link" title="Link (bio only), Cmd+K">Link</button>' +
    '<button type="button" data-act="revert" title="Discard unsaved edits">Revert</button>' +
    '<button type="button" class="primary" data-act="save" disabled title="Cmd+S">Save</button>';
  document.body.appendChild(bar);
  var status = bar.querySelector('.status'), saveBtn = bar.querySelector('[data-act=save]');

  function setStatus(text, cls) { status.textContent = text; status.className = 'status' + (cls ? ' ' + cls : ''); }
  function markDirty() { dirty = true; saveBtn.disabled = false; setStatus('Unsaved changes', 'dirty'); }

  document.addEventListener('input', function (e) {
    if (e.target.closest && e.target.closest('[contenteditable]')) markDirty();
  });

  // Editing inside links must not follow them.
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a');
    if (a && !bar.contains(a)) e.preventDefault();
  }, true);

  // Plain-text paste only.
  document.addEventListener('paste', function (e) {
    if (!(e.target.closest && e.target.closest('[contenteditable]'))) return;
    e.preventDefault();
    var t = (e.clipboardData || window.clipboardData).getData('text/plain');
    document.execCommand('insertText', false, t);
  });

  // Single-line fields: Enter does nothing (except in the bio, where it starts a paragraph).
  leaves.forEach(function (el) {
    el.addEventListener('keydown', function (e) { if (e.key === 'Enter') e.preventDefault(); });
  });

  function inBio() {
    var s = window.getSelection();
    return s.rangeCount && bio.contains(s.anchorNode);
  }
  function italic() { if (inBio()) { document.execCommand('italic'); markDirty(); } }
  function link() {
    if (!inBio()) return;
    var s = window.getSelection(), node = s.anchorNode, a = node && (node.nodeType === 1 ? node : node.parentElement).closest('a');
    if (a) {
      var url = prompt('Link address (leave empty to remove the link):', a.getAttribute('href'));
      if (url === null) return;
      if (url.trim()) a.setAttribute('href', url.trim());
      else { var r = document.createRange(); r.selectNodeContents(a); s.removeAllRanges(); s.addRange(r); document.execCommand('unlink'); }
      markDirty(); return;
    }
    if (s.isCollapsed) { alert('Select the words to link first.'); return; }
    var range = s.getRangeAt(0);
    var u = prompt('Link address (https://… or mailto:…):', 'https://');
    if (!u || !/^(https?:\/\/|mailto:)\S+$/.test(u.trim())) return;
    s.removeAllRanges(); s.addRange(range);
    document.execCommand('createLink', false, u.trim());
    markDirty();
  }

  // DOM -> bio.md's tiny Markdown
  function md(node) {
    var out = '';
    node.childNodes.forEach(function (c) {
      if (c.nodeType === 3) { out += c.nodeValue; return; }
      if (c.nodeType !== 1) return;
      var tag = c.tagName;
      if (tag === 'BR') { out += ' '; return; }
      var inner = md(c);
      if (!inner.trim()) { out += inner; return; }
      if (tag === 'EM' || tag === 'I') out += '*' + inner + '*';
      else if (tag === 'A' && c.getAttribute('href')) out += '[' + inner + '](' + c.getAttribute('href') + ')';
      else out += inner;
    });
    return out;
  }
  function bioParagraphs() {
    var paras = [], loose = '';
    bio.childNodes.forEach(function (c) {
      if (c.nodeType === 1 && /^(P|DIV)$/.test(c.tagName)) {
        if (loose.trim()) paras.push(loose); loose = '';
        paras.push(md(c));
      } else if (c.nodeType === 3) loose += c.nodeValue;
      else if (c.nodeType === 1) loose += md({ childNodes: [c] });
    });
    if (loose.trim()) paras.push(loose);
    return paras.map(function (p) { return p.replace(/\s+/g, ' ').trim(); }).filter(Boolean);
  }

  function save() {
    if (!dirty) return;
    var leavesOut = {};
    leaves.forEach(function (el) { leavesOut[el.getAttribute('data-ek')] = el.textContent; });
    setStatus('Saving…');
    fetch('/__save', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ version: version, bio: bioParagraphs(), leaves: leavesOut })
    }).then(function (r) { return r.json().then(function (j) { return [r.status, j]; }); })
      .then(function (res) {
        var code = res[0], j = res[1];
        if (code !== 200) { setStatus(j.error || 'Save failed', 'err'); return; }
        version = j.version; dirty = false; saveBtn.disabled = true;
        var bits = [];
        if (j.bio) bits.push('bio.md');
        if (j.leaves) bits.push('src/index.html (' + j.leaves + ')');
        setStatus(bits.length ? 'Saved ' + bits.join(' + ') + ', docs/ rebuilt' : 'No changes to save', 'ok');
      })
      .catch(function (err) { setStatus('Save failed: ' + err, 'err'); });
  }

  bar.addEventListener('mousedown', function (e) { if (e.target.closest('button')) e.preventDefault(); });
  bar.addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) return;
    var act = b.getAttribute('data-act');
    if (act === 'save') save();
    else if (act === 'italic') italic();
    else if (act === 'link') link();
    else if (act === 'revert') { if (!dirty || confirm('Discard unsaved edits?')) { dirty = false; location.reload(); } }
  });
  document.addEventListener('keydown', function (e) {
    var mod = e.metaKey || e.ctrlKey;
    if (!mod) return;
    var k = e.key.toLowerCase();
    if (k === 's') { e.preventDefault(); save(); }
    else if (k === 'k') { e.preventDefault(); link(); }
    else if (k === 'i') { e.preventDefault(); italic(); }
    else if (k === 'b' || k === 'u') { e.preventDefault(); }
  });
  window.addEventListener('beforeunload', function (e) { if (dirty) { e.preventDefault(); e.returnValue = ''; } });
})();
"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, status, ctype, body):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def send_json(self, status, obj):
        self.send(status, "application/json", json.dumps(obj).encode("utf-8"))

    def do_GET(self):
        u = urlparse(self.path)
        if u.path in ("/", "/index.html"):
            return self.send(200, "text/html; charset=utf-8", editor_page().encode("utf-8"))
        if u.path == "/__editor.css":
            return self.send(200, "text/css; charset=utf-8", EDITOR_CSS.encode("utf-8"))
        if u.path == "/__editor.js":
            return self.send(200, "application/javascript; charset=utf-8", EDITOR_JS.encode("utf-8"))
        full = os.path.realpath(os.path.join(build.SRC, u.path.lstrip("/")))
        if not full.startswith(os.path.realpath(build.SRC) + os.sep) or not os.path.isfile(full):
            return self.send(404, "text/plain; charset=utf-8", b"Not found")
        with open(full, "rb") as fh:
            self.send(200, mimetypes.guess_type(full)[0] or "application/octet-stream", fh.read())

    do_HEAD = do_GET

    def same_origin(self):
        """Only this editor's own page may save: a local Host (no DNS rebinding),
        a matching Origin, and a JSON body (so another site's script needs a
        CORS preflight, which this server never grants)."""
        here = ("localhost:%d" % PORT, "127.0.0.1:%d" % PORT)
        origin = self.headers.get("Origin")
        return (self.headers.get("Host") in here
                and (origin is None or urlparse(origin).netloc in here)
                and "application/json" in (self.headers.get("Content-Type") or ""))

    def do_POST(self):
        if urlparse(self.path).path != "/__save":
            return self.send(404, "text/plain; charset=utf-8", b"Not found")
        if not self.same_origin():
            return self.send_json(403, {"error": "Forbidden"})
        try:
            data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))).decode("utf-8"))
        except ValueError:
            return self.send_json(400, {"error": "Bad request"})
        if data.get("version") != digest(BIO, INDEX):
            return self.send_json(409, {"error": "The files changed on disk since this page loaded. Reload, then redo the edit."})
        bio_changed = apply_bio(data.get("bio") or [])
        src, n = apply_leaves(read(INDEX), data.get("leaves") or {})
        if n:
            write(INDEX, src)
        build.build()
        print("saved: bio.md %s, src/index.html %d field(s); docs/ rebuilt"
              % ("changed" if bio_changed else "unchanged", n), flush=True)
        return self.send_json(200, {"bio": bio_changed, "leaves": n, "version": digest(BIO, INDEX)})


if __name__ == "__main__":
    build.build()
    print("landing page editor on http://localhost:%d" % PORT, flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
