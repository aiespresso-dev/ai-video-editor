#!/usr/bin/env python3
"""Video review server - serves a local review viewer on 127.0.0.1.

Usage:
    python scripts/review_server.py <project_dir> [--stage storyboard|final]
        [--video PATH] [--sheet PATH] [--port 4600] [--no-open]

Stages:
    final (default)  Video required (default: newest *.mp4 in
                     "<project>/Edit/versions/" or "<project>/Output/"). Contact
                     sheet optional (default: newest image with "sheet" in its
                     name in Edit/versions/).
    storyboard       Sheet required (default: newest image whose name contains
                     "storyboard" anywhere under "<project>/Edit/work/").
                     Video optional (a silent proof; only used with --video).

The page shows the video and the contact sheet side by side (no page scroll on
a normal desktop window), plus a notes panel. Notes are appended to
"<project>/Edit/work/review-notes.json" (POST /notes). Each saved note
also records the stage and the basenames of the reviewed video/sheet.
The agent reads review-notes.json to process feedback.
"""
import argparse
import html
import json
import mimetypes
import os
import pathlib
import re
import sys
import threading
import urllib.parse
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = "127.0.0.1"
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
VIDEO_EXTS = {".mp4", ".m4v", ".mov", ".webm"}
CONTENT_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".mp4": "video/mp4",
    ".m4v": "video/mp4",
    ".mov": "video/quicktime",
    ".webm": "video/webm",
}
MAX_POST_BYTES = 2 * 1024 * 1024
CHUNK = 256 * 1024
# Browsers drop media connections constantly (seeking, pausing, closing tab).
CLIENT_GONE = (BrokenPipeError, ConnectionAbortedError, ConnectionResetError)

_notes_lock = threading.Lock()

try:
    import brand as _brand
except ImportError:
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import brand as _brand


def brand_css_vars():
    """The page's CSS colour variables, all from brand.json (brand.py tokens)."""
    b = _brand.load()
    pairs = {
        "--bg": b.css("background"), "--panel": b.css("panel"), "--panel-2": b.css("cards"),
        "--border": b.css("border"), "--accent": b.css("accent"), "--accent-hover": b.css("accent_dark"),
        "--accent-soft": b.css("accent", 0.18), "--text": b.css("text"), "--muted": b.css("muted"),
        "--faint": b.css("faint"), "--ok": b.css("highlight"), "--overlay": b.css("background", 0.96),
        "--danger": _brand.UI_DANGER, "--letterbox": _brand.LETTERBOX,
    }
    return "\n".join(f"  {k}: {v};" for k, v in pairs.items())


def content_type_for(path):
    ext = os.path.splitext(path)[1].lower()
    return CONTENT_TYPES.get(ext) or mimetypes.guess_type(path)[0] or "application/octet-stream"


def parse_range(header, size):
    """Parse a single-range 'bytes=' header.

    Returns (start, end) inclusive, None if the header should be ignored
    (serve the whole file), or "unsatisfiable" for a 416.
    """
    if not header:
        return None
    m = re.fullmatch(r"\s*bytes\s*=\s*(\d*)\s*-\s*(\d*)\s*", header)
    if not m:
        return None  # malformed or multi-range: ignoring Range is allowed
    first, last = m.group(1), m.group(2)
    if first == "" and last == "":
        return None
    if first == "":  # suffix range: last N bytes
        n = int(last)
        if n == 0:
            return "unsatisfiable"
        return (max(0, size - n), size - 1)
    start = int(first)
    end = int(last) if last else size - 1
    if start >= size or end < start:
        return "unsatisfiable"
    return (start, min(end, size - 1))


