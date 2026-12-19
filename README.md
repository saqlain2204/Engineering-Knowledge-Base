<p align="center">
  <img src="assets/logo.svg" width="96" height="96" alt="Engineering Knowledge Base logo">
</p>

<h1 align="center">Engineering Knowledge Base</h1>

<p align="center">
  <strong>Free, beginner-friendly guides and interactive labs for AI engineering, math for ML, CS fundamentals, Docker and Kubernetes, and graph ML.</strong>
</p>

<p align="center">
  <a href="https://engineering.msaqlain.com"><strong>Live site</strong></a>
  &nbsp;&middot;&nbsp;
  <a href="https://github.com/saqlain2204/Engineering-Knowledge-Base">GitHub</a>
  &nbsp;&middot;&nbsp;
  <a href="https://github.com/saqlain2204/Engineering-Knowledge-Base/issues">Issues</a>
</p>

<p align="center">
  <a href="https://engineering.msaqlain.com"><img src="https://img.shields.io/badge/live%20site-engineering.msaqlain.com-5eead4?labelColor=0b1220" alt="Live site"></a>
  <a href="https://github.com/saqlain2204/Engineering-Knowledge-Base/actions/workflows/site-checks.yml"><img src="https://github.com/saqlain2204/Engineering-Knowledge-Base/actions/workflows/site-checks.yml/badge.svg" alt="Site checks"></a>
  <a href="LICENSE-CODE"><img src="https://img.shields.io/badge/code%20license-MIT-1b7f5a" alt="Code license: MIT"></a>
  <a href="LICENSE-CONTENT"><img src="https://img.shields.io/badge/content%20license-CC%20BY%204.0-006EB9" alt="Content license: CC BY 4.0"></a>
  <a href="https://github.com/saqlain2204/Engineering-Knowledge-Base/stargazers"><img src="https://img.shields.io/github/stars/saqlain2204/Engineering-Knowledge-Base?style=social" alt="GitHub stars"></a>
</p>

## What's inside

- **130+ pages** of written guides, from first principles to production topics
- **Five subjects:** AI Engineering, Math for ML and DL, CS Fundamentals, Docker and Kubernetes, and Graph Machine Learning
- **16 interactive labs** that run in the browser, with no account and no libraries
- **An AI Engineer interview pack** with an overview and 14 topic pages (complete), built from real interview reports
- **Interactive roadmaps:** clickable AI Engineer (70 topics, 7 specializations), ML Engineer (69 topics, 6 specializations), Research Engineer (63 topics, 6 research areas) MLOps Engineer (57 topics, 4 specializations) and Backend & DevOps Engineer (60 topics, 4 specializations) roadmaps with progress saved in your browser
- Typeset formulas with a "where" line for each symbol, and SVG diagrams (not ASCII boxes)

<p align="center">
  <img src="assets/readme/lab-attention.png" alt="The self-attention lab, showing Q, K and V and the attention weights in the browser" width="820">
</p>

<p align="center"><sub>Self-attention lab. Step through Q, K and V and watch the weights change.</sub></p>

<p align="center">
  <img src="assets/readme/lab-sampling.gif" alt="The LLM sampling lab: moving the temperature slider changes the token odds" width="820">
</p>

<p align="center"><sub>LLM sampling lab. Move the temperature slider and the token odds update in real time.</sub></p>

<p align="center">
  <img src="assets/readme/diagram-transformers.png" alt="Transformer architecture diagram from the LLMs guide" width="820">
</p>

<p align="center"><sub>SVG diagrams, with checked layout so arrows end on boxes and labels do not overlap.</sub></p>

<p align="center">
  <img src="assets/readme/formula-vectors.png" alt="A typeset formula from the Math for ML guides, with a where-legend under it" width="820">
</p>

<p align="center"><sub>Math for ML. Every display formula has a short "where" line that explains each symbol.</sub></p>

