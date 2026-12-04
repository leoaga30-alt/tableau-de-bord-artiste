#!/usr/bin/env python3
"""Régénère TABLEAU_DE_BORD.html à partir des données (_retroplanning/*.json) et de tous les .md du dossier.

Usage : python3 _retroplanning/build.py   (depuis n'importe où)
Ce module garde aussi la conversion markdown vers HTML (collect_docs), utilisée par build_v2.py.
"""
import json, re, html, os, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SKIP_DIRS = {"_retroplanning", "_outil", "_archives", "agents", "node_modules"}
SKIP_RACINE = {"README.md", "LICENSE.md", "CHANGELOG.md"}  # docs du dépôt, pas du projet

# ---------------------------------------------------------------- markdown
INLINE_CODE = re.compile(r"`([^`]+)`")
BOLD = re.compile(r"\*\*(.+?)\*\*")
ITAL = re.compile(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])")
LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+|#[^)\s]*)\)")
URL = re.compile(r"(?<![\"'>=\w/])(https?://[^\s<)]+)")
MAIL = re.compile(r"(?<![\w@.])([\w.+-]+@[\w-]+\.[\w.-]+)")
TASK = re.compile(r"^(\s*)[-*]\s+\[( |x|X)\]\s+(.*)$")
UL = re.compile(r"^(\s*)[-*]\s+(.*)$")
OL = re.compile(r"^(\s*)\d+[.)]\s+(.*)$")
HEAD = re.compile(r"^(#{1,6})\s+(.*)$")

def inline(s):
    s = html.escape(s, quote=False)
    codes = []
    def keep(m):
        codes.append(m.group(1)); return f"\x00{len(codes)-1}\x00"
    s = INLINE_CODE.sub(keep, s)
    s = LINK.sub(lambda m: f'<a href="{m.group(2)}" target="_blank" rel="noopener">{m.group(1)}</a>', s)
    s = URL.sub(lambda m: f'<a href="{m.group(1)}" target="_blank" rel="noopener">{m.group(1)}</a>', s)
    s = MAIL.sub(lambda m: f'<a href="mailto:{m.group(1)}">{m.group(1)}</a>', s)
    s = BOLD.sub(r"<strong>\1</strong>", s)
    s = ITAL.sub(r"<em>\1</em>", s)
    s = re.sub("\x00(\\d+)\x00", lambda m: f"<code>{codes[int(m.group(1))]}</code>", s)
    return s

def slug(s):
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"[^\w]+", "-", s.lower()).strip("-")
    return s or "s"