class ReviewHandler(BaseHTTPRequestHandler):
    """Serves the review page, the video/sheet files and the notes endpoint."""

    server_version = "ReviewServer/2.0"
    project_dir = None
    stage = "final"
    video_path = None
    sheet_path = None

    # ---------------------------------------------------------------- routing
    def do_GET(self):
        self._route(head=False)

    def do_HEAD(self):
        self._route(head=True)

    def _route(self, head):
        path = urllib.parse.urlparse(self.path).path
        try:
            if path in ("/", "/index.html"):
                self._send_bytes(self._build_page().encode("utf-8"), "text/html; charset=utf-8", head)
            elif path == "/video" and self.video_path:
                self._serve_file(self.video_path, head)
            elif path == "/sheet" and self.sheet_path:
                self._serve_file(self.sheet_path, head)
            elif path == "/notes":
                notes_path = self._notes_path()
                if os.path.exists(notes_path):
                    self._serve_file(notes_path, head, ctype="application/json; charset=utf-8")
                else:
                    self._send_bytes(b'{"notes": []}', "application/json; charset=utf-8", head)
            else:
                self.send_error(404, "Not found")
        except CLIENT_GONE:
            pass

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        if path != "/notes":
            self.send_error(404, "Not found")
            return
        try:
            self._post_notes()
        except CLIENT_GONE:
            pass

    # ---------------------------------------------------------------- notes
    def _notes_path(self):
        return os.path.join(self.project_dir, "Edit", "work", "review-notes.json")

    def _post_notes(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            length = -1
        if length <= 0 or length > MAX_POST_BYTES:
            self._send_json(400, {"ok": False, "error": "Missing or too large request body"})
            return
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            incoming = data.get("notes") if isinstance(data, dict) else None
            if not isinstance(incoming, list) or not all(isinstance(n, dict) for n in incoming):
                raise ValueError("expected {\"notes\": [ {...}, ... ]}")
        except (ValueError, UnicodeDecodeError) as e:
            self._send_json(400, {"ok": False, "error": f"Bad JSON: {e}"})
            return

        notes_path = self._notes_path()
        video_name = os.path.basename(self.video_path) if self.video_path else None
        sheet_name = os.path.basename(self.sheet_path) if self.sheet_path else None
        now = datetime.now().isoformat()

        with _notes_lock:
            os.makedirs(os.path.dirname(notes_path), exist_ok=True)
            existing = {"notes": [], "created": now}
            if os.path.exists(notes_path):
                try:
                    with open(notes_path, encoding="utf-8") as f:
                        existing = json.load(f)
                    if not isinstance(existing.get("notes"), list):
                        raise ValueError("'notes' is not a list")
                except (ValueError, OSError) as e:
                    # Never overwrite a file we cannot parse - the user would lose notes.
                    self._send_json(500, {"ok": False, "error": f"Existing review-notes.json is unreadable ({e}); not overwriting it."})
                    return
            for note in incoming:
                note["stage"] = self.stage
                note["video"] = video_name
                note["sheet"] = sheet_name
                note["submitted_at"] = now
                existing["notes"].append(note)
            existing["last_updated"] = now
            tmp = notes_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(existing, f, indent=2, ensure_ascii=False)
            os.replace(tmp, notes_path)
            total = len(existing["notes"])

        self._send_json(200, {"ok": True, "saved": len(incoming), "total_notes": total, "path": notes_path})
        print(f"  Saved {len(incoming)} note(s) -> {notes_path}", flush=True)

    # ---------------------------------------------------------------- responses
    def _send_bytes(self, body, ctype, head=False, status=200):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if not head:
            self.wfile.write(body)

    def _send_json(self, status, obj):
        self._send_bytes(json.dumps(obj).encode("utf-8"), "application/json; charset=utf-8", status=status)

    def _serve_file(self, filepath, head=False, ctype=None):
        ctype = ctype or content_type_for(filepath)
        try:
            f = open(filepath, "rb")
        except OSError:
            self.send_error(404, "File not found")
            return
        with f:
            size = os.fstat(f.fileno()).st_size
            rng = parse_range(self.headers.get("Range"), size)
            if rng == "unsatisfiable":
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            if rng is None:
                start, end = 0, size - 1
                self.send_response(200)
            else:
                start, end = rng
                self.send_response(206)
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            length = max(0, end - start + 1)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(length))
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            if head or length == 0:
                return
            f.seek(start)
            remaining = length
            while remaining > 0:
                chunk = f.read(min(CHUNK, remaining))
                if not chunk:
                    break
                self.wfile.write(chunk)
                remaining -= len(chunk)

    def log_message(self, format, *args):
        # Quieter logging: skip media requests (lots of range requests while seeking).
        msg = format % args
        if "/video" in msg or "/sheet" in msg:
            return
        sys.stderr.write(f"[{self.log_date_time_string()}] {msg}\n")

    # ---------------------------------------------------------------- page
    def _build_page(self):
        has_video = bool(self.video_path)
        has_sheet = bool(self.sheet_path)
        stage_label = "Storyboard review" if self.stage == "storyboard" else "Final review"
        names = [os.path.basename(p) for p in (self.video_path, self.sheet_path) if p]
        subtitle = html.escape("  |  ".join(names))
        title = html.escape(f"{stage_label} - {names[0] if names else ''}")

        sheet_html = (
            '<figure class="sheet-wrap"><img id="sheet" src="/sheet" alt="Contact sheet" '
            'title="Click to open large"></figure>'
        )
        video_html = (
            '<div class="video-wrap"><video id="vid" controls preload="metadata" playsinline>'
            f'<source src="/video" type="{html.escape(content_type_for(self.video_path))}"></video></div>'
            if has_video else ""
        )

        # Layout: "side" column on the left, large "stage" on the right.
        #   video + sheet : side = video over notes, stage = sheet
        #   sheet only    : side = notes,            stage = sheet
        #   video only    : side = notes,            stage = video
        if has_sheet:
            side_media, stage_html = video_html, f'<section class="stage panel">{sheet_html}</section>'
        else:
            side_media, stage_html = "", f'<section class="stage panel stage-video">{video_html}</section>'
        layout_class = "has-side-video" if side_media else "no-side-video"

        if has_video:
            hint = ("Pause on a moment, type your note and press Enter - the current video time is attached. "
                    "Optionally type a scene/time to override it.")
        else:
            hint = "Type your note and press Enter. Scene / time is optional (e.g. \"Scene 3\" or \"0:12\")."

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
:root {{
{brand_css_vars()}
  --gap: 12px; color-scheme: dark;
}}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
html, body {{ height: 100%; }}
body {{ background: var(--bg); color: var(--text); font: 14px/1.4 -apple-system, 'Segoe UI', Roboto, sans-serif;
  display: flex; flex-direction: column; overflow: hidden; padding: var(--gap); gap: var(--gap); }}
