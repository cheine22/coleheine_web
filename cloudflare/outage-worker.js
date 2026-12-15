// Cloudflare Worker for the Mac mini's public hosts (surfreport, portfolio).
// Passes every request through untouched; when the mini cannot answer a page
// request it shows coleheine.com/down.html (built by build.py, served by
// GitHub Pages, so it stays up when the mini is down) with a 503, which tells
// search engines the outage is temporary and keeps the page out of results.
// Setup: cloudflare/README.md.

const DOWN_PAGE = "https://coleheine.com/down.html";
// 502: cloudflared up, site server down. 530 (error 1033): tunnel down / mini off.
// 52x: origin unreachable. 503 is left alone: the sites send it themselves.
const DOWN = new Set([502, 504, 520, 521, 522, 523, 524, 525, 526, 527, 530]);

const FALLBACK = `<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8">
<meta name="robots" content="noindex"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cole Heine</title></head><body style="background:#1e2a4c;color:#fff;font:18px/1.6 Georgia,serif;margin:0;padding:72px 28px">
<h1 style="font-weight:500">Cole Heine</h1>
<p>my self-hosted web server is currently down, so colesurfs and my portfolio are currently down — repairs are in progress</p>
<p><a style="color:#fff" href="https://coleheine.com/">coleheine.com</a></p></body></html>`;

export default {
  async fetch(request) {
    let response = null;
    try {
      response = await fetch(request);
      if (!DOWN.has(response.status)) return response;
    } catch (err) {
      // no answer at all: treat as down
    }
    const wantsPage = request.method === "GET" && (request.headers.get("Accept") || "").includes("text/html");
    if (!wantsPage) return response || new Response("Service unavailable\n", { status: 503 });
    return downPage();
  },
};

async function downPage() {
  let body = FALLBACK;
  try {
    const r = await fetch(DOWN_PAGE, { cf: { cacheEverything: true, cacheTtl: 300 } });
    if (r.ok) body = await r.text();
  } catch (err) {
    // GitHub Pages unreachable too: the built-in fallback above
  }
  return new Response(body, {
    status: 503,
    headers: {
      "Content-Type": "text/html; charset=utf-8",
      "Cache-Control": "no-store",
      "Retry-After": "600",
      "X-Robots-Tag": "noindex",
    },
  });
}