def md_to_html(text, relpath):
    lines = text.replace("\r\n", "\n").split("\n")
    out, i, n = [], 0, len(lines)
    task_counter = [0]

    def flush_para(buf):
        if buf:
            out.append("<p>" + inline(" ".join(x.strip() for x in buf)) + "</p>")
            buf.clear()

    def render_list(start):
        """Rend une liste (ul/ol, une imbrication) à partir de start, retourne l'index suivant."""
        j = start
        items = []  # (indent, kind, content)
        while j < n:
            ln = lines[j]
            m = TASK.match(ln) or UL.match(ln) or OL.match(ln)
            if m:
                ind = len(m.group(1).replace("\t", "    "))
                if TASK.match(ln):
                    mm = TASK.match(ln); items.append((ind, "task", mm.group(2).lower() == "x", mm.group(3)))
                elif UL.match(ln):
                    items.append((ind, "ul", None, m.group(2)))
                else:
                    items.append((ind, "ol", None, m.group(2)))
                j += 1
            elif ln.strip() == "" and j + 1 < n and (TASK.match(lines[j+1]) or UL.match(lines[j+1]) or OL.match(lines[j+1])):
                j += 1
            elif ln.startswith("  ") and items and ln.strip():
                ind, kind, chk, content = items[-1]
                items[-1] = (ind, kind, chk, content + " " + ln.strip()); j += 1
            else:
                break
        # build nested html
        base = min(it[0] for it in items)
        res = []
        open_stack = []  # tags
        def open_tag(kind):
            t = "ol" if kind == "ol" else "ul"
            res.append(f"<{t}>"); open_stack.append(t)
        def close_tag():
            res.append(f"</{open_stack.pop()}>")
        prev_ind = None
        for ind, kind, chk, content in items:
            level = 0 if ind <= base else 1
            if prev_ind is None:
                open_tag(kind)
            elif level == 1 and prev_ind == 0:
                res[-1] = res[-1][:-5]  # retire </li>
                open_tag(kind)
            elif level == 0 and prev_ind == 1:
                close_tag(); res.append("</li>")
            if kind == "task":
                key = f"{relpath}#{task_counter[0]}"; task_counter[0] += 1
                dflt = ' data-md-default="1"' if chk else ''
                res.append(f'<li class="task"><label><input type="checkbox" data-mdkey="{html.escape(key)}"{dflt}><span>{inline(content)}</span></label></li>')
            else:
                res.append(f"<li>{inline(content)}</li>")
            prev_ind = level
        if prev_ind == 1:
            close_tag(); res.append("</li>")
        while open_stack:
            close_tag()
        out.append("".join(res))
        return j

    buf = []
    while i < n:
        ln = lines[i]
        s = ln.strip()
        if s.startswith("```"):
            flush_para(buf); j = i + 1; code = []
            while j < n and not lines[j].strip().startswith("```"):
                code.append(lines[j]); j += 1
            out.append("<pre><code>" + html.escape("\n".join(code)) + "</code></pre>"); i = j + 1; continue
        if s == "":
            flush_para(buf); i += 1; continue
        if re.match(r"^-{3,}$|^\*{3,}$", s):
            flush_para(buf); out.append("<hr>"); i += 1; continue
        m = HEAD.match(s)
        if m:
            flush_para(buf); lvl = len(m.group(1)); t = inline(m.group(2))
            out.append(f'<h{lvl} id="{slug(t)}">{t}</h{lvl}>'); i += 1; continue
        if s.startswith(">"):
            flush_para(buf); j = i; q = []
            while j < n and (lines[j].strip().startswith(">") or (lines[j].strip() == "" and j + 1 < n and lines[j+1].strip().startswith(">"))):
                q.append(re.sub(r"^\s*>\s?", "", lines[j])); j += 1
            out.append("<blockquote>" + md_to_html("\n".join(q), relpath + ">") + "</blockquote>"); i = j; continue
        if s.startswith("|"):
            flush_para(buf); j = i; rows = []
            while j < n and lines[j].strip().startswith("|"):
                rows.append(lines[j].strip()); j += 1
            cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows]
            body = []
            hdr = cells[0]; rest = cells[2:] if len(cells) > 1 and re.match(r"^[\s|:-]+$", rows[1]) else cells[1:]
            body.append("<thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in hdr) + "</tr></thead>")
            body.append("<tbody>" + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rest) + "</tbody>")
            out.append('<div class="tablewrap"><table>' + "".join(body) + "</table></div>"); i = j; continue
        if TASK.match(ln) or UL.match(ln) or OL.match(ln):
            flush_para(buf); i = render_list(i); continue
        buf.append(ln); i += 1
    flush_para(buf)
    return "\n".join(out)

# ---------------------------------------------------------------- collect docs
def collect_docs():
    docs = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
        for fn in sorted(filenames):
            if not fn.lower().endswith(".md") or fn.startswith(".") or fn == "CLAUDE.md":
                continue
            if dirpath == ROOT and fn in SKIP_RACINE:
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, ROOT).replace(os.sep, "/")
            txt = open(full, encoding="utf-8").read()
            m = re.search(r"^#\s+(.+)$", txt, re.M)
            title = m.group(1).strip() if m else fn
            folder = rel.split("/")[0] if "/" in rel else "Racine"
            docs.append({"path": rel, "folder": folder, "title": title,
                         "mtime": datetime.datetime.fromtimestamp(os.path.getmtime(full)).strftime("%d.%m.%Y %H:%M"),
                         "html": md_to_html(txt, rel),
                         "raw": txt})
    return docs

def main():
    import build_v2
    build_v2.main()


if __name__ == "__main__":
    main()