header {{ display: flex; align-items: baseline; gap: 14px; flex-wrap: wrap; flex: none; }}
h1 {{ font-size: 18px; font-weight: 700; }}
.stage-tag {{ background: var(--accent); color: var(--text); font-size: 11px; font-weight: 700; letter-spacing: .06em;
  text-transform: uppercase; padding: 3px 8px; border-radius: 999px; }}
.banner {{ flex: none; background: var(--accent-soft); border: 1px solid var(--accent); border-radius: 8px; padding: 8px 12px;
  font-weight: 700; text-align: center; }}
.subtitle {{ color: var(--muted); font-size: 13px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; min-width: 0; flex: 1; }}
main {{ flex: 1; min-height: 0; display: grid; gap: var(--gap);
  grid-template-columns: minmax(340px, 34vw) minmax(0, 1fr); }}
main.no-side-video {{ grid-template-columns: minmax(320px, 26vw) minmax(0, 1fr); }}
.side {{ display: flex; flex-direction: column; gap: var(--gap); min-height: 0; min-width: 0; }}
.panel {{ background: var(--panel); border: 1px solid var(--border); border-radius: 10px; min-height: 0; min-width: 0; }}
.video-wrap {{ flex: none; background: var(--letterbox); border-radius: 10px; overflow: hidden; display: flex; justify-content: center; }}
.side video {{ display: block; width: 100%; max-height: 48vh; object-fit: contain; background: var(--letterbox); }}
.stage {{ display: flex; align-items: center; justify-content: center; padding: 8px; overflow: hidden; }}
.stage-video {{ background: var(--letterbox); }}
.stage-video .video-wrap {{ width: 100%; height: 100%; }}
.stage-video video {{ width: 100%; height: 100%; object-fit: contain; display: block; }}
.sheet-wrap {{ width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; }}
.sheet-wrap img {{ max-width: 100%; max-height: 100%; width: 100%; height: 100%; object-fit: contain; cursor: zoom-in; display: block; }}
.notes {{ flex: 1; display: flex; flex-direction: column; padding: 12px; gap: 8px; }}
.notes h2 {{ font-size: 14px; font-weight: 700; display: flex; justify-content: space-between; align-items: baseline; }}
.count {{ color: var(--muted); font-size: 12px; font-weight: 400; }}
.hint {{ color: var(--faint); font-size: 12px; }}
.note-input {{ display: flex; gap: 6px; flex: none; }}
.note-input input {{ background: var(--panel-2); border: 1px solid var(--border); color: var(--text); padding: 8px 10px;
  border-radius: 6px; font-size: 14px; min-width: 0; }}
