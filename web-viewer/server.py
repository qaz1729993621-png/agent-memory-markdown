#!/usr/bin/env python3
from __future__ import annotations

import html
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

VAULT_ROOT = Path(os.environ.get("MEMORY_VAULT_ROOT", "../vault-template")).resolve()
HOST = os.environ.get("MEMORY_WEB_HOST", "127.0.0.1")
PORT = int(os.environ.get("MEMORY_WEB_PORT", "8088"))

DIR_LABELS = {
    "00_System": ("系统规则", "agent 启动、检索、写回记忆时必须遵守的规则。"),
    "10_Profile": ("用户画像与偏好", "保存用户允许长期保存的信息和协作偏好。"),
    "20_Projects": ("项目记忆", "保存每个项目的目标、进度、决策和下一步。"),
    "30_Knowledge": ("可复用知识", "保存跨项目可复用的方法、原则和经验。"),
    "40_Episodes": ("事件日志", "按时间追溯重要事件和记忆来源。"),
    "90_Templates": ("模板", "创建项目、决策、原子记忆时复制使用。"),
}

FILE_LABELS = {
    "README.md": ("总说明", "记忆库整体说明。"),
    "Memory-Index.md": ("入口索引", "agent 进入记忆库后最先读取的索引。"),
    "Agent-Memory-Protocol.md": ("记忆读写协议", "规定读取、检索、写回、冲突处理流程。"),
    "Retrieval-Rules.md": ("检索规则", "规定如何按项目和相关性读取记忆。"),
    "User-Profile.md": ("用户画像", "保存用户允许长期保存的稳定信息。"),
    "Preferences.md": ("用户偏好", "保存长期协作、写作、代码偏好。"),
    "Project-Index.md": ("项目索引", "列出项目、状态、记忆位置和下一步。"),
    "Project-Memory.md": ("项目记忆", "保存项目目标、背景、状态和下一步。"),
    "Decisions.md": ("项目决策", "保存项目重要决定和理由。"),
    "Notes.md": ("项目补充记录", "保存项目普通补充信息。"),
    "Knowledge-Index.md": ("知识索引", "列出可复用知识笔记。"),
    "Markdown-Memory-Principles.md": ("Markdown 记忆原则", "说明纯 Markdown 作为长期记忆的原则。"),
    "Episode-Log.md": ("时间线记录", "追加记录重要事件和记忆来源。"),
    "Atomic-Memory.md": ("原子记忆模板", "创建单条长期记忆时使用。"),
    "Decision-Record.md": ("决策记录模板", "记录重要决策、理由、取舍和影响。"),
    "Project-Folder-Structure.md": ("项目文件夹模板", "说明项目文件夹结构。"),
}


def safe_path(rel: str) -> Path:
    rel = unquote(rel).replace("\\", "/").lstrip("/")
    target = (VAULT_ROOT / rel).resolve()
    if target != VAULT_ROOT and VAULT_ROOT not in target.parents:
        raise ValueError("path outside vault")
    return target


def describe_dir(dir_path: str) -> tuple[str, str]:
    first = dir_path.split("/", 1)[0] if dir_path else ""
    return DIR_LABELS.get(first, ("项目子目录", "该目录属于某个具体项目，用于隔离项目上下文。"))


def describe_file(path: str) -> tuple[str, str]:
    return FILE_LABELS.get(Path(path).name, ("项目文件", "该文件保存当前目录语义下的记忆内容。"))


def file_kind(path: str) -> str:
    suffix = Path(path).suffix.lower()
    if suffix == ".md":
        return "Markdown"
    if suffix == ".txt":
        return "文本"
    return suffix.lstrip(".").upper() or "文件"


def list_files() -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    for path in sorted(VAULT_ROOT.rglob("*")):
        if path.is_file():
            rel = path.relative_to(VAULT_ROOT).as_posix()
            parent = path.parent.relative_to(VAULT_ROOT).as_posix() if path.parent != VAULT_ROOT else ""
            dir_title, dir_note = describe_dir(parent)
            file_title, file_note = describe_file(rel)
            items.append({
                "path": rel,
                "name": path.name,
                "dir": parent,
                "dirTitle": dir_title,
                "dirNote": dir_note,
                "fileTitle": file_title,
                "fileNote": file_note,
                "kind": file_kind(rel),
                "size": str(path.stat().st_size),
            })
    return items


