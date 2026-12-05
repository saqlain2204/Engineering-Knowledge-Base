#!/usr/bin/env python3
"""Build and check the roadmaps (roadmaps/).

Each roadmap has one data file, roadmaps/data/<id>.json, in the shared format
described in docs/roadmap-format.md. This script:

  1. checks the data: every stage and branch lists known nodes, every node is
     placed exactly once, levels are core / recommended / optional, every
     prerequisite exists and comes earlier in the reading order, every internal
     link points to a real page (and a real #id), outside links use https, and
     no text uses an em dash.
  2. fills in a missing link title from the target page's <h1>.
  3. writes roadmaps/data/<id>.js, the same data as a script, so the page also
     works when opened from disk (fetch() of a local JSON file is blocked there).
  4. writes the plain list of every topic into roadmaps/<id>.html between
     <!-- roadmap:list:start --> and <!-- roadmap:list:end -->. That list is what
     search engines, the site search, screen readers and no-JS readers see; the
     interactive graph is drawn from the same data by assets/roadmap.js.

Usage:
  python3 scripts/build-roadmaps.py           # check and write
  python3 scripts/build-roadmaps.py --check   # CI: fail on bad data or stale files
"""
import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "roadmaps" / "data"
LEVELS = ("core", "recommended", "optional")
LINK_TYPES = {"kb": "On this site", "lab": "Interactive labs", "math": "Math for ML pages",
              "interview": "Interview Guide", "external": "Outside resources"}
REQUIRED = ("title", "level", "time", "what", "why", "learn", "links", "prereqs")
START, END = "<!-- roadmap:list:start -->", "<!-- roadmap:list:end -->"
EM_DASH = re.compile("\u2014|&mdash;")

_ids, _h1 = {}, {}


def page_ids(path):
    if path not in _ids:
        _ids[path] = set(re.findall(r'\bid="([^"]+)"', path.read_text(encoding="utf-8")))
    return _ids[path]


def page_h1(path):
    if path not in _h1:
        m = re.search(r"<h1[^>]*>([\s\S]*?)</h1>", path.read_text(encoding="utf-8"))
        _h1[path] = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m.group(1))).strip()) if m else path.stem
    return _h1[path]


def order_of(rm):
    seq = []
    for group in rm["stages"] + rm["branches"]:
        seq.extend(group["nodes"])
    return seq


def validate(rm, name):
    errs = []
    nodes = rm.get("nodes", {})
    seq = order_of(rm)
    seen = set()
    for nid in seq:
        if nid not in nodes:
            errs.append(f"{name}: stage or branch lists unknown node {nid!r}")
        if nid in seen:
            errs.append(f"{name}: node {nid!r} is placed twice")
        seen.add(nid)
    for nid in nodes:
        if nid not in seen:
            errs.append(f"{name}: node {nid!r} is not placed in any stage or branch")
        if not re.fullmatch(r"[a-z0-9-]+", nid):
            errs.append(f"{name}: node id {nid!r} must be lowercase letters, digits and dashes")
    pos = {nid: i for i, nid in enumerate(seq)}
    for nid, n in nodes.items():
        for key in REQUIRED:
            if key not in n or n[key] in ("", None):
                errs.append(f"{name}: node {nid!r} has no {key!r}")
        if n.get("level") not in LEVELS:
            errs.append(f"{name}: node {nid!r} level must be one of {LEVELS}")
        if not n.get("learn"):
            errs.append(f"{name}: node {nid!r} has an empty 'learn' list")
        if not n.get("links"):
            errs.append(f"{name}: node {nid!r} has no links")
        for p in n.get("prereqs", []):
            if p not in nodes:
                errs.append(f"{name}: node {nid!r} has unknown prerequisite {p!r}")
            elif nid in pos and p in pos and pos[p] >= pos[nid]:
                errs.append(f"{name}: prerequisite {p!r} of {nid!r} must come earlier in the reading order")
        for link in n.get("links", []):
            t, href = link.get("type"), link.get("href", "")
            if t not in LINK_TYPES:
                errs.append(f"{name}: node {nid!r} link {href!r} has unknown type {t!r}")
            if t == "external":
                if not href.startswith(("https://", "http://incompleteideas.net/")):
                    errs.append(f"{name}: node {nid!r} outside link {href!r} must use https")
                if not link.get("title"):
                    errs.append(f"{name}: node {nid!r} outside link {href!r} needs a title")
                continue
            path_part, _, frag = href.partition("#")
            target = ROOT / unquote(path_part)
            if not target.is_file():
                errs.append(f"{name}: node {nid!r} links to missing page {href!r}")
                continue
            if frag and frag not in page_ids(target):
                errs.append(f"{name}: node {nid!r} links to missing #{frag} in {path_part}")
        blob = json.dumps(n, ensure_ascii=False)
        if EM_DASH.search(blob):
            errs.append(f"{name}: node {nid!r} uses an em dash; use ' - ' or a comma")
    for g in rm["stages"] + rm["branches"]:
        for key in ("id", "title", "summary", "nodes"):
            if not g.get(key):
                errs.append(f"{name}: stage or branch {g.get('id')!r} has no {key!r}")
    return errs


def resolved(rm):
    out = json.loads(json.dumps(rm))
    for n in out["nodes"].values():
        for link in n["links"]:
            if link["type"] != "external" and not link.get("title"):
                link["title"] = page_h1(ROOT / unquote(link["href"].partition("#")[0]))
    return out


def esc(s):
    return html.escape(s, quote=True)


def href_from_roadmaps(h):
    return h if h.startswith(("http://", "https://")) else "../" + h