.note-input input::placeholder {{ color: var(--faint); }}
.note-input input:focus {{ border-color: var(--accent); outline: none; }}
#noteRef {{ width: 92px; flex: none; text-align: center; }}
#noteText {{ flex: 1; }}
.btn {{ background: var(--accent); color: var(--text); border: none; padding: 8px 14px; border-radius: 6px; font-weight: 700;
  cursor: pointer; font-size: 14px; }}
.btn:hover {{ background: var(--accent-hover); }}
.btn:disabled {{ opacity: .6; cursor: default; }}
.btn.ghost {{ background: transparent; border: 1px solid var(--border); color: var(--muted); font-weight: 400; }}
.btn.ghost:hover {{ border-color: var(--danger); color: var(--danger); }}
.notes-list {{ flex: 1; min-height: 48px; overflow-y: auto; display: flex; flex-direction: column; gap: 6px; }}
.empty {{ color: var(--faint); font-size: 13px; padding: 8px 2px; }}
.note-item {{ background: var(--panel-2); padding: 8px 10px; border-radius: 6px; display: flex; gap: 10px; align-items: flex-start; }}
.note-item .time {{ color: var(--accent); background: var(--accent-soft); border-radius: 4px; padding: 0 6px; font-weight: 700;
  font-size: 12px; white-space: nowrap; flex: none; }}
.note-item .time.seek {{ cursor: pointer; }}
.note-item .time.seek:hover {{ text-decoration: underline; }}
.note-item .text {{ font-size: 13px; flex: 1; white-space: pre-wrap; overflow-wrap: anywhere; }}
.note-item .delete {{ color: var(--faint); cursor: pointer; font-size: 16px; line-height: 1; background: none; border: none; }}
.note-item .delete:hover {{ color: var(--danger); }}
.send-bar {{ display: flex; gap: 6px; flex: none; }}
.send-bar .btn:first-child {{ flex: 1; padding: 10px 14px; }}
.status {{ font-size: 12px; min-height: 1em; color: var(--muted); flex: none; }}
.status.ok {{ color: var(--ok); }}
.status.err {{ color: var(--danger); }}
#overlay {{ position: fixed; inset: 0; background: var(--overlay); display: none; align-items: center; justify-content: center;
  padding: 16px; z-index: 10; cursor: zoom-out; }}
