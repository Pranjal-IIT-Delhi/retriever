"""A small local web interface: `retriever web`.

Uses only the Python standard library. The server listens on 127.0.0.1, checks the Host
header (so other websites cannot reach it through DNS tricks) and requires a random token
that is embedded in the page it serves, so only that page can start research.
Progress is streamed with server-sent events; the answer is rendered server-side.

Each open page is one conversation (conversation.py): a question asked after an answer is a
follow-up, earlier answers fold up above the new one, and "New conversation" starts over. The
conversations live in the server's memory only.
"""

from __future__ import annotations

import asyncio
import json
import re
import secrets
import threading
import webbrowser
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from .checklist import summary as checklist_summary
from .config import load_settings
from .conversation import Conversation
from .endpoint import NoModelServer
from .pipeline import ResearchPipeline
from .render import render_html, render_passages_html

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>retriever</title>
<style>
:root{--bg:#fbfbfa;--fg:#1d1d1f;--muted:#6b6b70;--line:#e3e3e0;--accent:#2457d6;--card:#fff;--tag:#f0f0ee}
@media (prefers-color-scheme:dark){:root{--bg:#141416;--fg:#ececee;--muted:#9a9aa2;--line:#2c2c31;--accent:#7aa2ff;--card:#1c1c20;--tag:#26262b}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.6 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
main{max-width:780px;margin:0 auto;padding:32px 20px 80px}
form{display:flex;gap:8px;margin-bottom:8px}input[type=text]{flex:1;padding:12px 14px;font:inherit;border:1px solid var(--line);border-radius:10px;background:var(--card);color:var(--fg)}
select,button{font:inherit;padding:10px 14px;border-radius:10px;border:1px solid var(--line);background:var(--card);color:var(--fg)}
button{background:var(--accent);border-color:var(--accent);color:#fff;cursor:pointer}button:disabled{opacity:.5;cursor:default}
.brand{font-weight:600;font-size:18px;margin-bottom:16px}.brand span{color:var(--muted);font-weight:400}
#progress{color:var(--muted);font-size:14px;margin:12px 0;white-space:pre-line}
#plan{margin:12px 0;font-size:14px}#plan ul{list-style:none;padding:0;margin:0}#plan li{display:flex;gap:8px;margin:4px 0;align-items:baseline}
#plan .icon{width:1.2em;text-align:center;flex:none}#plan .detail{color:var(--muted)}#plan .now{font-weight:600}
#plan .done .icon{color:#15803d}#plan .nothing .icon{color:#b45309}#plan .error .icon{color:#c2412d}#plan .skipped,#plan .waiting{color:var(--muted)}
#plan details{margin:0}.notice{border-left:4px solid #b45309;padding:8px 12px;background:var(--card)}
#answer h1{font-size:26px;line-height:1.25;margin:24px 0 12px}#answer h2{font-size:18px;margin:28px 0 8px}#answer h3{font-size:15px;margin:8px 0}
.tldr{font-size:19px;padding:14px 16px;background:var(--card);border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:10px}
ul,ol{padding-left:22px}li{margin:6px 0}table{border-collapse:collapse;width:100%;font-size:15px}td,th{border-bottom:1px solid var(--line);padding:8px 6px;text-align:left;vertical-align:top}
.cites{white-space:nowrap}.cite{display:inline-block;min-width:20px;margin-left:3px;padding:0 5px;font-size:12px;line-height:18px;text-align:center;border-radius:9px;background:var(--tag);color:var(--accent);text-decoration:none;vertical-align:1px}
.cite:hover{background:var(--accent);color:#fff}.single{margin-left:6px;font-size:12px;color:var(--muted)}
.unchecked{margin-left:6px;font-size:12px;font-style:italic;color:#b45309}
.external{margin:12px 0;padding:8px 12px;border-left:3px solid #b45309;background:#fffbeb}
.conflict td{vertical-align:top;width:50%}
.remarks{margin:12px 0;padding:8px 12px;border-left:3px solid #d6d3d1;color:#57534e}
.agent-claim{margin-left:6px;font-size:12px;font-style:italic;color:#b45309}
.tradeoffs{display:grid;grid-template-columns:1fr 1fr;gap:16px}@media (max-width:600px){.tradeoffs{grid-template-columns:1fr}}
details{margin:16px 0;border:1px solid var(--line);border-radius:10px;padding:8px 14px;background:var(--card)}summary{cursor:pointer;font-weight:600}
.evidence q{font-style:italic}.muted,.stats{color:var(--muted)}.stats{font-size:13px;margin-top:24px}
#pages section{margin:10px 0}#pages h3{font-size:13px;font-weight:600;margin:0 0 6px;color:var(--muted)}
.cards{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:8px}@media (max-width:700px){.cards{grid-template-columns:repeat(2,minmax(0,1fr))}}
.card{border:1px solid var(--line);border-radius:8px;padding:6px 8px;font-size:12px;line-height:1.35;background:var(--card);min-height:86px;overflow:hidden;transition:border-color .2s,opacity .2s}
.card .site{font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.card .ttl{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.card .st{font-size:11px;text-transform:uppercase;letter-spacing:.03em;margin:2px 0}.card .pv{color:var(--muted);display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.card.waiting{opacity:.55}.card.downloading,.card.reading,.card.fallback{border-color:var(--accent)}
.card.downloading .st,.card.reading .st,.card.fallback .st{color:var(--accent);animation:pulse 1.2s ease-in-out infinite}
@keyframes pulse{50%{opacity:.4}}.card.read{border-color:#15803d}.card.used{border-color:#15803d;box-shadow:inset 0 0 0 1px #15803d}
.card.read .st,.card.used .st{color:#15803d}.card.blocked{border-color:#c2412d}.card.blocked .st{color:#c2412d}
.card.duplicate,.card.short,.card.failed,.card.skipped,.card.not-needed{opacity:.6}
[hidden]{display:none!important}.tools{display:flex;gap:8px;margin-top:16px}.tools button{background:var(--card);color:var(--fg);border-color:var(--line);font-size:14px;padding:6px 12px}
.error{color:#c2412d}#history details{margin:8px 0}#history summary{font-weight:500}
#history summary .short{color:var(--muted);font-weight:400}.tools .new{margin-left:auto}
</style></head><body><main>
<div class="brand">retriever <span>&middot; answers backed by verified quotes</span></div>
<form id="f"><input type="text" id="q" placeholder="Ask a question" autofocus required>
<select id="budget" title="How much the model may do"><option value="small">Small</option><option value="standard" selected>Standard</option><option value="large">Large</option></select>
<button id="go">Ask</button></form>
<div id="history"></div><div id="plan"></div><div id="pages"></div><div id="progress"></div><div id="answer"></div>
<div class="tools" id="tools" hidden><button id="copy">Copy Markdown</button><button id="save">Save .md</button>
<button id="new" class="new" title="Forget the questions before: the next one starts fresh">New conversation</button></div>
</main><script>
const TOKEN = "__TOKEN__";
const f = document.getElementById('f'), q = document.getElementById('q'), go = document.getElementById('go');
const progress = document.getElementById('progress'), answer = document.getElementById('answer'), tools = document.getElementById('tools');
const plan = document.getElementById('plan');
const ICONS = {waiting: '○', searching: '◔', reading: '◑', working: '◕', done: '✓', nothing: '–', error: '✗', skipped: '·'};
const ACTIVE = ['searching', 'reading', 'working'];
function detail(i) {
  const research = i.kind === 'planned' || i.kind === 'follow-up';
  if (i.state === 'searching') return i.searches.length ? 'searching: ' + i.searches.join('; ') : 'searching';
  if (i.state === 'done') return research ? `${i.facts} verified fact${i.facts === 1 ? '' : 's'}` + (i.pages ? ` from ${i.pages} read` : '') : (i.note || 'done');
  if (i.state === 'nothing') return i.note || 'nothing verified found';
  if (i.state === 'error' || i.state === 'skipped') return i.note || i.state;
  return ACTIVE.includes(i.state) ? i.state : '';
}
function checklist(items) {
  const ul = document.createElement('ul');
  for (const i of items) {
    const li = document.createElement('li'); li.className = i.state + (ACTIVE.includes(i.state) ? ' now' : '');
    const icon = document.createElement('span'); icon.className = 'icon'; icon.textContent = ICONS[i.state] || '';
    const text = document.createElement('span');
    text.textContent = (i.kind === 'planned' || i.kind === 'follow-up' ? i.id + ': ' : '') + i.text + (i.kind === 'follow-up' ? ' (follow-up)' : '');
    const d = document.createElement('span'); d.className = 'detail'; d.textContent = detail(i);
    li.append(icon, text, d); ul.append(li);
  }
  return ul;
}
const STATE_LABELS = {waiting: 'waiting', downloading: 'downloading', reading: 'reading text', fallback: 'another route',
  read: 'read', used: 'used', blocked: 'blocked', duplicate: 'duplicate', short: 'too short', failed: 'failed',
  skipped: 'skipped', 'not needed': 'not needed'};
const FINAL = ['read', 'used', 'blocked', 'duplicate', 'short', 'failed', 'skipped', 'not needed'];
const pagesBox = document.getElementById('pages'); let grids = {};
function card(c) {
  const d = document.createElement('div'); d.className = 'card ' + c.state.replace(' ', '-'); d.title = c.url;
  const site = document.createElement('div'); site.className = 'site'; site.textContent = c.rank + '. ' + c.site;
  const ttl = document.createElement('div'); ttl.className = 'ttl'; ttl.textContent = c.title;
  const st = document.createElement('div'); st.className = 'st';
  st.textContent = (STATE_LABELS[c.state] || c.state) + (c.chars ? ' · ' + (c.chars < 1000 ? c.chars + ' chars' : Math.round(c.chars / 100) / 10 + 'k chars') : '') + (c.via ? ' · ' + c.via : '');
  const pv = document.createElement('div'); pv.className = 'pv'; pv.textContent = c.preview || c.note || '';
  d.append(site, ttl, st, pv); return d;
}
function gridSummary(cards) {
  const n = {}; for (const c of cards) n[c.state] = (n[c.state] || 0) + 1;
  const read = (n.read || 0) + (n.used || 0);
  const parts = [`${read} page${read === 1 ? '' : 's'} read` + (n.used ? ` (${n.used} used)` : '')];
  for (const s of ['blocked', 'duplicate', 'short', 'failed', 'skipped', 'not needed']) if (n[s]) parts.push(`${n[s]} ${s}`);
  return parts.join(', ');
}
function drawPages(folded) {
  const boxes = Object.values(grids).map((g) => {
    const sec = document.createElement('section'), h = document.createElement('h3');
    const done = g.cards.every((c) => FINAL.includes(c.state));
    h.textContent = g.grid + ': ' + g.title + (done ? ' — ' + gridSummary(g.cards) : '');
    const box = document.createElement('div'); box.className = 'cards'; box.append(...g.cards.map(card));
    sec.append(h, box); return sec;
  });
  if (!folded || !boxes.length) { pagesBox.replaceChildren(...boxes); return; }
  const all = Object.values(grids).flatMap((g) => g.cards);
  const det = document.createElement('details'), sum = document.createElement('summary');
  sum.textContent = 'Pages: ' + gridSummary(all); det.append(sum, ...boxes); pagesBox.replaceChildren(det);
}
let markdown = '', asked = '', short = '';
const history = document.getElementById('history');
const newId = () => Math.random().toString(36).slice(2) + Date.now().toString(36);
let conv = newId();
function fold() {  // the last answer folds up above the next one; it is not sent to the model again
  if (!answer.innerHTML.trim() || !asked) return;
  const box = document.createElement('details'), sum = document.createElement('summary'), body = document.createElement('div');
  sum.textContent = asked; if (short) { const s = document.createElement('span'); s.className = 'short'; s.textContent = ' — ' + short; sum.append(s); }
  body.innerHTML = answer.innerHTML; box.append(sum, body); history.append(box);
}
f.addEventListener('submit', (e) => {
  e.preventDefault();
  const question = q.value.trim(); if (!question) return;
  fold(); asked = question; short = '';
  go.disabled = true; answer.innerHTML = ''; tools.hidden = true; plan.replaceChildren(); progress.textContent = 'Starting...';
  grids = {}; pagesBox.replaceChildren();
  const params = new URLSearchParams({q: question, budget: document.getElementById('budget').value, token: TOKEN, c: conv});
  const es = new EventSource('/api/ask?' + params);
  es.addEventListener('progress', (ev) => {
    const data = JSON.parse(ev.data);
    if (data.kind === 'checklist') plan.replaceChildren(checklist(JSON.parse(data.message)));
    else if (data.kind === 'pages') { const g = JSON.parse(data.message); grids[g.grid] = g; drawPages(false); }
    else if (data.kind !== 'plan') progress.textContent = data.message;
  });
  es.addEventListener('answer', (ev) => {
    const data = JSON.parse(ev.data); answer.innerHTML = data.html; markdown = data.markdown; short = data.short || '';
    q.value = ''; q.placeholder = 'Ask a follow-up, or anything else'; q.focus();
    if (data.checklist.length) {  // collapse the checklist to one line once the answer is shown
      const box = document.createElement('details'), sum = document.createElement('summary');
      sum.textContent = data.checklist_summary; box.append(sum, checklist(data.checklist)); plan.replaceChildren(box);
    }
    drawPages(true);  // fold the page cards to one line once the answer is shown
    progress.textContent = ''; tools.hidden = false; go.disabled = false; es.close();
  });
  es.addEventListener('failure', (ev) => {
    progress.innerHTML = ''; const p = document.createElement('p'); p.className = 'error';
    p.textContent = JSON.parse(ev.data).message; answer.replaceChildren(p); go.disabled = false; es.close();
  });
  es.onerror = () => { if (go.disabled) { progress.textContent = 'Connection lost.'; go.disabled = false; } es.close(); };
});
document.getElementById('new').onclick = () => {
  conv = newId(); history.replaceChildren(); answer.innerHTML = ''; plan.replaceChildren(); pagesBox.replaceChildren();
  tools.hidden = true; asked = ''; q.placeholder = 'Ask a question'; q.focus();
};
document.getElementById('copy').onclick = () => navigator.clipboard.writeText(markdown);
document.getElementById('save').onclick = () => {
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([markdown], {type: 'text/markdown'}));
  a.download = 'answer.md'; a.click();
};
</script></body></html>
"""


class _Handler(BaseHTTPRequestHandler):
    server: ResearchServer

    def log_message(self, format: str, *args) -> None:  # keep the terminal quiet
        return

    def _host_ok(self) -> bool:
        port = self.server.server_address[1]
        return self.headers.get("Host", "") in {f"127.0.0.1:{port}", f"localhost:{port}"}

    def _send(self, status: int, body: str, content_type: str = "text/plain; charset=utf-8") -> None:
        data = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        if not self._host_ok():
            self._send(403, "forbidden")
            return
        url = urlsplit(self.path)
        if url.path == "/":
            page = PAGE.replace("__TOKEN__", self.server.token)
            self._send(200, page, "text/html; charset=utf-8")
        elif url.path == "/api/ask":
            params = {k: v[0] for k, v in parse_qs(url.query).items()}
            if not secrets.compare_digest(params.get("token", ""), self.server.token):
                self._send(403, "forbidden")
                return
            question = params.get("q", "").strip()[:2000]
            budget = params.get("budget", "")
            conv = params.get("c", "")
            if not question or budget not in ("", "small", "standard", "large") or not CONVERSATION_ID.fullmatch(conv):
                self._send(400, "bad request")
                return
            self._stream_answer(question, budget or None, self.server.conversation(conv) if conv else None)
        else:
            self._send(404, "not found")

    def _event(self, name: str, payload: dict) -> None:
        self.wfile.write(f"event: {name}\ndata: {json.dumps(payload)}\n\n".encode())
        self.wfile.flush()

    def _stream_answer(self, question: str, budget: str | None, conversation: Conversation | None = None) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()

        def on_event(kind: str, message: str) -> None:
            try:
                self._event("progress", {"kind": kind, "message": message})
            except OSError:
                pass  # the browser tab was closed; finish quietly

        try:
            settings = self.server.settings_factory(budget)
            report = asyncio.run(ResearchPipeline(settings, on_event=on_event).run(question, conversation))
            if settings.mock_llm:
                body = render_passages_html(report.question, report.passages, report.stats)
            else:
                body = render_html(report.question, report.draft, {c.id: c for c in report.claims},
                                   report.findings, report.stats, report.notices, report.remarks,
                                   report.conflicts, report.external, report.follow_up)
            items = [i.model_dump() for i in report.checklist]
            turns = conversation.turns if conversation is not None else []
            short = turns[-1].answer if turns and turns[-1].report is report else ""
            self._event("answer", {"html": body, "markdown": report.markdown, "checklist": items,
                                   "checklist_summary": checklist_summary(report.checklist), "short": short})
        except NoModelServer as exc:
            self._event("failure", {"message": str(exc)})
        except OSError:
            pass
        except Exception as exc:  # report, do not crash the server
            self._event("failure", {"message": f"{type(exc).__name__}: {exc}"})


CONVERSATION_ID = re.compile(r"[A-Za-z0-9]{0,40}")
CONVERSATIONS_KEPT = 20  # open pages remembered; the oldest conversation is forgotten past this


class ResearchServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port: int, settings_factory=None):
        super().__init__(("127.0.0.1", port), _Handler)
        self.token = secrets.token_urlsafe(24)
        self.settings_factory = settings_factory or (lambda budget: load_settings(budget=budget))
        self.conversations: OrderedDict[str, Conversation] = OrderedDict()
        self._lock = threading.Lock()

    def conversation(self, key: str) -> Conversation:
        """The page's conversation, made on its first question; in memory only."""
        with self._lock:
            found = self.conversations.pop(key, None) or Conversation()
            self.conversations[key] = found
            while len(self.conversations) > CONVERSATIONS_KEPT:
                self.conversations.popitem(last=False)
            return found


def serve(port: int = 8765, open_browser: bool = True) -> None:
    server = ResearchServer(port)
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"retriever is running at {url}  (Ctrl+C to stop)")
    if open_browser:
        threading.Timer(0.5, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
