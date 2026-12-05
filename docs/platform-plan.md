# Platform plan

This is the living plan for the Engineering Knowledge Base. Every daily pull request reads it first and updates it last.

## North star

One free place where anyone can learn an engineering subject **from scratch to expert**: plain-English explanations, worked numbers, correct diagrams, typeset formulas with every symbol explained, interactive labs, practice problems, interview prep and roadmaps that connect it all.

A subject is not "done" when it has a few pages. It is done when a beginner can follow it in order to an expert level, and an expert can use it as a reference.

## How each day's work is chosen

1. **Explicit requests from the maintainer come first** (see "Current priorities").
2. The rest of the day's effort is split about **70% exploit, 30% explore**:
   - *Exploit*: deepen and finish what exists (missing pages in a started subject, legend retrofits, fixes, labs for existing pages).
   - *Explore*: start something new (a new subject, a new format such as roadmaps, quizzes or practice sets).
3. Inside any content work, about **80% fundamentals, 20% trending**. Trending material goes inside the subject it belongs to (for example RLVR under post-training, RoPE under matrices), marked as new, never in a separate "latest news" section.
4. **Finish over start.** Never ship a stub or an empty "coming soon" page. A syllabus entry can say "coming next"; a page either exists at full quality or it does not exist.
5. Every PR says what it picked, why, and what comes next, and appends a line to the PR log below.

## Current priorities (from the maintainer)

| # | Priority | Status |
|---|----------|--------|
| A | **Math for ML & DL** subject that covers everything (11-part syllabus on the hub) | Started 30 Nov 2026. As of 5 Dec 2026: hub, syllabus, learn hub, 11 deep pages (notation; vectors; matrices; span, basis and rank; linear systems; inverse and determinant; orthogonality, projections and least squares; eigenvalues and eigenvectors; symmetric and positive definite matrices; SVD and low rank; PCA from scratch, added 5 Dec), 4 labs |
| B | **AI Engineer interview pack** finished as a one-stop guide for every round | **Complete** (3 Dec 2026): overview + 14 topic pages. Behavioral rounds and the project deep dive added 3 Dec. Keeps getting small updates from new interview reports |
| C | **Roadmaps** with a real roadmap UI (AI Engineer from zero, branching into NLP, CV and more; clickable nodes; progress saved in the browser; a data format other roadmaps can reuse) | **Started 5 Dec 2026**: shared data format (`roadmaps/data/<id>.json`, see `docs/roadmap-format.md`), shared renderer and styles (`assets/roadmap.js`, `assets/roadmap.css`), validator and generator (`scripts/build-roadmaps.py`, in CI), Roadmaps hub, and the first roadmap: **AI Engineer** (70 topics, 9 stages, 7 specializations: NLP, CV, speech and audio, multimodal, RL and post-training research, MLOps and infra, AI safety). Next roadmaps: ML Engineer, MLOps, Backend and DevOps, Data Scientist, Research Engineer |
| - | Formula rule: KaTeX, never in quotes or code, a "where" legend under every display formula | Enforced by `scripts/check-math.py`; 14 legacy pages (48 formula blocks) still in `scripts/math-legend-allowlist.txt`, none of them AI Engineering pages (was 24 pages and 72 blocks before 5 Dec 2026, 26 and 113 before 3 Dec, 28 and 133 before 2 Dec, and 34 and 171 before 1 Dec) |
| - | Diagrams: SVG only, arrows that land on boxes, no overlapping text | Enforced by `scripts/diagrams*.py --check` and `check-ascii-diagrams.py` |

## Coverage map

Levels: **missing**, **started** (a few pages), **beginner-complete** (a beginner can learn the basics in order), **intermediate-complete**, **expert-complete**.