#overlay.open {{ display: flex; }}
#overlay img {{ max-width: 100%; max-height: 100%; object-fit: contain; }}
#overlay .close-hint {{ position: absolute; top: 10px; right: 16px; color: var(--muted); font-size: 12px; }}
@media (max-width: 900px) {{
  body {{ overflow: auto; height: auto; min-height: 100%; }}
  main, main.no-side-video {{ grid-template-columns: 1fr; }}
  .side video {{ max-height: 60vh; }}
  .stage {{ height: 70vh; }}
  .notes {{ min-height: 320px; max-height: 70vh; }}
}}
</style>
</head>
<body>
<header>
  <h1>{html.escape(stage_label)}</h1>
  <span class="stage-tag">{html.escape(self.stage)}</span>
  <span class="subtitle" title="{subtitle}">{subtitle}</span>
</header>

<div class="banner" role="note">Type your notes at any timestamp &rarr; Press &quot;Send all notes to agent&quot; &rarr; When done, tell Claude: &quot;Read my review notes&quot;</div>

<main class="{layout_class}">
  <div class="side">
    {side_media}
    <section class="panel notes">
      <h2>Review notes <span class="count" id="noteCount"></span></h2>
      <p class="hint">{html.escape(hint)}</p>
      <div class="note-input">
        <input type="text" id="noteRef" placeholder="{'0:00' if has_video else 'Scene/time'}" title="Scene or time (optional)">
        <input type="text" id="noteText" placeholder="Type your note...">
        <button class="btn" id="addBtn" type="button">Add</button>
      </div>
      <div class="notes-list" id="notesList"></div>
      <div class="send-bar">
        <button class="btn" id="sendBtn" type="button">Send all notes to agent</button>
        <button class="btn ghost" id="clearBtn" type="button" title="Clear unsent notes">Clear</button>
      </div>
      <p class="status" id="status"></p>
    </section>
  </div>
  {stage_html}
</main>

<div id="overlay" role="dialog" aria-label="Contact sheet"><span class="close-hint">Click or Esc to close</span><img alt="Contact sheet (large)"></div>

<script>
const vid = document.getElementById('vid');
const noteRef = document.getElementById('noteRef');
const noteText = document.getElementById('noteText');
const notesList = document.getElementById('notesList');
const noteCount = document.getElementById('noteCount');
const statusEl = document.getElementById('status');
const sendBtn = document.getElementById('sendBtn');
const overlay = document.getElementById('overlay');
const sheet = document.getElementById('sheet');
let notes = [];
let refTouched = false;

function escapeHtml(s) {{
  return String(s).replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}})[c]);
}}
function formatTime(s) {{
  const m = Math.floor(s / 60), sec = Math.floor(s % 60);
  return m + ':' + String(sec).padStart(2, '0');
}}
// "1:23", "0:05.5", "83", "83.2s" -> seconds; anything else (e.g. "Scene 3") -> null
function parseTime(s) {{
  const m = s.trim().match(/^(?:(\\d+):)?(\\d+(?:\\.\\d+)?)s?$/);
  if (!m) return null;
  return (m[1] ? parseInt(m[1], 10) * 60 : 0) + parseFloat(m[2]);
}}

if (vid) {{
  // Show the live video time in the scene/time box until the user types in it.
  vid.addEventListener('timeupdate', () => {{ if (!refTouched) noteRef.value = formatTime(vid.currentTime); }});
  noteRef.addEventListener('input', () => {{ refTouched = noteRef.value.trim() !== ''; }});
}}

function addNote() {{
  const text = noteText.value.trim();
  if (!text) {{ noteText.focus(); return; }}
  const ref = noteRef.value.trim();
  let note;
  if (vid && !refTouched) {{
    const t = vid.currentTime;
    note = {{ time: Math.round(t * 100) / 100, timeLabel: formatTime(t), text: text }};
  }} else if (ref) {{
    const t = parseTime(ref);
    note = {{ time: t === null ? null : Math.round(t * 100) / 100, timeLabel: ref, text: text }};
  }} else {{
    note = {{ time: null, timeLabel: null, text: text }};
  }}
  notes.push(note);
  noteText.value = '';
  if (!vid) noteRef.value = '';
  refTouched = false;
  if (vid) noteRef.value = formatTime(vid.currentTime);
  renderNotes();
  noteText.focus();
}}

