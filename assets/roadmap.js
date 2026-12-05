/* Shared roadmap renderer (Engineering Knowledge Base).
 *
 * A page that shows a roadmap has
 *   <div class="rm-app" data-roadmap="ai-engineer" data-root="../"></div>
 * and loads roadmaps/data/<id>.js (written by scripts/build-roadmaps.py from the JSON)
 * before this file. The renderer draws the stages, the topic cards and the arrows,
 * opens a side panel for a topic, and saves progress in localStorage.
 * Format: docs/roadmap-format.md. No libraries.
 */
(function () {
  'use strict';
  var SVGNS = 'http://www.w3.org/2000/svg';
  var LINK_GROUPS = [
    ['kb', 'On this site'], ['lab', 'Interactive labs'], ['math', 'Math for ML pages'],
    ['interview', 'Interview Guide'], ['external', 'Outside resources']
  ];
  var LEVEL_LABEL = { core: 'Core', recommended: 'Recommended', optional: 'Optional' };
  var NARROW = 720, BRANCH_NARROW = 1100;

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }
  function storeKey(id) { return 'ekb-roadmap-progress:' + id; }
  function loadDone(id) {
    try {
      var v = JSON.parse(localStorage.getItem(storeKey(id)) || '[]');
      return Array.isArray(v) ? v : [];
    } catch (e) { return []; }
  }
  function saveDone(id, list) {
    try { localStorage.setItem(storeKey(id), JSON.stringify(list)); } catch (e) { /* private mode: progress lasts for this visit only */ }
  }

  /* Progress line on hub cards: <span data-rm-progress="ai-engineer"></span> */
  function fillHubProgress() {
    var spots = document.querySelectorAll('[data-rm-progress]');
    Array.prototype.forEach.call(spots, function (s) {
      var id = s.getAttribute('data-rm-progress');
      var rm = window.EKB_ROADMAPS && window.EKB_ROADMAPS[id];
      if (!rm) return;
      var total = Object.keys(rm.nodes).length;
      var done = loadDone(id).filter(function (n) { return rm.nodes[n]; }).length;
      s.textContent = done ? (done + ' of ' + total + ' topics done') : (total + ' topics');
    });
  }

  function Roadmap(app) {
    var self = this;
    this.app = app;
    this.id = app.getAttribute('data-roadmap');
    this.root = app.getAttribute('data-root') || '';
    this.rm = window.EKB_ROADMAPS[this.id];
    this.order = [];
    this.rm.stages.concat(this.rm.branches).forEach(function (g) { self.order = self.order.concat(g.nodes); });
    this.done = {};
    loadDone(this.id).forEach(function (n) { if (self.rm.nodes[n]) self.done[n] = true; });
    this.cards = {};
    this.wires = [];
    this.current = null;
    this.build();
  }

  Roadmap.prototype.href = function (h) {
    return /^https?:/.test(h) ? h : this.root + h;
  };

  Roadmap.prototype.build = function () {
    var self = this, rm = this.rm, app = this.app;
    app.innerHTML = '';
    app.classList.add('rm-ready');

    /* toolbar: progress, filter, reset */
    var bar = el('div', 'rm-toolbar');
    var prog = el('div', 'rm-progress');
    this.progText = el('p', 'rm-progress-text');
    this.progText.setAttribute('aria-live', 'polite');
    var track = el('div', 'rm-progress-track');
    track.setAttribute('aria-hidden', 'true');
    this.progFill = el('span', 'rm-progress-fill');
    track.appendChild(this.progFill);
    prog.appendChild(this.progText);
    prog.appendChild(track);
    bar.appendChild(prog);
    var tools = el('div', 'rm-tools');
    var filter = el('div', 'rm-filter');
    filter.setAttribute('role', 'group');
    filter.setAttribute('aria-label', 'Which topics to highlight');
    [['all', 'All topics'], ['core', 'Core only']].forEach(function (f, i) {
      var b = el('button', 'rm-filter-btn', f[1]);
      b.type = 'button';
      b.setAttribute('aria-pressed', i === 0 ? 'true' : 'false');
      b.addEventListener('click', function () {
        Array.prototype.forEach.call(filter.children, function (c) { c.setAttribute('aria-pressed', c === b ? 'true' : 'false'); });
        app.classList.toggle('rm-core-only', f[0] === 'core');
      });
      filter.appendChild(b);
    });
    tools.appendChild(filter);
    var reset = el('button', 'rm-reset', 'Reset progress');
    reset.type = 'button';
    reset.addEventListener('click', function () {
      if (!Object.keys(self.done).length) return;
      if (!window.confirm('Clear every tick on this roadmap? This cannot be undone.')) return;
      self.done = {};
      self.persist();
      self.refreshAll();
    });
    tools.appendChild(reset);
    bar.appendChild(tools);
    app.appendChild(bar);

    /* graph */
    var graph = el('div', 'rm-graph');
    this.graph = graph;
    this.svg = document.createElementNS(SVGNS, 'svg');
    this.svg.setAttribute('class', 'rm-wires');
    this.svg.setAttribute('aria-hidden', 'true');
    this.svg.setAttribute('focusable', 'false');
    var defs = document.createElementNS(SVGNS, 'defs');
    defs.innerHTML = '<marker id="rm-head-' + this.id + '" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" class="rm-head"/></marker>';
    this.svg.appendChild(defs);
    graph.appendChild(this.svg);

    var start = el('div', 'rm-start');
    start.innerHTML = '<span class="rm-start-dot" aria-hidden="true"></span><span>Start here: no experience needed</span>';
    graph.appendChild(start);

    var list = el('ol', 'rm-stages');
    list.setAttribute('aria-label', 'Stages of the main path');
    this.stageBoxes = [];
    rm.stages.forEach(function (st, i) {
      var li = el('li', 'rm-stage');
      li.id = 'stage-' + st.id;
      var half = Math.ceil(st.nodes.length / 2);
      li.style.setProperty('--rows', Math.max(half, 1));
      var box = el('div', 'rm-stage-box');
      box.setAttribute('data-box', 'stage-' + st.id);
      box.appendChild(el('span', 'rm-stage-num', 'Stage ' + (i + 1)));
      box.appendChild(el('h3', 'rm-stage-title', st.title));
      box.appendChild(el('p', 'rm-stage-sum', st.summary));
      var sp = el('p', 'rm-stage-prog');
      box.appendChild(sp);
      box._prog = sp;
      box._nodes = st.nodes;
      li.appendChild(box);
      self.stageBoxes.push(box);
      var ul = el('ul', 'rm-topics');
      ul.setAttribute('aria-label', 'Stage ' + (i + 1) + ' topics');
      st.nodes.forEach(function (nid, k) {
        var side = k < half ? 'left' : 'right';
        var row = k < half ? k + 1 : k - half + 1;
        var card = self.card(nid);
        var item = el('li', 'rm-topic rm-side-' + side);
        item.style.setProperty('--row', row);
        item.appendChild(card);
        ul.appendChild(item);
        self.wires.push({ from: box, to: card, kind: 'topic', side: side, a: 'stage-' + st.id, b: nid });
      });
      li.appendChild(ul);
      list.appendChild(li);
    });
    graph.appendChild(list);

    /* specializations */
    var fork = el('div', 'rm-fork');
    fork.setAttribute('data-box', 'fork');
    fork.appendChild(el('span', 'rm-stage-num', 'Then'));
    fork.appendChild(el('h3', 'rm-stage-title', 'Choose a specialization'));
    fork.appendChild(el('p', 'rm-stage-sum', rm.branchesIntro));
    graph.appendChild(fork);
    var bl = el('ul', 'rm-branches');
    bl.setAttribute('aria-label', 'Specializations');
    this.branchHeads = [];
    rm.branches.forEach(function (br) {
      var li = el('li', 'rm-branch');
      li.id = 'branch-' + br.id;
      var head = el('div', 'rm-branch-head');
      head.setAttribute('data-box', 'branch-' + br.id);
      head.appendChild(el('h3', 'rm-branch-title', br.title));
      head.appendChild(el('p', 'rm-stage-sum', br.summary));
      var sp = el('p', 'rm-stage-prog');
      head.appendChild(sp);
      head._prog = sp;
      head._nodes = br.nodes;
      li.appendChild(head);
      self.branchHeads.push(head);
      self.wires.push({ from: fork, to: head, kind: 'bus', a: 'fork', b: 'branch-' + br.id });
      var chain = el('ol', 'rm-chain');
      chain.setAttribute('aria-label', br.title + ' topics, from beginner to advanced');
      var prev = head, prevId = 'branch-' + br.id;
      br.nodes.forEach(function (nid) {
        var item = el('li', 'rm-chain-item');
        var card = self.card(nid);
        item.appendChild(card);
        chain.appendChild(item);
        self.wires.push({ from: prev, to: card, kind: 'chain', a: prevId, b: nid });
        prev = card;
        prevId = nid;
      });
      li.appendChild(chain);
      bl.appendChild(li);
    });
    graph.appendChild(bl);
    app.appendChild(graph);

    /* the spine: start, stage 1, ..., last stage, fork */
    start.setAttribute('data-box', 'start');
    var boxes = [start].concat(this.stageBoxes).concat([fork]);
    for (var i = 0; i + 1 < boxes.length; i++) {
      this.wires.push({ from: boxes[i], to: boxes[i + 1], kind: 'spine',
        a: boxes[i].getAttribute('data-box'), b: boxes[i + 1].getAttribute('data-box') });
    }

    this.panel = this.buildPanel();
    document.body.appendChild(this.panel);

    this.refreshAll();
    this.layout();
    if (window.ResizeObserver) new ResizeObserver(function () { self.layout(); }).observe(graph);
    else window.addEventListener('resize', function () { self.layout(); });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { self.layout(); });

    graph.addEventListener('keydown', function (e) { self.onKey(e); });
    var m = /^#topic-([a-z0-9-]+)$/.exec(location.hash);
    if (m && rm.nodes[m[1]]) {
      setTimeout(function () {
        var c = self.cards[m[1]];
        c.scrollIntoView({ block: 'center' });
        self.open(m[1]);
      }, 60);
    }
  };

  Roadmap.prototype.card = function (nid) {
    var self = this, n = this.rm.nodes[nid];
    var card = el('div', 'rm-node rm-' + n.level + (n.trending ? ' rm-is-trend' : ''));
    card.setAttribute('data-node', nid);
    var btn = el('button', 'rm-node-btn');
    btn.type = 'button';
    btn.setAttribute('aria-haspopup', 'dialog');
    btn.setAttribute('aria-controls', 'rm-panel-' + this.id);
    btn.appendChild(el('span', 'rm-node-title', n.title));
    var meta = el('span', 'rm-node-meta');
    meta.appendChild(el('span', 'rm-badge rm-badge-' + n.level, LEVEL_LABEL[n.level]));
    if (n.trending) meta.appendChild(el('span', 'rm-badge rm-badge-trend', 'Trending'));
    meta.appendChild(el('span', 'rm-time', n.time));
    btn.appendChild(meta);
    var sr = el('span', 'rm-sr', '');
    btn.appendChild(sr);
    card._sr = sr;
    btn.addEventListener('click', function () { self.open(nid); });
    card.appendChild(btn);
    var lab = el('label', 'rm-check');
    var cb = document.createElement('input');
    cb.type = 'checkbox';
    cb.setAttribute('aria-label', 'Mark ' + n.title + ' as done');
    cb.addEventListener('change', function () { self.setDone(nid, cb.checked); });
    lab.appendChild(cb);
    lab.appendChild(el('span', 'rm-check-box'));
    card.appendChild(lab);
    card._cb = cb;
    this.cards[nid] = card;
    return card;
  };

  Roadmap.prototype.setDone = function (nid, on) {
    if (on) this.done[nid] = true; else delete this.done[nid];
    this.persist();
    this.refreshAll();
  };
  Roadmap.prototype.persist = function () {
    var self = this;
    saveDone(this.id, this.order.filter(function (n) { return self.done[n]; }));
  };

  Roadmap.prototype.refreshAll = function () {
    var self = this, rm = this.rm;
    var total = this.order.length, done = 0, coreT = 0, coreD = 0;
    this.order.forEach(function (nid) {
      var d = !!self.done[nid], card = self.cards[nid];
      card.classList.toggle('is-done', d);
      card._cb.checked = d;
      card._sr.textContent = d ? ' (done)' : '';
      if (d) done++;
      if (rm.nodes[nid].level === 'core') { coreT++; if (d) coreD++; }
    });
    this.progText.textContent = done + ' of ' + total + ' topics done (core: ' + coreD + ' of ' + coreT + ')';
    this.progFill.style.width = (total ? (100 * done / total) : 0) + '%';
    this.stageBoxes.concat(this.branchHeads).forEach(function (b) {
      var d = b._nodes.filter(function (n) { return self.done[n]; }).length;
      b._prog.textContent = d + ' of ' + b._nodes.length + ' done';
      b.classList.toggle('is-done', d === b._nodes.length);
    });
    if (this.current) this.fillPanel(this.current);
    fillHubProgress();
  };

  /* ---------- arrows ---------- */
  Roadmap.prototype.layout = function () {
    var g = this.graph, w = g.clientWidth;
    if (!w) return;
    var narrow = w < NARROW, bnarrow = w < BRANCH_NARROW;
    this.app.classList.toggle('rm-narrow', narrow);
    this.app.classList.toggle('rm-branches-narrow', bnarrow);
    var base = g.getBoundingClientRect();
    var svg = this.svg, W = g.scrollWidth, H = g.scrollHeight;
    svg.setAttribute('width', W);
    svg.setAttribute('height', H);
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    Array.prototype.slice.call(svg.querySelectorAll('path.rm-wire')).forEach(function (p) { p.parentNode.removeChild(p); });
    function R(e) {
      var r = e.getBoundingClientRect();
      var o = { l: r.left - base.left, t: r.top - base.top, r: r.right - base.left, b: r.bottom - base.top };
      o.cx = (o.l + o.r) / 2; o.cy = (o.t + o.b) / 2;
      return o;
    }
    function f(v) { return Math.round(v * 10) / 10; }
    function rail(x, a, bx, by) {
      /* down a rail at x from y = a, then a rounded turn right to (bx, by) */
      return 'M' + f(x) + ' ' + f(a) + ' L' + f(x) + ' ' + f(by - 8) + ' Q' + f(x) + ' ' + f(by) + ' ' + f(x + 8) + ' ' + f(by) + ' L' + f(bx) + ' ' + f(by);
    }
    var head = 'url(#rm-head-' + this.id + ')';
    var busY = null;
    this.wires.forEach(function (wi) {
      var a = R(wi.from), b = R(wi.to), d, p0, p1;
      if (wi.kind === 'spine') {
        var x0 = narrow ? a.l + 18 : a.cx, x1 = narrow ? b.l + 18 : b.cx;
        if (wi.b === 'fork' && narrow !== bnarrow) x1 = bnarrow ? b.l + 18 : b.cx;
        p0 = [x0, a.b]; p1 = [x1, b.t];
        d = Math.abs(x0 - x1) < 1 ? 'M' + f(x0) + ' ' + f(a.b) + ' L' + f(x1) + ' ' + f(b.t)
          : 'M' + f(x0) + ' ' + f(a.b) + ' C' + f(x0) + ' ' + f((a.b + b.t) / 2) + ' ' + f(x1) + ' ' + f((a.b + b.t) / 2) + ' ' + f(x1) + ' ' + f(b.t);
      } else if (wi.kind === 'topic') {
        if (narrow) {
          p0 = [a.l + 18, a.b]; p1 = [b.l, b.cy];
          d = rail(a.l + 18, a.b, b.l, b.cy);
        } else if (wi.side === 'left') {
          var mx = (a.l + b.r) / 2;
          p0 = [a.l, a.cy]; p1 = [b.r, b.cy];
          d = 'M' + f(a.l) + ' ' + f(a.cy) + ' C' + f(mx) + ' ' + f(a.cy) + ' ' + f(mx) + ' ' + f(b.cy) + ' ' + f(b.r) + ' ' + f(b.cy);
        } else {
          var mx2 = (a.r + b.l) / 2;
          p0 = [a.r, a.cy]; p1 = [b.l, b.cy];
          d = 'M' + f(a.r) + ' ' + f(a.cy) + ' C' + f(mx2) + ' ' + f(a.cy) + ' ' + f(mx2) + ' ' + f(b.cy) + ' ' + f(b.l) + ' ' + f(b.cy);
        }
      } else if (wi.kind === 'bus') {
        if (bnarrow) {
          var y = Math.min(b.t + 24, b.cy);
          p0 = [a.l + 18, a.b]; p1 = [b.l, y];
          d = rail(a.l + 18, a.b, b.l, y);
        } else {
          if (busY === null) busY = (a.b + b.t) / 2;
          var r = 10, dir = b.cx < a.cx ? -1 : 1;
          p0 = [a.cx, a.b]; p1 = [b.cx, b.t];
          if (Math.abs(b.cx - a.cx) < 2 * r) {
            d = 'M' + f(a.cx) + ' ' + f(a.b) + ' L' + f(b.cx) + ' ' + f(b.t);
          } else {
            d = 'M' + f(a.cx) + ' ' + f(a.b) + ' L' + f(a.cx) + ' ' + f(busY - r) + ' Q' + f(a.cx) + ' ' + f(busY) + ' ' + f(a.cx + dir * r) + ' ' + f(busY) +
                ' L' + f(b.cx - dir * r) + ' ' + f(busY) + ' Q' + f(b.cx) + ' ' + f(busY) + ' ' + f(b.cx) + ' ' + f(busY + r) + ' L' + f(b.cx) + ' ' + f(b.t);
          }
        }
      } else { /* chain inside a specialization */
        if (bnarrow) {
          p0 = [a.l + 18, a.b]; p1 = [b.l, b.cy];
          d = rail(a.l + 18, a.b, b.l, b.cy);
        } else {
          p0 = [b.cx, a.b]; p1 = [b.cx, b.t];
          d = 'M' + f(b.cx) + ' ' + f(a.b) + ' L' + f(b.cx) + ' ' + f(b.t);
        }
      }
      var path = document.createElementNS(SVGNS, 'path');
      path.setAttribute('d', d);
      path.setAttribute('class', 'rm-wire rm-wire-' + wi.kind + (wi.to.classList.contains('rm-optional') ? ' rm-wire-optional' : ''));
      path.setAttribute('marker-end', head);
      path.setAttribute('data-from', wi.a);
      path.setAttribute('data-to', wi.b);
      path.setAttribute('data-p0', f(p0[0]) + ',' + f(p0[1]));
      path.setAttribute('data-p1', f(p1[0]) + ',' + f(p1[1]));
      svg.appendChild(path);
    });
  };

  /* ---------- keyboard: arrow keys move between topics in reading order ---------- */
  Roadmap.prototype.onKey = function (e) {
    var t = e.target;
    if (!t.classList || !t.classList.contains('rm-node-btn')) return;
    var nid = t.parentNode.getAttribute('data-node');
    var i = this.order.indexOf(nid), j = null;
    if (e.key === 'ArrowDown' || e.key === 'ArrowRight') j = Math.min(this.order.length - 1, i + 1);
    else if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') j = Math.max(0, i - 1);
    else if (e.key === 'Home') j = 0;
    else if (e.key === 'End') j = this.order.length - 1;
    if (j === null) return;
    e.preventDefault();
    this.cards[this.order[j]].querySelector('.rm-node-btn').focus();
  };

  /* ---------- side panel ---------- */
  Roadmap.prototype.buildPanel = function () {
    var self = this;
    var p = el('aside', 'rm-panel');
    p.id = 'rm-panel-' + this.id;
    p.setAttribute('role', 'dialog');
    p.setAttribute('aria-modal', 'false');
    p.setAttribute('aria-labelledby', 'rm-panel-title-' + this.id);
    p.hidden = true;
    p.innerHTML = '<div class="rm-panel-top"><span class="rm-panel-kicker"></span>' +
      '<button type="button" class="icon-btn rm-panel-close" aria-label="Close topic"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button></div>' +
      '<div class="rm-panel-body"></div>' +
      '<div class="rm-panel-nav"><button type="button" class="btn rm-panel-prev">&larr; Previous</button><button type="button" class="btn rm-panel-next">Next &rarr;</button></div>';
    p.querySelector('.rm-panel-close').addEventListener('click', function () { self.close(); });
    p.querySelector('.rm-panel-prev').addEventListener('click', function () { self.step(-1); });
    p.querySelector('.rm-panel-next').addEventListener('click', function () { self.step(1); });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !p.hidden) { e.preventDefault(); self.close(); }
    });
    return p;
  };

  Roadmap.prototype.groupOf = function (nid) {
    var rm = this.rm, i;
    for (i = 0; i < rm.stages.length; i++) if (rm.stages[i].nodes.indexOf(nid) >= 0) return 'Stage ' + (i + 1) + ': ' + rm.stages[i].title;
    for (i = 0; i < rm.branches.length; i++) if (rm.branches[i].nodes.indexOf(nid) >= 0) return 'Specialization: ' + rm.branches[i].title;
    return '';
  };

  Roadmap.prototype.fillPanel = function (nid) {
    var self = this, n = this.rm.nodes[nid], p = this.panel, body = p.querySelector('.rm-panel-body');
    var keepScroll = body.scrollTop, same = body.getAttribute('data-node') === nid;
    p.querySelector('.rm-panel-kicker').textContent = this.groupOf(nid);
    body.innerHTML = '';
    body.setAttribute('data-node', nid);
    var h = el('h2', 'rm-panel-title', n.title);
    h.id = 'rm-panel-title-' + this.id;
    h.tabIndex = -1;
    body.appendChild(h);
    var meta = el('p', 'rm-panel-meta');
    meta.appendChild(el('span', 'rm-badge rm-badge-' + n.level, LEVEL_LABEL[n.level]));
    if (n.trending) meta.appendChild(el('span', 'rm-badge rm-badge-trend', 'Trending'));
    meta.appendChild(el('span', 'rm-time', 'About ' + n.time));
    body.appendChild(meta);
    var lab = el('label', 'rm-panel-done');
    var cb = document.createElement('input');
    cb.type = 'checkbox';
    cb.checked = !!this.done[nid];
    cb.addEventListener('change', function () { self.setDone(nid, cb.checked); var c = self.panel.querySelector('.rm-panel-done input'); if (c) c.focus(); });
    lab.appendChild(cb);
    lab.appendChild(document.createTextNode(' I have learned this'));
    body.appendChild(lab);
    function sec(title, text) {
      body.appendChild(el('h3', null, title));
      if (text != null) body.appendChild(el('p', null, text));
    }
    sec('What it is', n.what);
    sec('Why it matters', n.why);
    if (n.trending) sec('What is new', n.trending);
    sec('What to learn');
    var ul = el('ul', 'rm-learn');
    n.learn.forEach(function (x) { ul.appendChild(el('li', null, x)); });
    body.appendChild(ul);
    function jumps(title, ids) {
      if (!ids.length) return;
      sec(title);
      var list = el('ul', 'rm-prereqs');
      ids.forEach(function (pid) {
        var li = el('li');
        var b = el('button', 'rm-jump' + (self.done[pid] ? ' is-done' : ''), self.rm.nodes[pid].title + (self.done[pid] ? ' (done)' : ''));
        b.type = 'button';
        b.addEventListener('click', function () { self.jump(pid); });
        li.appendChild(b);
        list.appendChild(li);
      });
      body.appendChild(list);
    }
    jumps('Learn first', n.prereqs);
    jumps('Leads to', this.order.filter(function (o) { return self.rm.nodes[o].prereqs.indexOf(nid) >= 0; }));
    LINK_GROUPS.forEach(function (gr) {
      var links = n.links.filter(function (l) { return l.type === gr[0]; });
      if (!links.length) return;
      sec(gr[1]);
      var lu = el('ul', 'rm-links rm-links-' + gr[0]);
      links.forEach(function (l) {
        var li = el('li');
        var a = el('a', null, l.title);
        a.href = self.href(l.href);
        if (l.type === 'external') a.rel = 'noopener noreferrer';
        li.appendChild(a);
        if (l.note) li.appendChild(el('span', 'rm-link-note', ': ' + l.note));
        lu.appendChild(li);
      });
      body.appendChild(lu);
    });
    if (n.gap) {
      body.appendChild(el('p', 'rm-gap', 'This site does not have its own page on this yet (' + n.gap + '). It is on the plan; until then, start with the links above.'));
    }
    var i = this.order.indexOf(nid);
    p.querySelector('.rm-panel-prev').disabled = i === 0;
    p.querySelector('.rm-panel-next').disabled = i === this.order.length - 1;
    if (same) body.scrollTop = keepScroll;
  };

  Roadmap.prototype.open = function (nid) {
    if (this.current) this.cards[this.current].classList.remove('is-open');
    this.current = nid;
    this.fillPanel(nid);
    this.cards[nid].classList.add('is-open');
    var p = this.panel;
    p.hidden = false;
    p.querySelector('.rm-panel-body').scrollTop = 0;
    p.querySelector('.rm-panel-title').focus({ preventScroll: true });
    try { history.replaceState(null, '', '#topic-' + nid); } catch (e) { /* some browsers block this on file:// */ }
  };

  Roadmap.prototype.jump = function (nid) {
    var c = this.cards[nid];
    c.scrollIntoView({ block: 'center', behavior: 'smooth' });
    this.open(nid);
  };

  Roadmap.prototype.step = function (d) {
    var i = this.order.indexOf(this.current) + d;
    if (i < 0 || i >= this.order.length) return;
    this.jump(this.order[i]);
  };

  Roadmap.prototype.close = function () {
    if (this.panel.hidden) return;
    this.panel.hidden = true;
    var back = this.current ? this.cards[this.current].querySelector('.rm-node-btn') : null;
    if (this.current) this.cards[this.current].classList.remove('is-open');
    this.current = null;
    try { history.replaceState(null, '', location.pathname + location.search); } catch (e) { /* ignore */ }
    if (back) back.focus({ preventScroll: true });
  };

  function init() {
    fillHubProgress();
    var apps = document.querySelectorAll('.rm-app[data-roadmap]'), drawn = 0;
    Array.prototype.forEach.call(apps, function (app) {
      var id = app.getAttribute('data-roadmap');
      if (!window.EKB_ROADMAPS || !window.EKB_ROADMAPS[id]) return;
      app._roadmap = new Roadmap(app);
      drawn++;
    });
    var list = document.querySelector('details.rm-list');
    if (list && drawn && !/^#topic-/.test(location.hash)) list.open = false;
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