def weeks(t):
    """Upper end of a time label such as '2 to 3 weeks', for the stage totals ('ongoing' counts 0)."""
    m = re.findall(r"\d+", t)
    return int(m[-1]) if m and "week" in t else 0


def static_list(rm):
    nodes = rm["nodes"]
    lines = [START, '<div class="rm-list-body">']

    def group_html(kicker, g):
        total = sum(weeks(nodes[nid]["time"]) for nid in g["nodes"])
        lines.append(f'<section class="rm-list-group" id="list-{esc(g["id"])}">')
        lines.append(f'  <h3>{esc(kicker)}: {esc(g["title"])}</h3>')
        lines.append(f'  <p>{esc(g["summary"])}' + (f' Up to about {total} weeks at {rm["hoursPerWeek"]} hours a week if you do every topic.' if total else "") + '</p>')
        for nid in g["nodes"]:
            n = nodes[nid]
            lines.append(f'  <article class="rm-list-item rm-{n["level"]}" id="topic-{nid}">')
            lines.append(f'    <h4>{esc(n["title"])}</h4>')
            meta = f'<span class="rm-badge rm-badge-{n["level"]}">{n["level"].capitalize()}</span> <span class="rm-time">{esc(n["time"])}</span>'
            if n.get("trending"):
                meta += ' <span class="rm-badge rm-badge-trend">Trending</span>'
            lines.append(f'    <p class="rm-list-meta">{meta}</p>')
            lines.append(f'    <p><strong>What it is.</strong> {esc(n["what"])}</p>')
            lines.append(f'    <p><strong>Why it matters.</strong> {esc(n["why"])}</p>')
            if n.get("trending"):
                lines.append(f'    <p><strong>What is new.</strong> {esc(n["trending"])}</p>')
            lines.append('    <p><strong>What to learn:</strong></p>')
            lines.append('    <ul>' + "".join(f"<li>{esc(x)}</li>" for x in n["learn"]) + '</ul>')
            if n["prereqs"]:
                pre = ", ".join(f'<a href="#topic-{p}">{esc(nodes[p]["title"])}</a>' for p in n["prereqs"])
                lines.append(f'    <p><strong>Learn first:</strong> {pre}</p>')
            lines.append('    <p><strong>Learn it here:</strong></p>')
            lines.append('    <ul>' + "".join(
                f'<li><a href="{esc(href_from_roadmaps(l["href"]))}"' + (' rel="noopener noreferrer"' if l["type"] == "external" else "") +
                f'>{esc(l["title"])}</a> <span class="rm-link-kind">({LINK_TYPES[l["type"]].lower()})</span>' +
                (f' <span class="rm-link-note">{esc(l["note"])}</span>' if l.get("note") else "") + "</li>"
                for l in n["links"]) + '</ul>')
            lines.append('  </article>')
        lines.append('</section>')

    for i, st in enumerate(rm["stages"]):
        group_html(f"Stage {i + 1}", st)
    for br in rm["branches"]:
        group_html("Specialization", br)
    lines.append('</div>')
    lines.append(END)
    return "\n".join(lines)


def main():
    check = "--check" in sys.argv
    problems, stale = [], []
    files = sorted(DATA.glob("*.json"))
    for f in files:
        rm = json.loads(f.read_text(encoding="utf-8"))
        name = f.name
        if rm.get("id") != f.stem:
            problems.append(f"{name}: 'id' must be {f.stem!r}")
        errs = validate(rm, name)
        problems += errs
        if errs:
            continue
        full = resolved(rm)
        js = ("// Auto-generated by scripts/build-roadmaps.py from roadmaps/data/" + name + ". Edit the JSON, not this file.\n"
              "window.EKB_ROADMAPS = window.EKB_ROADMAPS || {};\n"
              f"window.EKB_ROADMAPS[{json.dumps(rm['id'])}] = " + json.dumps(full, ensure_ascii=False, indent=1) + ";\n")
        jsf = DATA / (f.stem + ".js")
        if not jsf.exists() or jsf.read_text(encoding="utf-8") != js:
            stale.append(jsf.relative_to(ROOT).as_posix())
            if not check:
                jsf.write_text(js, encoding="utf-8")
        page = ROOT / "roadmaps" / (f.stem + ".html")
        if not page.exists():
            problems.append(f"{name}: page roadmaps/{f.stem}.html is missing")
            continue
        text = page.read_text(encoding="utf-8")
        if START not in text or END not in text:
            problems.append(f"roadmaps/{f.stem}.html has no {START} ... {END} markers")
            continue
        new = re.sub(re.escape(START) + r"[\s\S]*?" + re.escape(END), lambda m: static_list(full), text, count=1)
        if new != text:
            stale.append(page.relative_to(ROOT).as_posix())
            if not check:
                page.write_text(new, encoding="utf-8")
        gaps = [(nid, n["gap"]) for nid, n in rm["nodes"].items() if n.get("gap")]
        if not check:
            print(f"{name}: {len(rm['nodes'])} nodes, {len(rm['stages'])} stages, {len(rm['branches'])} branches; "
                  f"{len(gaps)} nodes point at content the site does not have yet:")
            for nid, g in gaps:
                print(f"  - {nid}: {g}")
    for p in problems:
        print("PROBLEM", p)
    if check:
        for s in stale:
            print("stale:", s, "(run python3 scripts/build-roadmaps.py)")
    print(f"{len(files)} roadmap(s), {len(problems)} problem(s), {len(stale)} file(s) {'stale' if check else 'updated'}")
    return 1 if problems or (check and stale) else 0


if __name__ == "__main__":
    sys.exit(main())