| Subject | Pages | Level | Biggest gaps |
|---------|------:|-------|--------------|
| Math for ML & DL | 11 + hub | started (Part 1 linear algebra 11 of 13 topics) | LU, QR and Cholesky; tensors and einsum; then all of calculus, probability, statistics, information theory, optimization; a PCA lab |
| AI Engineering | 34 | intermediate-complete | a page per modern architecture family (MoE, state-space models), multimodal models, speech, a long-context page, a worked RL-for-LLMs lab (GRPO family math now in the RL page, 21.16 to 21.19) |
| CS Fundamentals (OS, databases, networks) | 27 | intermediate-complete | compilers and how programs run, distributed systems as its own track, security basics |
| Docker & Kubernetes | 18 | intermediate-complete | service meshes, multi-cluster, cost and FinOps |
| Graph ML | 13 | intermediate-complete | legends on old formula pages, a lab |
| Interview Guide | AI Engineer pack (overview + 14, complete) | AI Engineer pack complete | ML Engineer, Backend, MLOps and Research Engineer packs; a concurrency section on the DSA page |
| Interactive Labs | 11 | started | labs for calculus (gradient descent), probability (sampling, Bayes), SQL, Kubernetes scheduling, PCA |
| Roadmaps | hub + 1 (AI Engineer) | started | ML Engineer, MLOps, Backend and DevOps, Data Scientist and Research Engineer roadmaps; 14 AI Engineer roadmap topics point at content the site lacks (see the explore backlog) |

## Explore backlog (new subjects and formats)

Subjects: data structures and algorithms; system design (classic, not only GenAI); Python from zero; data engineering (batch, streaming, warehouses); security engineering; distributed systems; cloud fundamentals; NLP; computer vision; MLOps as its own track.

Gaps the AI Engineer roadmap points at (each roadmap topic has a `gap` field; `python3 scripts/build-roadmaps.py` prints the list): Python from zero; DSA as a full subject; Math Part 2 calculus (next in the syllabus), Parts 3 and 4 probability and statistics, Part 5 information theory, Part 6 optimization; data engineering (batch, streaming, file formats); a CNN and RNN page; a page on working with coding agents (agentic coding); NLP as its own subject; computer vision as its own subject; speech and audio pages (ASR, TTS, voice agents); a multimodal models page (vision-language models); multi-cluster, cost and FinOps. When one of these ships, replace the roadmap topic's outside links with the new page and drop its `gap`.

Formats: more roadmaps on the same format (ML Engineer, MLOps, Backend and DevOps, Data Scientist, Research Engineer); practice problem sets per subject; end-to-end projects; cheat sheets; a glossary that every page links to; short quizzes at the end of pages; progress tracking in the browser.

## Exploit backlog (deepen what exists)