def render_inline(text: str) -> str:
    escaped = html.escape(text)
    parts = escaped.split("`")
    if len(parts) == 1:
        return escaped
    rendered = []
    for index, part in enumerate(parts):
        rendered.append(f"<code>{part}</code>" if index % 2 else part)
    return "".join(rendered)


def render_markdown(text: str) -> str:
    out: list[str] = []
    in_code = False
    code_lines: list[str] = []
    table_rows: list[str] = []

    def flush_table() -> None:
        nonlocal table_rows
        if not table_rows:
            return
        rows = []
        for row in table_rows:
            cells = [cell.strip() for cell in row.strip("|").split("|")]
            if all(set(cell) <= {"-", ":", " "} for cell in cells):
                continue
            tag = "th" if not rows else "td"
            rows.append("<tr>" + "".join(f"<{tag}>{render_inline(cell)}</{tag}>" for cell in cells) + f"</tr>")
        if rows:
            out.append("<div class='table-wrap'><table>" + "".join(rows) + "</table></div>")
        table_rows = []

    for raw in text.splitlines():
        line = raw.rstrip("\n")
        if line.startswith("```"):
            flush_table()
            if in_code:
                out.append("<pre><code>" + html.escape("\n".join(code_lines)) + "</code></pre>")
                code_lines = []
                in_code = False
            else:
                in_code = True
            continue
        if in_code:
            code_lines.append(line)
            continue
        if line.startswith("|") and line.endswith("|"):
            table_rows.append(line)
            continue
        flush_table()
        stripped = line.strip()
        if not stripped:
            out.append("<div class='gap'></div>")
        elif line.startswith("---"):
            out.append("<hr />")
        elif line.startswith("# "):
            out.append(f"<h1>{render_inline(line[2:].strip())}</h1>")
        elif line.startswith("## "):
            out.append(f"<h2>{render_inline(line[3:].strip())}</h2>")
        elif line.startswith("### "):
            out.append(f"<h3>{render_inline(line[4:].strip())}</h3>")
        elif line.startswith("- "):
            out.append(f"<p class='li'><span class='li-mark'>•</span><span>{render_inline(line[2:].strip())}</span></p>")
        elif len(line) > 3 and line[0].isdigit() and line[1:3] == ". ":
            out.append(f"<p class='li'><span class='li-mark'>{html.escape(line[:2])}</span><span>{render_inline(line[3:].strip())}</span></p>")
        else:
            out.append(f"<p>{render_inline(line)}</p>")
    flush_table()
    if in_code:
        out.append("<pre><code>" + html.escape("\n".join(code_lines)) + "</code></pre>")
    return "\n".join(out)