If this helps you, a [star on the repo](https://github.com/saqlain2204/Engineering-Knowledge-Base) helps other people find it.

## Overview

Engineering Knowledge Base is a static learning site organized by subject. Each subject typically includes:

| Track | Description |
|-------|-------------|
| **Learn** | Guides with concepts, worked examples, diagrams, and code snippets |
| **Interactive Labs** | Small in-browser simulators you can poke (see below) |
| **Interview Guide** | Role-by-role interview prep packs built from real interview reports (see below) |
| **Research** | Selected paper breakdowns and book-length references (where available) |

Pages use relative links and work locally or on any static host. Every page has a light and a dark theme (it follows your system setting until you pick one with the toggle in the top bar). Site search uses fuzzy matching over a generated index.

## Quick start

Clone the repository and open `index.html`, or serve the repo root:

```bash
git clone https://github.com/saqlain2204/Engineering-Knowledge-Base.git
cd Engineering-Knowledge-Base
python -m http.server 8080
```

Open [http://localhost:8080](http://localhost:8080).

**Important:** Open the repository root (`Engineering-Knowledge-Base/`), not the `AI Engineer/` folder alone. Shared assets (`styles.css`, `assets/`) live at the repo root.

## Content

### AI Engineering

| Track | Path | Pages |
|-------|------|------:|
| Hub | [`AI Engineer/ai-engineering.html`](AI%20Engineer/ai-engineering.html) | 1 |
| Learn | [`AI Engineer/learn/`](AI%20Engineer/learn/) | 34 |
| Research | [`AI Engineer/research/`](AI%20Engineer/research/) | 2 |

Topics are grouped by category (for example `Training-Pipeline/`, `Prompting-and-Retrieval/`). The learn hub has a suggested reading order from classical ML to LLM apps, and pages on it have Previous / Next links.

### CS Fundamentals

| Track | Path | Pages |
|-------|------|------:|
| Hub | [`CS-Fundamentals/cs-fundamentals.html`](CS-Fundamentals/cs-fundamentals.html) | 1 |
| Learn | [`CS-Fundamentals/learn/`](CS-Fundamentals/learn/) | 27 |

Operating systems, databases, and computer networks from zero, grouped by subject (`Operating-Systems/`, `Databases/`, `Computer-Networks/`), plus end-to-end walkthroughs in `Scenarios/`. Pages in the suggested reading order have Previous / Next links, written by `scripts/update-prev-next.py`.

### Docker & Kubernetes

| Track | Path | Pages |
|-------|------|------:|
| Hub | [`Docker-Kubernetes/docker-kubernetes.html`](Docker-Kubernetes/docker-kubernetes.html) | 1 |
| Learn | [`Docker-Kubernetes/learn/`](Docker-Kubernetes/learn/) | 18 |
| Cheat sheets | [`Docker-Kubernetes/cheatsheets/`](Docker-Kubernetes/cheatsheets/) | 3 |

Docker, Kubernetes (architecture, workloads, scheduling, autoscaling, networking, storage, security, observability, GPUs, debugging broken pods, operators and custom resources), and DevOps/MLOps (`DevOps/`, including infrastructure as code). The learn pages have a suggested reading order with Previous / Next links.

### Graph Machine Learning

| Track | Path | Pages |
|-------|------|------:|
| Hub | [`Graph ML/graph-ml.html`](Graph%20ML/graph-ml.html) | 1 |
| Learn | [`Graph ML/learn/`](Graph%20ML/learn/) | 13 |
| Formulas | [`Graph ML/formulas/`](Graph%20ML/formulas/) | 1 |
| Papers hub | [`Graph ML/research/`](Graph%20ML/research/) | 1 |

### Math for ML & DL

| Track | Path | Pages |
|-------|------|------:|
| Hub (with the full syllabus) | [`Math-for-ML/math-for-ml.html`](Math-for-ML/math-for-ml.html) | 1 |
| Learn | [`Math-for-ML/learn/`](Math-for-ML/learn/) | 26 |

The math of ML and deep learning from zero, grouped by part (`Foundations/`, `Linear-Algebra/`, `Calculus/`, `Probability/`, and later `Statistics/` and so on). Every display formula has a "where" legend that explains each symbol. Diagrams live in `scripts/diagrams_math.py` (`python3 scripts/diagrams_math.py`, `--check` in CI).

### Interview Guide

Prep packs for technical interviews, one per role. Each pack has an overview (the loop, the round types, study plans) and deep topic pages: concepts from scratch, real question patterns with sources, worked model answers, follow-ups, common mistakes and a revision checklist. Packs link to the learn guides and labs instead of repeating them. Interview Q&A lives only in this section.

| Pack | Path | Pages |
|------|------|-------|
| Hub | [`interview-guide/index.html`](interview-guide/index.html) | 1 |
| AI Engineer | [`interview-guide/ai-engineer/`](interview-guide/ai-engineer/) | 15 (overview + 14 topics, complete) |
| ML Engineer, Backend, MLOps, Research Engineer | planned | |

To add a pack, follow [`interview-guide/ROLE-PACK-TEMPLATE.md`](interview-guide/ROLE-PACK-TEMPLATE.md). Pack diagrams live in `scripts/diagrams_interview.py` (`python3 scripts/diagrams_interview.py`, `--check` in CI), pack styles in `assets/interview-guide.css`, and `check-links.py` fails if a pack page is missing from its pack's `index.html`.

### Roadmaps

| Roadmap | Path | Topics |
|---------|------|-------:|
| Hub (ready and planned roadmaps) | [`roadmaps/index.html`](roadmaps/index.html) | |
| AI Engineer (zero to advanced, 7 specializations) | [`roadmaps/ai-engineer.html`](roadmaps/ai-engineer.html) | 70 |
| ML Engineer (zero to production ML, 6 specializations) | [`roadmaps/ml-engineer.html`](roadmaps/ml-engineer.html) | 69 |
| Research Engineer (zero to frontier research engineering, 6 research areas) | [`roadmaps/research-engineer.html`](roadmaps/research-engineer.html) | 63 |
| MLOps Engineer (zero to running ML and LLM systems in production, 4 specializations) | [`roadmaps/mlops-engineer.html`](roadmaps/mlops-engineer.html) | 57 |
| Backend & DevOps Engineer (zero to building and running reliable services, 4 specializations) | [`roadmaps/backend-devops-engineer.html`](roadmaps/backend-devops-engineer.html) | 60 |
| Data Scientist (zero to experiments, causal inference and applied ML, 5 specializations) | [`roadmaps/data-scientist.html`](roadmaps/data-scientist.html) | 51 |

Each roadmap is one JSON file in `roadmaps/data/` drawn by a shared renderer (`assets/roadmap.js`, `assets/roadmap.css`): stages down a main line, topics on both sides, specializations at the bottom, a side panel per topic (what it is, why it matters, what to learn, time, prerequisites, links) and progress checkboxes stored in `localStorage`. `python3 scripts/build-roadmaps.py` validates the JSON (every prerequisite and internal link must exist) and writes `roadmaps/data/<id>.js` and the plain-HTML topic list inside each roadmap page, so the content is indexed and readable without JavaScript; `--check` runs in CI. The format is described in [`docs/roadmap-format.md`](docs/roadmap-format.md).

### Interactive Labs

| Lab | Path |
|-----|------|
| Hub | [`Interactive Labs/index.html`](Interactive%20Labs/index.html) |
| Vectors and matrices (dot product, projection, 2-D transforms) | [`Interactive Labs/vectors-matrices.html`](Interactive%20Labs/vectors-matrices.html) |
| Linear systems (Gaussian elimination step by step, rank, solutions) | [`Interactive Labs/linear-systems.html`](Interactive%20Labs/linear-systems.html) |
| Eigenvector explorer (eigenvalues, eigen-lines, power iteration) | [`Interactive Labs/eigenvectors.html`](Interactive%20Labs/eigenvectors.html) |
| SVD and low-rank (rotate-stretch-rotate, rank-k image compression) | [`Interactive Labs/svd-low-rank.html`](Interactive%20Labs/svd-low-rank.html) |
| Einsum and broadcasting (indices, loops, FLOPs, contraction order, shape alignment) | [`Interactive Labs/einsum-broadcasting.html`](Interactive%20Labs/einsum-broadcasting.html) |
| Gradient descent playground (loss surfaces, learning rate, momentum, sign descent, Adam, curvature) | [`Interactive Labs/gradient-descent.html`](Interactive%20Labs/gradient-descent.html) |
| Taylor and Newton lab (Taylor polynomials, radius of convergence, Newton vs gradient descent, damping) | [`Interactive Labs/taylor-newton.html`](Interactive%20Labs/taylor-newton.html) |
| Backprop lab (forward and backward pass step by step, gradient check, gradient steps) | [`Interactive Labs/backprop.html`](Interactive%20Labs/backprop.html) |
| Autodiff lab (formula to trace, forward and reverse mode step by step, finite-difference check, cost) | [`Interactive Labs/autodiff.html`](Interactive%20Labs/autodiff.html) |
| Probability Distributions & Sampling Lab (7 distributions including 2D Gaussian, Monte Carlo overlays, LLN and CLT) | [`Interactive Labs/distribution-explorer.html`](Interactive%20Labs/distribution-explorer.html) |
| Self-attention, step by step | [`Interactive Labs/attention.html`](Interactive%20Labs/attention.html) |
| LLM sampling (temperature, top-k, top-p, min-p) | [`Interactive Labs/sampling.html`](Interactive%20Labs/sampling.html) |
| LLM GPU memory (weights, KV cache, context length) | [`Interactive Labs/llm-memory.html`](Interactive%20Labs/llm-memory.html) |
| CPU scheduling (FCFS, SJF, SRTF, RR, Priority) | [`Interactive Labs/cpu-scheduling.html`](Interactive%20Labs/cpu-scheduling.html) |
| Page replacement (FIFO, LRU, OPT) | [`Interactive Labs/page-replacement.html`](Interactive%20Labs/page-replacement.html) |
| Load balancing (p99 latency with a slow server) | [`Interactive Labs/load-balancing.html`](Interactive%20Labs/load-balancing.html) |
| Subnet calculator | [`Interactive Labs/subnet-calculator.html`](Interactive%20Labs/subnet-calculator.html) |

Labs are plain HTML and JavaScript with no libraries. They share `assets/labs.css`, work on phones, and follow the site theme. Related guides link to them.

Page counts exclude each track's own hub page (for example `learn/docker-kubernetes-learn.html`).

## Project structure

```
Engineering-Knowledge-Base/
├── index.html
├── .github/workflows/site-checks.yml   # CI: fails a PR if generated files are stale, a link is broken, or a diagram is invalid
├── 404.html               # Custom not-found page (root-relative links; served by the host for missing URLs)
├── styles.css               # Whole site design, light and dark themes
├── assets/
│   ├── logo.svg
│   ├── og-image.png         # Social share image (1200x630)
│   ├── labs.css             # Shared styles for the interactive labs
│   ├── math.js              # Renders \( \) and \[ \] math with the self-hosted KaTeX in assets/katex/
│   ├── site.js              # Theme toggle, mobile menu, path normalization for local browsing, code copy buttons, section links, back-to-top, reading time, progress bar, skip link, TOC highlight
│   ├── search.js            # Fuzzy site search
│   ├── search-index.js      # Generated index (commit with content changes)
│   ├── search-index.json
│   ├── interview-guide.css  # Styles for the Interview Guide (Q&A blocks, checklists, tags)
│   ├── roadmap.js           # Shared roadmap renderer (graph, side panel, progress in localStorage)
│   └── roadmap.css          # Roadmap styles
├── sitemap.xml             # Generated with the search index (https://engineering.msaqlain.com)
├── robots.txt              # Allows search engines and AI crawlers, points at sitemap.xml
├── llms.txt                # Site map for AI assistants (https://llmstxt.org), generated
├── scripts/
│   ├── apply-layout.py         # Shared head tags (theme, canonical, Open Graph, JSON-LD), top bar, and footer on every page
│   ├── diagrams.py             # Inline SVG architecture diagrams, with layout checks (text fits, no overlaps, arrows end on boxes)
│   ├── diagram_core.py         # Shared diagram pieces and layout checks; diagrams_*.py hold the diagrams for each subject
│   ├── check-ascii-diagrams.py # Fails when a page draws a diagram with ASCII or box-drawing characters instead of an SVG
│   ├── build-search-index.py   # Search index, sitemap.xml (with lastmod), robots.txt, and llms.txt builder (Python 3, no dependencies)
│   ├── build-search-index.ps1  # Wrapper that calls the Python builder
│   ├── check-links.py          # Internal link and #anchor checker; also fails if a learn page is missing from its learn hub
│   ├── check-pages.py          # Page basics: one title and h1, meta description, viewport, unique ids, no em dashes, balanced tags
│   ├── update-prev-next.py     # Previous / Next links along a track's reading order
│   ├── build-roadmaps.py       # Validates roadmaps/data/*.json and writes the roadmap data scripts and static topic lists
│   └── diagrams_interview.py   # SVG diagrams for the Interview Guide pages (same checks as diagrams.py)
├── interview-guide/        # Interview Guide hub, ROLE-PACK-TEMPLATE.md, one folder per role pack
├── roadmaps/               # Roadmaps hub, one page per roadmap, data/<id>.json (source) and data/<id>.js (generated)
├── Interactive Labs/       # Lab hub and one HTML file per lab
└── AI Engineer/
    ├── ai-engineering.html
    ├── index.html           # Redirects to subject hub
    ├── learn/
    └── research/
```

## Tech stack

| Layer | Choice |
|-------|--------|
| Markup | HTML5 |
| Styling | CSS (`styles.css`, `assets/labs.css`), light and dark themes |
| Search and labs | Vanilla JS (no frameworks, no bundler) |
| Hosting | Static file server |

## Search index

After adding or renaming pages:

```bash
python3 scripts/build-search-index.py
```

(`powershell -File scripts/build-search-index.ps1` still works and calls the same script.) Commit the updated `assets/search-index.js`, `assets/search-index.json`, `sitemap.xml`, `robots.txt`, and `llms.txt` with your changes. Never edit these files by hand.

## Shared layout and diagrams

The top bar, footer, theme script, and SEO tags (canonical URL, Open Graph, Twitter card, JSON-LD) are written into every page by one script. After adding a page or changing the nav:

```bash
python3 scripts/apply-layout.py           # rewrites the marked blocks; safe to run again
python3 scripts/apply-layout.py --check   # exits 1 if any page is out of date
```

Architecture diagrams are defined in `scripts/diagrams.py` and written into pages as inline SVG (never as images in a README). The script checks each diagram before writing it: text must fit its box, boxes must not overlap, arrows must start and end on box edges, and labels must not sit on lines or boxes.

```bash
python3 scripts/diagrams.py               # validate and write all diagrams
python3 scripts/diagrams.py --check       # exits 1 on a layout problem or a stale page
python3 scripts/check-ascii-diagrams.py  # exits 1 if a <pre> block draws a diagram with text characters
```

The diagrams for each subject live in `scripts/diagrams_*.py`; the shared pieces are in `scripts/diagram_core.py`. Real directory trees and terminal output that use box characters are marked `<pre class="tree">` or `<pre class="output">` so the ASCII check skips them.

## Previous / Next links

When you add a page to a track's suggested reading order, add it to the list in `scripts/update-prev-next.py` too, then run:

```bash
python3 scripts/update-prev-next.py
```

The script rewrites the block between `<!-- prev-next:start -->` and `<!-- prev-next:end -->` on every page in the order, so running it again is safe.

## Checking links and pages

```bash
python3 scripts/check-links.py            # whole site; exits 1 if any internal link or #anchor is broken,
                                          # or if a learn page is not linked from its track's learn hub
python3 scripts/check-links.py AI\ Engineer   # one folder
```

```bash
python3 scripts/check-pages.py            # every page: title, description, viewport, one <h1>, unique ids, canonical link,
                                          # titles and descriptions unique across the site,
                                          # no em dashes, and balanced tags (a raw "<" in math breaks a page)
```

## Writing math

Formulas are typeset with KaTeX, self-hosted in `assets/katex/`. `apply-layout.py` adds the KaTeX CSS and `assets/math.js` to any page that contains math, so just write LaTeX:

- Inline, inside a sentence: `\( \sigma(z) = 1 / (1 + e^{-z}) \)`.
- Display, centered in its own box (it scrolls sideways on small screens): `<div class="equation">\[ \mathrm{softmax}(z)_i = \frac{e^{z_i}}{\sum_j e^{z_j}} \]</div>`.
- Under every display formula, add a "where" legend that explains each symbol in plain words, one row per symbol:
  ```html
  <div class="equation">\[ \|\mathbf{x}\|_2 = \sqrt{\sum_i x_i^2} \]</div>
  <dl class="math-legend">
    <div><dt>\(\|\mathbf{x}\|_2\)</dt><dd>the length of the vector \(\mathbf{x}\)</dd></div>
    <div><dt>\(x_i\)</dt><dd>its component number \(i\)</dd></div>
  </dl>
  ```
  Pure arithmetic whose every number is explained in the sentence before it may opt out with `data-legend="none"` on its block. Every page follows this rule; there is no allowlist.
- `$` is not a math delimiter, so prices like $10 are safe.
- Never put a formula in a `<blockquote>`, `<pre>` or `<code>`. Real code stays in `<pre><code>`; if code trips the checker, mark it `<pre data-math="code">`.
- Escape `<`, `>` and `&` as `&lt;`, `&gt;` and `&amp;` inside math, like anywhere else in HTML.

```bash
python3 scripts/check-math.py   # fails on math in quotes/pre/code, unbalanced or raw delimiters, any formula KaTeX cannot parse (needs node), and a display formula with no legend
```

All of these checks, plus `check-math.py`, `update-prev-next.py --check`, `apply-layout.py --check`, `diagrams.py --check`, `check-ascii-diagrams.py`, and a stale generated-files check, run automatically on every pull request (`.github/workflows/site-checks.yml`).

## Contributing

1. Fork the repository.
2. Create a branch (for example `add-eval-guide`).
3. Match existing page structure: breadcrumbs and relative paths. Run `scripts/apply-layout.py` for the top bar and footer.
4. Regenerate the search index if pages changed, and run the checks.
5. Open a pull request against `main`.

See [CONTRIBUTING.md](CONTRIBUTING.md) for path conventions and file naming.

## Deployment

Deploy the repository root to GitHub Pages, Cloudflare Pages, Netlify, or similar. No build step is required.

Production site: [https://engineering.msaqlain.com](https://engineering.msaqlain.com)

## License

This project is dual-licensed. See [LICENSE](LICENSE) for the short overview.

- **Software** (scripts, JavaScript, CSS, and the interactive labs): [MIT License](LICENSE-CODE)
- **Educational content** (written guides, interview material, and diagrams): [Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE-CONTENT)

Copyright (c) 2026 Mohammed Saqlain.

## Acknowledgments

Maintained by [@saqlain2204](https://github.com/saqlain2204). External sources cited on learn pages belong to their respective authors.