function renderNotes() {{
  if (!notes.length) {{
    notesList.innerHTML = '<p class="empty">No notes yet.</p>';
  }} else {{
    notesList.innerHTML = notes.map((n, i) => {{
      const label = n.timeLabel ? escapeHtml(n.timeLabel) : '&mdash;';
      const seek = (vid && n.time !== null) ? ' seek" data-seek="' + n.time : '';
      return '<div class="note-item"><span class="time' + seek + '">' + label + '</span>' +
        '<span class="text">' + escapeHtml(n.text) + '</span>' +
        '<button class="delete" data-del="' + i + '" title="Delete">&times;</button></div>';
    }}).join('');
    notesList.scrollTop = notesList.scrollHeight;
  }}
  noteCount.textContent = notes.length + ' unsent';
}}

notesList.addEventListener('click', e => {{
  const del = e.target.closest('[data-del]');
  if (del) {{ notes.splice(+del.dataset.del, 1); renderNotes(); return; }}
  const s = e.target.closest('[data-seek]');
  if (s && vid) {{ vid.currentTime = parseFloat(s.dataset.seek); vid.play(); }}
}});

function setStatus(msg, cls) {{ statusEl.textContent = msg; statusEl.className = 'status ' + (cls || ''); }}

async function sendNotes() {{
  if (!notes.length) {{ setStatus('No notes to send.', 'err'); return; }}
  sendBtn.disabled = true; sendBtn.textContent = 'Sending...';
  try {{
    const resp = await fetch('/notes', {{ method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ notes: notes }}) }});
    const data = await resp.json();
    if (!resp.ok || !data.ok) throw new Error(data.error || ('HTTP ' + resp.status));
    setStatus(data.saved + ' note(s) sent. Total in review-notes.json: ' + data.total_notes + '.', 'ok');
    notes = []; renderNotes();
  }} catch (e) {{
    setStatus('Failed to send: ' + e.message + ' (notes kept).', 'err');
  }}
  sendBtn.disabled = false; sendBtn.textContent = 'Send all notes to agent';
}}

document.getElementById('addBtn').addEventListener('click', addNote);
noteText.addEventListener('keydown', e => {{ if (e.key === 'Enter') addNote(); }});
noteRef.addEventListener('keydown', e => {{ if (e.key === 'Enter') noteText.focus(); }});
sendBtn.addEventListener('click', sendNotes);
document.getElementById('clearBtn').addEventListener('click', () => {{
  if (notes.length && !confirm('Clear all unsent notes?')) return;
  notes = []; renderNotes(); setStatus('');
}});

// Contact sheet overlay: click to open large, click or Esc to close.
if (sheet) {{
  sheet.addEventListener('click', () => {{ overlay.querySelector('img').src = sheet.src; overlay.classList.add('open'); }});
}}
overlay.addEventListener('click', () => overlay.classList.remove('open'));
document.addEventListener('keydown', e => {{ if (e.key === 'Escape') overlay.classList.remove('open'); }});