HTML = """<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>长期记忆系统</title>
  <style>
    :root {
      --bg: #f7f9fb;
      --sidebar: #eef3f5;
      --panel: #ffffff;
      --line: #d8e2e3;
      --ink: #172022;
      --muted: #536467;
      --primary: #00685f;
      --primary-soft: #e5f4f1;
      --primary-line: #85cbc2;
      --code: #182426;
      --code-ink: #e8f4f2;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: Inter, "PingFang SC", "Microsoft YaHei", system-ui, sans-serif;
      font-size: 14px;
    }
    button, input { font: inherit; }
    .app { min-height: 100vh; display: grid; grid-template-columns: 348px minmax(0, 1fr) 312px; }
    .sidebar, .meta { height: 100vh; overflow: auto; background: var(--sidebar); padding: 18px 14px; }
    .sidebar { border-right: 1px solid var(--line); }
    .meta { border-left: 1px solid var(--line); }
    .main { height: 100vh; overflow: auto; display: grid; grid-template-rows: auto 1fr; }
    .brand { display: flex; justify-content: space-between; gap: 12px; margin-bottom: 14px; }
    .brand-title { font-size: 20px; font-weight: 760; }
    .brand-note { color: var(--muted); margin-top: 3px; font-size: 12px; }
    .sync { display: inline-flex; align-items: center; gap: 6px; color: var(--primary); border: 1px solid var(--primary-line); background: var(--primary-soft); border-radius: 999px; padding: 5px 9px; font-size: 12px; height: 30px; }
    .dot { width: 7px; height: 7px; border-radius: 999px; background: var(--primary); }
    .search { position: sticky; top: 0; background: var(--sidebar); padding-bottom: 12px; z-index: 2; }
    .search input { width: 100%; height: 38px; border: 1px solid var(--line); border-radius: 8px; padding: 0 11px; background: #fff; outline: none; }
    .group { margin: 8px 0 14px; }
    .group-head { display: grid; grid-template-columns: 1fr auto; gap: 10px; padding: 9px 8px 8px; border-top: 1px solid var(--line); }
    .group-code { font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 12px; color: var(--primary); font-weight: 700; }
    .group-title { margin-top: 2px; font-size: 13px; font-weight: 720; }
    .group-note { margin-top: 3px; color: var(--muted); font-size: 12px; line-height: 1.45; }
    .count { color: var(--muted); font-size: 12px; }
    .file { display: grid; grid-template-columns: 1fr auto; gap: 8px; width: 100%; text-align: left; border: 1px solid transparent; background: transparent; color: var(--ink); border-radius: 8px; padding: 9px; cursor: pointer; }
    .file:hover { background: rgba(255,255,255,.72); border-color: var(--line); }
    .file.active { background: #fff; border-color: var(--primary-line); box-shadow: inset 3px 0 0 var(--primary); }
    .file-name { font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 12px; font-weight: 720; word-break: break-all; }
    .file-title { margin-top: 3px; font-size: 13px; font-weight: 680; }
    .file-note { margin-top: 3px; color: var(--muted); font-size: 12px; line-height: 1.42; }
    .kind, .badge { border: 1px solid var(--line); border-radius: 999px; color: var(--muted); background: #fff; padding: 3px 8px; font-size: 12px; white-space: nowrap; }
    .topbar { position: sticky; top: 0; z-index: 3; background: rgba(247,249,251,.95); border-bottom: 1px solid var(--line); padding: 14px 22px; }
    .crumb { color: var(--muted); font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 12px; word-break: break-all; }
    .topline { display: flex; align-items: center; justify-content: space-between; gap: 16px; margin-top: 7px; }
    .doc-title { display: flex; align-items: center; gap: 10px; min-width: 0; }
    .doc-title h1 { margin: 0; font-size: 22px; line-height: 1.25; }
    .reader { padding: 26px clamp(22px, 4vw, 58px) 54px; }
    .doc { max-width: 900px; margin: 0 auto; background: var(--panel); border: 1px solid var(--line); border-radius: 10px; padding: 34px 40px 44px; }
    .doc h1 { font-size: 28px; line-height: 1.22; margin: 0 0 22px; }
    .doc h2 { font-size: 19px; line-height: 1.35; margin: 30px 0 10px; padding-top: 6px; border-top: 1px solid var(--line); }
    .doc h3 { font-size: 16px; line-height: 1.35; margin: 22px 0 8px; }
    .doc p { margin: 7px 0; line-height: 1.76; color: #263235; }
    .doc code { font-family: ui-monospace, Menlo, Consolas, monospace; font-size: .92em; color: var(--primary); background: var(--primary-soft); border: 1px solid #c5e5df; border-radius: 5px; padding: 1px 5px; }
    .doc pre { overflow: auto; background: var(--code); color: var(--code-ink); border-radius: 8px; padding: 15px 16px; line-height: 1.62; font-size: 13px; }
    .doc pre code { color: inherit; background: transparent; border: 0; padding: 0; }
    .doc hr { border: 0; border-top: 1px solid var(--line); margin: 18px 0; }
    .li { display: grid; grid-template-columns: 22px 1fr; gap: 2px; }
    .li-mark { color: var(--primary); font-weight: 760; }
    .table-wrap { overflow: auto; border: 1px solid var(--line); border-radius: 8px; margin: 14px 0; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th, td { border-bottom: 1px solid var(--line); padding: 9px 10px; text-align: left; vertical-align: top; }
    th { background: #f2f6f7; font-weight: 720; }
    .gap { height: 8px; }
    .meta-card { border: 1px solid var(--line); background: var(--panel); border-radius: 8px; padding: 13px; margin-bottom: 12px; }
    .meta-card h2 { margin: 0 0 9px; font-size: 15px; }
    .meta-row { display: grid; grid-template-columns: 74px 1fr; gap: 8px; padding: 7px 0; border-top: 1px solid var(--line); color: var(--muted); line-height: 1.45; }
    .meta-row:first-of-type { border-top: 0; }
    .meta-row strong { color: var(--ink); }
    .hint { color: var(--muted); line-height: 1.62; }
    .empty { max-width: 680px; margin: 92px auto 0; color: var(--muted); font-size: 16px; line-height: 1.7; }
    @media (max-width: 1180px) { .app { grid-template-columns: 320px minmax(0, 1fr); } .meta { display: none; } }
    @media (max-width: 760px) { .app { grid-template-columns: 1fr; } .sidebar { height: auto; max-height: 45vh; border-right: 0; border-bottom: 1px solid var(--line); } .main { height: auto; } .topline { align-items: flex-start; flex-direction: column; } .reader { padding: 16px; } .doc { padding: 22px 18px 28px; } }
  </style>
</head>
<body>
  <div class="app">
    <aside class="sidebar">
      <div class="brand">
        <div><div class="brand-title">长期记忆系统</div><div class="brand-note">Agent + MCP + Obsidian · 纯 Markdown</div></div>
        <div class="sync"><span class="dot"></span><span>已连接</span></div>
      </div>
      <div class="search"><input id="search" placeholder="搜索目录、文件、用途" autocomplete="off" /></div>
      <div id="groups"></div>
    </aside>
    <section class="main">
      <header class="topbar">
        <div class="crumb" id="crumb">/</div>
        <div class="topline">
          <div class="doc-title"><h1 id="title">选择文件</h1><span class="badge" id="kind">文件</span></div>
          <span class="badge" id="sync">状态：读取中</span>
        </div>
      </header>
      <main class="reader"><article class="doc" id="doc"><div class="empty">从左侧选择文件，查看 Markdown 内容和中文用途说明。</div></article></main>
    </section>
    <aside class="meta">
      <div class="meta-card">
        <h2>当前文件用途</h2>
        <div class="meta-row"><strong>文件</strong><span id="meta-name">未选择</span></div>
        <div class="meta-row"><strong>中文标注</strong><span id="meta-title">无</span></div>
        <div class="meta-row"><strong>用途</strong><span id="meta-note">请选择左侧文件。</span></div>
        <div class="meta-row"><strong>目录</strong><span id="meta-dir">无</span></div>
      </div>
      <div class="meta-card"><h2>目录说明</h2><div class="hint" id="meta-dir-note">左侧每个目录都带中文标注，帮助区分系统规则、用户偏好、项目记忆、知识和日志。</div></div>
      <div class="meta-card"><h2>使用提示</h2><div class="hint">这是只读查看器。修改记忆建议在 Obsidian 或编辑器中完成，再由 agent 按协议写回。</div></div>
    </aside>
  </div>
  <script>
    const groupsEl = document.getElementById('groups');
    const searchEl = document.getElementById('search');
    const docEl = document.getElementById('doc');
    const crumbEl = document.getElementById('crumb');
    const titleEl = document.getElementById('title');
    const kindEl = document.getElementById('kind');
    const syncEl = document.getElementById('sync');
    const metaNameEl = document.getElementById('meta-name');
    const metaTitleEl = document.getElementById('meta-title');
    const metaNoteEl = document.getElementById('meta-note');
    const metaDirEl = document.getElementById('meta-dir');
    const metaDirNoteEl = document.getElementById('meta-dir-note');
    let files = [];
    let active = '';

    async function init() {
      files = await (await fetch('/api/files')).json();
      const params = new URLSearchParams(location.search);
      active = params.get('file') || '00_System/Memory-Index.md';
      renderGroups();
      await openFile(active);
    }

    function renderGroups() {
      const q = searchEl.value.trim().toLowerCase();
      const visible = files.filter(f => `${f.path} ${f.name} ${f.dirTitle} ${f.dirNote} ${f.fileTitle} ${f.fileNote}`.toLowerCase().includes(q));
      const grouped = {};
      for (const f of visible) {
        const key = f.dir.split('/')[0] || '根目录';
        if (!grouped[key]) grouped[key] = [];
        grouped[key].push(f);
      }
      groupsEl.innerHTML = Object.entries(grouped).map(([key, list]) => {
        const first = list[0];
        const title = key === '根目录' ? '根目录' : first.dirTitle;
        const note = key === '根目录' ? '入口文件和说明，适合第一次阅读。' : first.dirNote;
        return `<section class="group"><div class="group-head"><div><div class="group-code">${escapeHtml(key)}</div><div class="group-title">${escapeHtml(title)}</div><div class="group-note">${escapeHtml(note)}</div></div><div class="count">${list.length}</div></div>${list.map(fileButton).join('')}</section>`;
      }).join('');
      [...groupsEl.querySelectorAll('button.file')].forEach(button => {
        button.addEventListener('click', async () => {
          active = button.dataset.path;
          history.replaceState(null, '', `?file=${encodeURIComponent(active)}`);
          renderGroups();
          await openFile(active);
        });
      });
    }

    function fileButton(f) {
      return `<button class="file ${f.path === active ? 'active' : ''}" data-path="${escapeHtml(f.path)}"><div><div class="file-name">${escapeHtml(f.name)}</div><div class="file-title">${escapeHtml(f.fileTitle)}</div><div class="file-note">${escapeHtml(f.fileNote)}</div></div><span class="kind">${escapeHtml(f.kind)}</span></button>`;
    }

    async function openFile(path) {
      const res = await fetch(`/api/file?path=${encodeURIComponent(path)}`);
      if (!res.ok) {
        docEl.innerHTML = `<div class="empty">无法读取：${escapeHtml(path)}</div>`;
        return;
      }
      const data = await res.json();
      active = data.path;
      titleEl.textContent = data.fileTitle;
      kindEl.textContent = data.kind;
      crumbEl.textContent = data.path;
      syncEl.textContent = `状态：已读取`;
      docEl.innerHTML = data.html;
      metaNameEl.textContent = data.name;
      metaTitleEl.textContent = data.fileTitle;
      metaNoteEl.textContent = data.fileNote;
      metaDirEl.textContent = data.dir || '根目录';
      metaDirNoteEl.textContent = data.dirNote;
    }

    function escapeHtml(s) {
      return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    }

    searchEl.addEventListener('input', renderGroups);
    init();
  </script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def send_text(self, status: int, content: str, content_type: str = "text/html; charset=utf-8") -> None:
        data = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self.send_text(200, HTML)
            return
        if parsed.path == "/api/files":
            self.send_text(200, json.dumps(list_files(), ensure_ascii=False), "application/json; charset=utf-8")
            return
        if parsed.path == "/api/file":
            rel = parse_qs(parsed.query).get("path", [""])[0]
            try:
                path = safe_path(rel)
            except ValueError:
                self.send_text(403, json.dumps({"error": "forbidden"}, ensure_ascii=False), "application/json; charset=utf-8")
                return
            if not path.exists() or not path.is_file():
                self.send_text(404, json.dumps({"error": "not found"}, ensure_ascii=False), "application/json; charset=utf-8")
                return
            rel_path = path.relative_to(VAULT_ROOT).as_posix()
            parent = path.parent.relative_to(VAULT_ROOT).as_posix() if path.parent != VAULT_ROOT else ""
            dir_title, dir_note = describe_dir(parent)
            file_title, file_note = describe_file(rel_path)
            payload = {
                "path": rel_path,
                "name": path.name,
                "dir": parent,
                "dirTitle": dir_title,
                "dirNote": dir_note,
                "fileTitle": file_title,
                "fileNote": file_note,
                "kind": file_kind(rel_path),
                "html": render_markdown(path.read_text(encoding="utf-8", errors="replace")),
            }
            self.send_text(200, json.dumps(payload, ensure_ascii=False), "application/json; charset=utf-8")
            return
        self.send_text(404, "Not found", "text/plain; charset=utf-8")

    def log_message(self, fmt: str, *args: object) -> None:
        return


def main() -> None:
    if not VAULT_ROOT.exists():
        raise SystemExit(f"vault not found: {VAULT_ROOT}")
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Serving {VAULT_ROOT} at http://{HOST}:{PORT}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()

