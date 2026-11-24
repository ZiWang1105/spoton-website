// SpotOn project page: the shot gallery and its three-view viewer, the method walkthrough, synchronized clip trios,
// the stroke-correction figure, small helpers.
(() => {
  'use strict';
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const hasIO = 'IntersectionObserver' in window;
  const play = (v) => { const p = v.play(); if (p) p.catch(() => {}); };

  // ------------------------------------------------------------------ shot gallery
  // A shelf of clips of equal height: the ones on screen play; the arrows page through it; a click opens the viewer.
  function gallery(root) {
    const track = $('.shelf-track', root), all = $$('.shot', track);
    const prevs = $$('.shelf-prev', root), nexts = $$('.shelf-next', root), bar = $('.shelf-bar i', root), count = $('.shelf-count', root);
    const lb = $('.lightbox'), lfig = $('.lb-fig', lb);
    const lv = $('.lb-main video', lb), cams = $$('.lb-side video', lb), views = [lv].concat(cams);
    const onScreen = new Set();
    let visible = all.slice(), li = -1, opener = null;
    const vid = (s) => $('video', s);
    const arm = (s) => { const v = vid(s); if (v.dataset.poster) { v.poster = v.dataset.poster; delete v.dataset.poster; } return v; };
    const edge = () => parseFloat(getComputedStyle(track).paddingLeft) || 0;

    const update = () => {
      const max = track.scrollWidth - track.clientWidth, x = track.scrollLeft, w = track.clientWidth;
      prevs.forEach((b) => { b.disabled = x < 4; }); nexts.forEach((b) => { b.disabled = x > max - 4; });
      bar.style.width = (100 * Math.min(1, w / track.scrollWidth)).toFixed(2) + '%';
      bar.style.left = (100 * x / track.scrollWidth).toFixed(2) + '%';
      bar.parentNode.style.visibility = max > 4 ? 'visible' : 'hidden';
      // the clips whose middle is on screen, as "3–7 of 28"
      const seen = visible.map((s, i) => [s.offsetLeft + s.offsetWidth / 2 - x, i]).filter(([m]) => m > 0 && m < w).map(([, i]) => i + 1);
      const n = visible.length;
      count.textContent = !seen.length || seen.length >= n ? n + (n === 1 ? ' shot' : ' shots')
        : (seen[0] === seen[seen.length - 1] ? seen[0] : seen[0] + '\u2013' + seen[seen.length - 1]) + ' of ' + n;
    };
    const page = (dir) => {
      const x = track.scrollLeft, w = track.clientWidth, e = edge();
      let target;
      if (dir > 0) {                      // bring the first clip cut by the right edge to the left edge
        const i = visible.findIndex((s) => s.offsetLeft + s.offsetWidth > x + w - e + 1);
        target = i < 0 ? track.scrollWidth : visible[i].offsetLeft - e;
        if (i >= 0 && target <= x + 1) target = visible[i + 1] ? visible[i + 1].offsetLeft - e : track.scrollWidth;
      } else {                            // one view back, aligned on a clip
        const i = visible.findIndex((s) => s.offsetLeft - e >= x - (w - 2 * e) - 1);
        target = i < 0 ? 0 : visible[i].offsetLeft - e;
        if (target >= x - 1) { const j = visible.findIndex((s) => s.offsetLeft - e >= x - 1); target = j > 0 ? visible[j - 1].offsetLeft - e : 0; }
      }
      track.scrollTo({ left: Math.max(0, target), behavior: reduceMotion ? 'auto' : 'smooth' });
    };
    let raf = 0;
    track.addEventListener('scroll', () => { cancelAnimationFrame(raf); raf = requestAnimationFrame(update); }, { passive: true });
    prevs.forEach((b) => b.addEventListener('click', () => page(-1)));
    nexts.forEach((b) => b.addEventListener('click', () => page(1)));
    track.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowLeft') { e.preventDefault(); page(-1); }
      if (e.key === 'ArrowRight') { e.preventDefault(); page(1); }
    });
    if ('ResizeObserver' in window) new ResizeObserver(update).observe(track);

    // playback: only the clips that are on screen, and none while the viewer is open
    const run = (s) => { const v = arm(s); if (!v.src) v.src = v.dataset.src; play(v); };
    if (hasIO) {
      const near = new IntersectionObserver((es, o) => es.forEach((e) => { if (e.isIntersecting) { arm(e.target); o.unobserve(e.target); } }), { rootMargin: '500px 900px' });
      all.forEach((s) => near.observe(s));
      if (!reduceMotion) {
        const io = new IntersectionObserver((es) => es.forEach((e) => {
          if (e.isIntersecting) { onScreen.add(e.target); if (lb.hidden) run(e.target); } else { onScreen.delete(e.target); vid(e.target).pause(); }
        }), { threshold: 0.55 });
        all.forEach((s) => io.observe(s));
      }
    } else all.forEach(arm);

    // category filter
    const filter = (name) => {
      $$('.chip').forEach((c) => { const on = c.dataset.filter === name; c.classList.toggle('is-on', on); c.setAttribute('aria-pressed', on); });
      all.forEach((s) => { s.hidden = !(name === 'all' || s.dataset.group === name); });
      visible = all.filter((s) => !s.hidden);
      track.scrollTo({ left: 0, behavior: 'auto' });
      update();
    };
    $$('.chip').forEach((c) => c.addEventListener('click', () => filter(c.dataset.filter)));

    // viewer: the phone clip with the robot's head and wrist cameras, started together and restarted together
    let token = 0;
    const together = () => {
      const mine = ++token;
      const ready = (v) => v.readyState >= 3 ? Promise.resolve() : new Promise((r) => {
        v.addEventListener('canplay', r, { once: true }); v.addEventListener('error', r, { once: true }); setTimeout(r, 4000);
      });
      Promise.all(views.map(ready)).then(() => {
        if (mine !== token || lb.hidden) return;
        views.forEach((v) => { try { v.currentTime = 0; } catch (e) { /* not seekable yet */ } });
        views.forEach(play);
      });
    };
    const show = (i) => {
      li = (i + visible.length) % visible.length;
      const s = visible[li], v = arm(s);
      lfig.style.setProperty('--ar', s.style.getPropertyValue('--ar'));
      views.forEach((x) => x.pause());
      views.forEach((x) => { x.preload = 'auto'; });
      lv.poster = v.poster || ''; lv.src = v.dataset.src;
      cams[0].src = s.dataset.head; cams[1].src = s.dataset.wrist;
      $('.lb-tag', lb).textContent = s.dataset.tag;
      $('.lb-title', lb).textContent = s.dataset.title;
      $('.lb-detail', lb).textContent = s.dataset.detail;
      $('.lb-count', lb).textContent = (li + 1) + ' / ' + visible.length;
      if (reduceMotion) views.forEach((x) => { x.controls = true; }); else together();
    };
    const open = (s) => {
      opener = document.activeElement;
      onScreen.forEach((c) => vid(c).pause());
      lb.hidden = false; document.documentElement.style.overflow = 'hidden';
      show(visible.indexOf(s));
      $('.lb-close', lb).focus();
    };
    const close = () => {
      token++; lb.hidden = true;
      views.forEach((x) => { x.pause(); x.removeAttribute('src'); x.load(); });
      document.documentElement.style.overflow = '';
      if (!reduceMotion) onScreen.forEach(run);
      if (opener && opener.focus) opener.focus();
    };
    all.forEach((s) => $('.shot-media', s).addEventListener('click', (e) => { e.preventDefault(); open(s); }));
    $('.lb-close', lb).addEventListener('click', close);
    $('.lb-prev', lb).addEventListener('click', () => show(li - 1));
    $('.lb-next', lb).addEventListener('click', () => show(li + 1));
    lv.addEventListener('ended', () => { if (!lb.hidden) together(); });
    $('.lb-main', lb).addEventListener('click', () => { if (lv.paused) views.forEach(play); else views.forEach((x) => x.pause()); });
    lb.addEventListener('click', (e) => { if (e.target === lb) close(); });
    document.addEventListener('keydown', (e) => {
      if (lb.hidden) return;
      if (e.key === 'Escape') close();
      if (e.key === 'ArrowLeft') show(li - 1);
      if (e.key === 'ArrowRight') show(li + 1);
    });
    update();

    // open one shot from elsewhere on the page (the benchmark grid)
    window.spotonShow = (id) => {
      if (!visible.some((s) => s.dataset.id === id)) filter('all');
      const s = visible.find((c) => c.dataset.id === id);
      if (s) open(s);
    };
  }
  const gal = $('[data-gallery]');
  if (gal) gallery(gal);
  $$('[data-goto]').forEach((b) => b.addEventListener('click', () => window.spotonShow && window.spotonShow(b.dataset.goto)));

  // ------------------------------------------------------- one shot through the five skills
  // Tabs over five panels. The clips of the open step play together and repeat; the steps advance by themselves until
  // the reader picks one. Nothing runs while the block is off screen.
  function walk(root) {
    const tabs = $$('.walk-tab', root), panels = $$('.walk-panel', root);
    const count = $('.walk-count', root), auto = $('.walk-auto', root);
    let cur = 0, timer = 0, autoOn = !reduceMotion, seen = false, token = 0;
    if (!reduceMotion) root.setAttribute('data-live', '');
    const clips = (p) => $$('video', p);
    const rules = (p) => $$('.walk-rules li', p);
    const begin = (p) => {
      const mine = ++token, vs = clips(p);
      rules(p).forEach((li) => li.classList.remove('is-in'));
      if (!vs.length) return;
      vs.forEach((v) => { if (!v.getAttribute('src')) { v.preload = 'auto'; v.src = v.dataset.src; v.load(); } });
      const ready = (v) => v.readyState >= 3 ? Promise.resolve() : new Promise((r) => {
        v.addEventListener('canplay', r, { once: true }); v.addEventListener('error', r, { once: true }); setTimeout(r, 4000);
      });
      Promise.all(vs.map(ready)).then(() => {
        if (mine !== token) return;
        vs.forEach((v) => { try { v.currentTime = 0; } catch (e) { /* not seekable yet */ } });
        vs.forEach(play);
      });
    };
    const halt = (p) => { token++; clips(p).forEach((v) => v.pause()); };
    const schedule = () => {
      clearTimeout(timer);
      tabs.forEach((t) => t.classList.remove('is-timed'));
      if (!autoOn || !seen) return;
      const t = tabs[cur], dur = parseFloat(panels[cur].dataset.dur) || 8;
      t.style.setProperty('--dur', dur + 's');
      void t.offsetWidth;                         // restart the fill of the tab's line
      t.classList.add('is-timed');
      timer = setTimeout(() => select(cur + 1, false), dur * 1000);
    };
    const setAuto = (on) => {
      autoOn = on && !reduceMotion;
      auto.setAttribute('aria-pressed', autoOn);
      auto.setAttribute('aria-label', autoOn ? 'Pause the automatic walkthrough' : 'Play the five steps one after another');
      $('span', auto).textContent = autoOn ? 'Playing all five' : 'Play all five';
      schedule();
    };
    const select = (i, byReader) => {
      i = (i + panels.length) % panels.length;
      halt(panels[cur]);
      cur = i;
      tabs.forEach((t, k) => { const on = k === i; t.classList.toggle('is-on', on); t.setAttribute('aria-selected', on); t.tabIndex = on ? 0 : -1; });
      panels.forEach((p, k) => { p.hidden = k !== i; p.classList.toggle('is-on', k === i); });
      count.textContent = (i + 1) + ' / ' + panels.length;
      if (byReader) setAuto(false);
      if (seen && !reduceMotion) begin(panels[i]);
      if (!byReader) schedule();
    };
    panels.forEach((p) => {
      const vs = clips(p);
      if (reduceMotion) { vs.forEach((v) => { v.controls = true; v.src = v.dataset.src; v.preload = 'metadata'; }); return; }
      // the longest clip of a step restarts all of them
      vs.forEach((v) => v.addEventListener('ended', () => { if (p === panels[cur] && vs.every((x) => x.ended || x.paused)) begin(p); }));
      const lead = vs[0], list = rules(p);
      if (lead && list.length) lead.addEventListener('timeupdate', () => list.forEach((li) => li.classList.toggle('is-in', lead.currentTime >= parseFloat(li.dataset.at))));
    });
    tabs.forEach((t, k) => {
      t.addEventListener('click', () => select(k, true));
      t.addEventListener('keydown', (e) => {
        const to = { ArrowRight: cur + 1, ArrowLeft: cur - 1, Home: 0, End: panels.length - 1 }[e.key];
        if (to === undefined) return;
        e.preventDefault(); select(to, true); tabs[cur].focus();
      });
    });
    $('.walk-prev', root).addEventListener('click', () => select(cur - 1, true));
    $('.walk-next', root).addEventListener('click', () => select(cur + 1, true));
    auto.addEventListener('click', () => setAuto(!autoOn));
    setAuto(autoOn);
    if (hasIO) {
      new IntersectionObserver(([e]) => {
        seen = e.isIntersecting;
        if (seen) { if (!reduceMotion) begin(panels[cur]); schedule(); } else { halt(panels[cur]); clearTimeout(timer); tabs.forEach((t) => t.classList.remove('is-timed')); }
      }, { threshold: 0.25 }).observe(root);
    } else { seen = true; begin(panels[cur]); schedule(); }
  }
  const wk = $('[data-walk]');
  if (wk) walk(wk);

  // -------------------------------------------- clips that play only while on screen
  const loops = $$('video[data-loop]');
  if (reduceMotion) loops.forEach((v) => { v.controls = true; });
  else if (hasIO) {
    const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) play(e.target); else e.target.pause(); }), { threshold: 0.35 });
    loops.forEach((v) => io.observe(v));
  } else loops.forEach(play);

  // ------------------------- trios: three clips aligned at the strike, restarted together
  $$('[data-sync]').forEach((group) => {
    const vids = $$('video', group);
    if (reduceMotion) { vids.forEach((v) => { v.controls = true; }); return; }
    let on = false;
    const ready = (v) => v.readyState >= 3 ? Promise.resolve() : new Promise((r) => v.addEventListener('canplay', r, { once: true }));
    const restart = () => { if (!on) return; vids.forEach((v) => { v.currentTime = 0; }); vids.forEach(play); };
    vids[0].addEventListener('ended', restart);
    const enter = () => { on = true; vids.forEach((v) => { v.preload = 'auto'; if (v.readyState === 0) v.load(); }); Promise.all(vids.map(ready)).then(restart); };
    const leave = () => { on = false; vids.forEach((v) => v.pause()); };
    if (hasIO) new IntersectionObserver(([e]) => (e.isIntersecting ? enter() : leave()), { threshold: 0.3 }).observe(group);
    else enter();
  });

  // ------------------------------------------------- stroke correction, drawn from the twin rollouts
  function strokeDemo(root, D) {
    const svg = $('svg', root), NS = 'http://www.w3.org/2000/svg';
    const el = (tag, attrs, parent) => {
      const e = document.createElementNS(NS, tag);
      for (const k in attrs) e.setAttribute(k, attrs[k]);
      (parent || svg).appendChild(e);
      return e;
    };
    // px per metre; view box 1000 x 560: two rows, each with room above the planned line for its title and the cue
    const S = 8300, A0 = -0.106, UP = 126, RH = 262, YC = [130, 418], W = 1000, H = 560;
    const X = (a) => (a - A0) * S, R = D.R * S;
    const VX = root.clientWidth < 760 ? 400 : 0;          // beside the text and on narrow screens: only the last 7 cm before the ball
    svg.setAttribute('viewBox', `${VX} 0 ${W - VX} ${H}`);
    const SLOW = 20, HOLD = 3600;
    // the paper's palette: the accent for the corrected stroke, its rose for the error; text in the accent's dark shade
    const COL = { ref: '#4C5563', cor: '#43AAA9' }, TXT = { ref: '#4C5563', cor: '#1F7776' }, ERR = '#DA6B7B';
    const NAME = { ref: 'Without correction', cor: 'With the learned correction' };
    const BG = '#EEF6F6';          // the pale table tint of the paper's figures
    const defs = el('defs', {});
    const wood = el('linearGradient', { id: 'sd-wood', x1: 0, y1: 0, x2: 0, y2: 1 }, defs);
    [['0', '#E2C8A0'], ['.45', '#F3E4C9'], ['1', '#D2B285']].forEach(([o, c]) => el('stop', { offset: o, 'stop-color': c }, wood));
    const ball = el('radialGradient', { id: 'sd-ball', cx: '.3', cy: '.3', r: '.8' }, defs);
    [['0', '#FFFFFF'], ['.6', '#F7F5EF'], ['1', '#D9D5CA']].forEach(([o, c]) => el('stop', { offset: o, 'stop-color': c }, ball));
    const rows = ['ref', 'cor'].map((k, r) => {
      const yc = YC[r], P = D[k];
      const clip = el('clipPath', { id: 'sd-clip-' + k }, defs);
      el('rect', { x: 0, y: yc - UP, width: W, height: RH, rx: 16 }, clip);
      el('rect', { x: 0, y: yc - UP, width: W, height: RH, rx: 16, fill: BG });
      const g = el('g', { 'clip-path': 'url(#sd-clip-' + k + ')' });
      el('circle', { cx: X(D.R) + 5, cy: yc + 9, r: R, fill: '#24272D', opacity: 0.11 }, g);
      el('circle', { cx: X(D.R), cy: yc, r: R, fill: 'url(#sd-ball)', stroke: '#B4BABF', 'stroke-width': 1.5 }, g);
      const cue = el('g', {}, g);                    // drawn with its tip at the origin, moved every frame
      const tw = 0.0125 * S, x_t = -0.006 * S, x_f = x_t - 0.022 * S;
      el('path', { d: `M-1400 ${-0.0102 * S} L${x_f} ${-0.0064 * S} L${x_f} ${0.0064 * S} L-1400 ${0.0102 * S} Z`, fill: 'url(#sd-wood)', stroke: '#C4A27A', 'stroke-width': 1 }, cue);
      el('rect', { x: x_f, y: -tw / 2 - 0.5, width: x_t - x_f, height: tw + 1, fill: '#FBFAF6', stroke: '#D2CCBF', 'stroke-width': 1 }, cue);
      el('path', { d: `M${x_t} ${-tw / 2} L${-0.0025 * S} ${-tw / 2} Q0 ${-tw / 2} 0 ${-tw / 4} L0 ${tw / 4} Q0 ${tw / 2} ${-0.0025 * S} ${tw / 2} L${x_t} ${tw / 2} Z`, fill: '#39424A' }, cue);
      el('line', { x1: 0, y1: yc, x2: W, y2: yc, stroke: '#0E1013', 'stroke-width': 1.6, 'stroke-dasharray': '9 8', opacity: 0.55 }, g);
      const ghost = k === 'cor' ? el('polyline', { fill: 'none', stroke: COL.ref, 'stroke-width': 2.4, 'stroke-dasharray': '7 6', opacity: 0.8 }, g) : null;
      const arrows = k === 'cor' ? D.ticks.map((tk) => {
        const x = X(tk.along), y1 = yc - tk.ref * S, y2 = yc - tk.cor * S, s = y2 < y1 ? -1 : 1, a = el('g', { opacity: 0 }, g);
        if (Math.abs(y2 - y1) < 5) return { i: tk.i, a: null };
        el('line', { x1: x, y1, x2: x, y2: y2 - s * 7, stroke: COL.cor, 'stroke-width': 2.2 }, a);
        el('path', { d: `M${x - 5.5} ${y2 - s * 8} L${x} ${y2} L${x + 5.5} ${y2 - s * 8} Z`, fill: COL.cor }, a);
        return { i: tk.i, a };
      }) : [];
      el('polyline', { fill: 'none', stroke: '#fff', 'stroke-width': 8, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', opacity: 0.9, class: 'halo' }, g);
      const trail = el('polyline', { fill: 'none', stroke: COL[k], 'stroke-width': 4, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, g);
      const halo = $('.halo', g);
      el('text', { x: VX + 20, y: yc - UP + (VX ? 36 : 30), 'font-size': VX ? 25 : 17, 'font-weight': 600, fill: TXT[k] }).textContent = NAME[k];
      // read-out at contact
      const lat = P.lateral_mm, ya = yc - lat * 1e-3 * S, xa = X(D.R) - Math.sqrt(Math.max(R * R - (lat * 1e-3 * S) ** 2, 0));
      const out = el('g', { opacity: 0, style: 'transition:opacity .45s' });
      el('circle', { cx: xa, cy: ya, r: 6, fill: COL[k], stroke: '#fff', 'stroke-width': 2 }, out);
      const big = Math.abs(lat) >= 1.5, xb = xa - 0.017 * S;        // the gap is measured on the white ferrule
      if (big) {
        el('path', { d: `M${xb - 8} ${yc} H${xb + 8} M${xb} ${yc} V${ya} M${xb - 8} ${ya} H${xb + 8}`, stroke: ERR, 'stroke-width': 3, fill: 'none' }, out);
      }
      const ty = Math.min(yc - 18, ya - tw / 2 - 16);              // above the planned line and above the cue
      const t1 = el('text', { x: xa - 8, y: ty, 'font-size': VX ? 22 : 15.5, 'text-anchor': 'end', fill: '#3B414B' }, out);
      const n1 = el('tspan', { 'font-size': VX ? 42 : 30, 'font-weight': 700, fill: big ? '#C9485D' : TXT.cor }, t1);
      n1.textContent = Math.abs(lat).toFixed(1) + ' mm';
      if (!VX) el('tspan', { dx: 9 }, t1).textContent = big ? (lat < 0 ? 'right of the planned line' : 'left of the planned line') : 'from the planned line';
      const pts = P.along.map((a, i) => X(a).toFixed(1) + ',' + (yc - P.left[i] * S).toFixed(1));
      const gpts = k === 'cor' ? D.ref.along.map((a, i) => X(a).toFixed(1) + ',' + (yc - D.ref.left[i] * S).toFixed(1)) : [];
      return { k, yc, P, cue, trail, halo, ghost, arrows, out, pts, gpts };
    });
    const note = el('text', { x: VX + 20, y: YC[1] - UP + RH - 16, 'font-size': VX ? 22.5 : 14.5, fill: '#4C5563' });
    note.textContent = VX ? 'dashed: the tip without correction · arrows: the correction'
      : 'dashed: where the tip goes without correction · arrows: the correction at each control step';

    const n = D.ref.along.length;
    const i0 = Math.max(0, D.ref.along.findIndex((a) => X(a) > VX + 30));     // narrow view: start when the tip comes into view
    const T = (n - 1 - i0) * D.dt * 1000 * SLOW;                              // ms of animation up to contact
    const draw = (u) => {            // u: 0..1 through the forward stroke
      const f = i0 + u * (n - 1 - i0), i = Math.min(n - 1, Math.floor(f)), w = Math.min(1, f - i), j = Math.min(n - 1, i + 1);
      rows.forEach((r) => {
        const a = r.P.along[i] * (1 - w) + r.P.along[j] * w, l = r.P.left[i] * (1 - w) + r.P.left[j] * w;
        r.cue.setAttribute('transform', `translate(${X(a).toFixed(2)} ${(r.yc - l * S).toFixed(2)})`);
        const p = r.pts.slice(0, i + 1).join(' ');
        r.trail.setAttribute('points', p); r.halo.setAttribute('points', p);
        if (r.ghost) r.ghost.setAttribute('points', r.gpts.slice(0, i + 1).join(' '));
        r.arrows.forEach((t) => t.a && t.a.setAttribute('opacity', t.i <= i ? 1 : 0));
        r.out.setAttribute('opacity', u >= 1 ? 1 : 0);
      });
    };
    let t0 = 0, raf = 0, running = false;
    const tick = (now) => {
      if (!running) return;
      if (!t0) t0 = now;
      const t = now - t0;
      if (t > T + HOLD) { t0 = now; draw(0); } else draw(Math.min(1, t / T));
      raf = requestAnimationFrame(tick);
    };
    const run = () => { if (running) return; running = true; t0 = 0; raf = requestAnimationFrame(tick); };
    const stop = () => { running = false; cancelAnimationFrame(raf); };
    $('.stroke-replay', root).addEventListener('click', () => { stop(); draw(0); run(); });
    if (reduceMotion) { draw(1); return; }
    draw(0);
    if (hasIO) new IntersectionObserver(([e]) => (e.isIntersecting ? run() : stop()), { threshold: 0.3 }).observe(root);
    else run();
  }
  const sd = $('#stroke-demo');
  if (sd && window.SPOTON_STROKE) strokeDemo(sd, window.SPOTON_STROKE);

  // ------------------------------------------------------------------ navigation
  const links = new Map($$('.nav nav a').map((a) => [a.getAttribute('href').slice(1), a]));
  if (hasIO) {
    const spy = new IntersectionObserver((es) => es.forEach((e) => {
      if (!e.isIntersecting || !links.has(e.target.id)) return;
      links.forEach((a) => a.removeAttribute('aria-current'));
      links.get(e.target.id).setAttribute('aria-current', 'true');
    }), { rootMargin: '-45% 0px -50% 0px' });
    links.forEach((a, id) => { const s = document.getElementById(id); if (s) spy.observe(s); });
  }
})();