- Math for ML & DL: the next pages in syllabus order: LU, QR and Cholesky (the positive definite page already shows Cholesky by hand); tensors and einsum; then calculus. The SVD page's Muon and LoRA-variant sections and the positive definite page's Shampoo section can link to an optimizer page once optimization exists. The Muon section of the projections page and the Shampoo/SOAP section of the eigen page can link to an optimizer page once calculus and optimization exist.
- Interview pack (complete): keep it fresh with new reports. The behavioral page could gain a short section per company as more 2026 culture-round reports appear. The DSA page could gain a short concurrency section (thread-safe LRU, parallel sort), which 2026 xAI reports mention. The post-training interview page could add a CISPO, SAPO and ScaleRL row to its GRPO-family table.
- Math for ML & DL: a PCA lab (or a PCA mode in the SVD lab): drag points, watch PC1 turn, see the variance curve and the reconstruction error.
- Roadmaps: add the stage-level "recommended projects" to the AI Engineer roadmap; add a print or export view of progress.
- Legend retrofit: shrink `scripts/math-legend-allowlist.txt` by a batch every day. Biggest left (formula blocks missing a legend): `graph-ml-formulas.html` (10), `graph-ml-classic-architectures.html` (5), `os-virtual-memory-paging.html` (5), then the 3-to-4-block pages (CS, Kubernetes and Graph ML).
- Labs for pages that have none (gradient descent, Bayes' rule, B+ tree, TCP window).

## Next up

1. Math for ML & DL: LU, QR and Cholesky (the last big Part 1 page before tensors and einsum), then a PCA lab or a PCA mode in the SVD lab.
2. Priority C, roadmaps: the second roadmap on the same format (ML Engineer or MLOps), and start filling the AI Engineer roadmap's gaps (calculus, the next Math part, is the first).
3. Legend retrofit: `graph-ml-formulas.html` (10 blocks), `graph-ml-classic-architectures.html` (5) and `os-virtual-memory-paging.html` (5).

## PR log

| Date | PR | Picked | Why |
|------|----|--------|-----|
| 30 Nov 2026 | #18: Math for ML & DL start, two interview pages, legend batch | Priority A start; priority B (prompting and structured outputs; LLMOps, guardrails and security); 31 legends retrofitted | Explicit priorities A and B; legends were asked for on every formula |
| 1 Dec 2026 | #21: Math for ML (span, basis and rank; linear systems; inverse and determinant; linear-systems lab), classic ML interview page, RL GRPO family and legend batch | Exploit (about 80%): 3 math pages in syllabus order, 1 interview page, 81 legends on 6 legacy pages, GRPO family (Dr. GRPO, DAPO, GSPO, CISPO, SAPO, GDPO, ScaleRL) and RLVR, R1 recipe added to RL, post-training and reasoning pages. Explore (about 20%): a new lab format (step-through solver with exact fractions) | Explicit priorities A and B and the maintainer's request for GRPO-family math and legends on the RL pages |
| 2 Dec 2026 | #22: Math for ML (orthogonality, projections and least squares; eigenvalues and eigenvectors; eigenvector explorer lab), DSA patterns interview page, legend batch | Exploit (about 70%): 2 math pages in syllabus order, the DSA interview page, 20 legends on 2 legacy pages (fine-tuning and transformers off the allowlist), stale layout fixed on 5 pages, cross-links from older pages. Explore (about 30%): a new lab format (find-the-direction explorer with live power iteration) and an interview page built around production follow-ups. Trending inside pages: Muon and Newton-Schulz, Polar Express, edge of stability, negative eigenvalues in linear RNNs, Shampoo/SOAP, AI-enabled coding rounds | Explicit priorities A and B and the legend batch named in Next up |
| 3 Dec 2026 | #23: Math for ML (symmetric and positive definite matrices; SVD and low rank; SVD and low-rank lab), behavioral and project deep dive interview pages (AI Engineer pack complete), legend batch | Exploit (about 80%): 2 math pages in syllabus order, the last 2 interview pages, 41 legends on 2 legacy pages (`ai-engineering-llms.html` and `ai-engineering-foundations.html` off the allowlist), 8 new SVG diagrams. Explore (about 20%): a lab that runs a real SVD in the browser (2x2 geometry plus image compression with upload). Trending inside pages: 3D Gaussian splatting covariances, Shampoo and Muon as spectral-norm steepest descent, Kimi K2 MuonClip, DeepSeek MLA, PiSSA, LoRA-GA, DoRA, GaLore 2, LoRA Without Regret, Anthropic's culture round, project deep dives at 15 of 34 AI companies | Explicit priorities A and B (B now complete) and the legend batch named in Next up. PCA moved to Next up; C (roadmaps) is #1 next because a half-built roadmap UI should not ship |
| 5 Dec 2026 | #24: Roadmaps section with an interactive AI Engineer roadmap, Math for ML PCA from scratch, legend batch | Explore (about 50%): priority C started, a new format with its own data format, renderer, validator and hub; the AI Engineer roadmap (70 topics, 7 specializations) with progress in the browser. Exploit (about 50%): the PCA page in syllabus order with 3 SVG diagrams, 24 legends on the 10 remaining AI Engineering legacy pages (all off the allowlist), homepage numbers fixed, topbar menu breakpoint raised so the nav no longer overflows at 900 to 1180px. Trending inside pages: context engineering, MCP, agentic coding, reasoning models, RLVR, EAGLE-3 and MTP, NVFP4 (roadmap); randomized PCA in scikit-learn and PyTorch, PCA versus difference of means for steering vectors, RepE, AxBench (PCA page) | Explicit priority C (#1 in Next up) and A, plus the legend batch. LU, QR and Cholesky and a PCA lab moved to Next up |