window.addEventListener('beforeunload', e => {{ if (notes.length) {{ e.preventDefault(); e.returnValue = ''; }} }});
renderNotes();
</script>
</body>
</html>"""


# -------------------------------------------------------------------- discovery
def _newest(paths):
    paths = [p for p in paths if p.is_file()]
    return str(max(paths, key=lambda p: p.stat().st_mtime)) if paths else None


def find_latest_video(project_dir):
    """Newest *.mp4 in Edit/versions/ or Output/ (test clips in Output/ are skipped)."""
    root = pathlib.Path(project_dir)
    return _newest([*(root / "Edit" / "versions").glob("*.mp4"), *(p for p in (root / "Output").glob("*.mp4") if "test" not in p.stem.lower())])


def find_latest_sheet(project_dir):
    """Newest image with 'sheet' in its name in Edit/versions/."""
    d = pathlib.Path(project_dir, "Edit", "versions")
    if not d.is_dir():
        return None
    return _newest(p for p in d.iterdir()
                   if p.suffix.lower() in IMAGE_EXTS and "sheet" in p.name.lower())


def find_latest_storyboard(project_dir):
    """Newest image whose name contains 'storyboard' anywhere under Edit/work/."""
    d = pathlib.Path(project_dir, "Edit", "work")
    if not d.is_dir():
        return None
    return _newest(p for p in d.rglob("*")
                   if p.suffix.lower() in IMAGE_EXTS and "storyboard" in p.name.lower())


class ReviewServer(ThreadingHTTPServer):
    """Threaded server; one request (e.g. a streaming video) never blocks another."""

    daemon_threads = True
    # On Windows SO_REUSEADDR lets a second server silently bind the same port
    # (requests then go to either one). Bind exclusively there instead.
    allow_reuse_address = os.name != "nt"

    def server_bind(self):
        import socket
        if os.name == "nt" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def fail(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Local video review server (binds 127.0.0.1 only)")
    parser.add_argument("project_dir", help="Path to the project folder")
    parser.add_argument("--stage", choices=["storyboard", "final"], default="final",
                        help="Review stage (default: final)")
    parser.add_argument("--video", default=None,
                        help="Video to review (final default: newest *.mp4 in Edit/versions/ or Output/; "
                             "storyboard: optional silent proof)")
    parser.add_argument("--sheet", default=None,
                        help="Contact sheet / storyboard image (final default: newest *sheet* image in "
                             "Edit/versions/; storyboard default: newest *storyboard* image under "
                             "Edit/work/)")
    parser.add_argument("--port", type=int, default=4600, help="Server port (default: 4600)")
    parser.add_argument("--no-open", action="store_true", help="Don't auto-open the browser")
    args = parser.parse_args()
    try:
        _brand.load()   # the page colours come from brand.json: fail now, not on the first request
    except _brand.BrandMissing as e:
        fail(str(e))

    project_dir = os.path.abspath(args.project_dir)
    if not os.path.isdir(project_dir):
        fail(f"Project folder not found: {project_dir}")

    for flag, value in (("--video", args.video), ("--sheet", args.sheet)):
        if value and not os.path.isfile(value):
            fail(f"{flag} file not found: {value}")

    if args.stage == "final":
        video = args.video or find_latest_video(project_dir)
        sheet = args.sheet or find_latest_sheet(project_dir)
        if not video:
            fail('No video found in "Edit/versions/" or "Output/" (final stage needs one). '
                 "Build the video first or pass --video PATH.")
    else:
        video = args.video  # optional silent proof, never auto-discovered
        sheet = args.sheet or find_latest_storyboard(project_dir)
        if not sheet:
            fail('No storyboard image found under "Edit/work/" (an image whose name contains '
                 '"storyboard"; storyboard stage needs one). Make the storyboard sheet first or pass --sheet PATH.')

    video = os.path.abspath(video) if video else None
    sheet = os.path.abspath(sheet) if sheet else None

    ReviewHandler.project_dir = project_dir
    ReviewHandler.stage = args.stage
    ReviewHandler.video_path = video
    ReviewHandler.sheet_path = sheet

    try:
        httpd = ReviewServer((HOST, args.port), ReviewHandler)
    except OSError as e:
        fail(f"Cannot listen on {HOST}:{args.port} ({e}). Is another review server running? Try --port.")

    url = f"http://{HOST}:{args.port}/"
    print(f"Video review server ({args.stage})")
    print(f"   Project: {project_dir}")
    print(f"   Video:   {os.path.basename(video) if video else '(none)'}")
    print(f"   Sheet:   {os.path.basename(sheet) if sheet else '(none)'}")
    print(f"   URL:     {url}")
    print("   Notes -> Edit/work/review-notes.json")
    print("   Ctrl+C to stop.", flush=True)

    if not args.no_open:
        webbrowser.open(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nReview server stopped.")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
