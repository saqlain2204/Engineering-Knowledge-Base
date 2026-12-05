# Roadmap data format

Every roadmap on the site is one JSON file in `roadmaps/data/<id>.json`. A shared renderer
(`assets/roadmap.js` and `assets/roadmap.css`) draws it, so a new roadmap needs no new code.

## Files for one roadmap

| File | Written by | What it is |
|------|------------|------------|
| `roadmaps/data/<id>.json` | you | The source of truth: stages, branches and topics |
| `roadmaps/data/<id>.js` | `scripts/build-roadmaps.py` | The same data as `window.EKB_ROADMAPS["<id>"] = {...}`, so pages work from `file://` too |
| `roadmaps/<id>.html` | you, plus the script | The page. The script fills the block between `<!-- roadmap:list:start -->` and `<!-- roadmap:list:end -->` with a plain-HTML list of every topic (for search engines, `llms.txt`, printing and readers without JavaScript) |
| `roadmaps/index.html` | you | The hub. Add a card with `data-rm-progress="<id>"` so it shows the reader's progress |

Run `python3 scripts/build-roadmaps.py` after every change. CI runs it with `--check`.

## Top level

```json
{
  "id": "ai-engineer",
  "title": "AI Engineer Roadmap",
  "subtitle": "One line under the title",
  "updated": "2026-12-05",
  "hoursPerWeek": 10,
  "levels": { "core": "...", "recommended": "...", "optional": "..." },
  "stages": [ { "id": "start", "title": "...", "summary": "...", "nodes": ["python-basics", "git"] } ],
  "branchesIntro": "Shown in the fork box above the specializations.",
  "branches": [ { "id": "nlp", "title": "NLP", "summary": "...", "nodes": ["nlp-1", "nlp-2", "nlp-3"] } ],
  "nodes": { "python-basics": { ... } }
}
```

- `stages` run top to bottom on the main line. Each stage lists its topic ids; the renderer puts the
  first half on the left and the rest on the right.
- `branches` are the specializations at the bottom. Their `nodes` run from beginner to advanced.
- Every node id must appear in exactly one stage or branch.

## A node

```json
"rag": {
  "title": "Retrieval-augmented generation (RAG)",
  "level": "core",
  "time": "3 weeks",
  "what": "One or two plain sentences: what it is.",
  "why": "One or two plain sentences: why it matters for the role.",
  "learn": ["Chunking documents", "Hybrid search", "Reranking"],
  "prereqs": ["embeddings", "prompting"],
  "trending": "Optional. Why this is new in 2025-2026, with a dated source in the page's sources.",
  "gap": "Optional. What this site still lacks for this topic; it feeds the explore backlog in docs/platform-plan.md.",
  "links": [
    { "type": "kb", "href": "AI Engineer/learn/Prompting-and-Retrieval/ai-engineering-rag.html" },
    { "type": "lab", "href": "Interactive Labs/attention.html" },
    { "type": "math", "href": "Math-for-ML/learn/Linear-Algebra/math-pca.html#steering" },
    { "type": "interview", "href": "interview-guide/ai-engineer/rag.html" },
    { "type": "external", "href": "https://example.org/", "title": "Title shown", "note": "optional short note" }
  ]
}
```

| Field | Rules |
|-------|-------|
| `level` | `core`, `recommended` or `optional` |
| `time` | Plain words, at about `hoursPerWeek` hours a week |
| `prereqs` | Ids of nodes that come earlier on the map |
| `links[].type` | `kb` (guides), `lab`, `math`, `interview` or `external` |
| `links[].href` | Internal links are paths from the site root, optionally with `#anchor`; the page and the anchor must exist. External links must use `https` |
| `links[].title` | Optional for internal links (the target page's `<h1>` is used); required for external links |

Writing rules are the same as for every page: simple English, short sentences, no em dashes,
and roughly 80% fundamentals and 20% trending topics.

## What the renderer does

- Draws stages, topics and specializations with SVG connectors that are recomputed on resize.
  Under 720px wide it switches to a single column with a rail on the left.
- Opens a side panel (a bottom sheet on phones) for a topic, with what, why, what to learn,
  prerequisites, what it leads to, links and previous/next buttons. `#topic-<id>` in the URL opens it.
- Saves ticked topics in `localStorage` under `ekb-roadmap-progress:<id>`. "Reset progress" clears them.
- Keyboard: Tab to a topic, arrow keys, Home and End to move, Enter to open, Escape to close.
