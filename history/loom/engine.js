  // Time of day picks the dye: night, morning, afternoon, evening.
  T = ['#373d94', '#e9a227', '#d94b35', '#a84a93'];
  tone(m) { return m < 300 || m >= 1290 ? this.T[0] : m < 720 ? this.T[1] : m < 1050 ? this.T[2] : this.T[3]; }
  rgb(h) { return [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)); }
  dye(e) { const j = (this.rnd(e.id, 5) - 0.5) * 22; return this.rgb(this.tone(e.m)).map((v, i) => Math.max(0, Math.min(255, v + j * (i === 1 ? 1 : 0.6)))); }

  // ---------- pointer ----------
  cv = (n) => {
    this.el = n;
    if (!n) return;
    this.ptrs = new Map();
    this.initGL(n);
    n.addEventListener('webglcontextlost', (ev) => { ev.preventDefault(); this.gl = null; });
    n.addEventListener('webglcontextrestored', () => this.initGL(n));
    const pt = (ev) => { const b = n.getBoundingClientRect(), s = b.width / n.clientWidth || 1; return { x: (ev.clientX - b.left) / s, y: (ev.clientY - b.top) / s }; };
    const on = (k, f) => n.addEventListener(k, f, { passive: false });
    const secs = () => performance.now() / 1000;
    on('pointerdown', (ev) => {
      const p = pt(ev); this.last = secs();
      try { n.setPointerCapture(ev.pointerId); } catch (e) {}
      const g = { ...p, sx: p.x, sy: p.y, sum: 0, touch: ev.pointerType === 'touch' };
      this.ptrs.set(ev.pointerId, g);
      this.px = p.x; this.py = p.y; this.seize(g);
    });
    on('pointermove', (ev) => {
      const p = pt(ev), now = secs(), g = this.ptrs.get(ev.pointerId), dt = Math.max(0.004, now - (this.last || now));
      this.last = now;
      if (g) { g.sum += Math.hypot(p.x - g.x, p.y - g.y); g.vx = (p.x - g.x) / dt; g.x = p.x; g.y = p.y; this.move(g); }
      else if (this.px !== undefined) this.brush(this.px, this.py, p.x, p.y, dt);
      this.px = p.x; this.py = p.y;
    });
    const up = (ev) => {
      const g = this.ptrs.get(ev.pointerId);
      if (!g) return;
      this.ptrs.delete(ev.pointerId); this.last = secs();
      if (g.sum < 8) this.tap(g); else this.release(g);
      if (g.touch) this.px = undefined;
    };
    on('pointerup', up); on('pointercancel', up);
    on('pointerleave', () => { if (!this.ptrs.size) this.px = undefined; });
    on('wheel', (ev) => { ev.preventDefault(); this.acc = (this.acc || 0) + (Math.abs(ev.deltaX) > Math.abs(ev.deltaY) ? ev.deltaX : ev.deltaY); if (Math.abs(this.acc) > 60) { this.step(this.acc > 0 ? 1 : -1); this.acc = 0; } });
  };
  ov = (n) => { this.ovEl = n; };
  cap = (n) => { this.capEl = n; };

  // What a press takes hold of: the beam, a thread, or the cloth itself.
  seize(g) {
    const G = this.geo;
    if (!G) return;
    if (g.y < G.y0 + (g.touch ? 20 : 12) && this.maxOff() > 0) { g.kind = 'beam'; g.off = this.offT; return; }
    const at = this.pick(g.x, g.y, g.touch);
    g.e = at && !this.state.rec ? at.e : null; g.at = at;
    if (at && at.V < -0.1) { g.kind = 'warp'; return; }
    g.kind = 'cloth';
    let best = 1e9;
    for (let i = this.C; i < this.N; i++) { const q = Math.hypot(this.X[i * 3] - g.x, this.X[i * 3 + 1] - g.y); if (q < best) { best = q; g.i = i; } }
    if (best > 60) g.kind = null;
    else { g.ox = this.X[g.i * 3] - g.x; g.oy = this.X[g.i * 3 + 1] - g.y; }
  }
  move(g) {
    if (g.kind === 'beam') { this.offT = Math.max(0, Math.min(this.maxOff(), g.off + (g.sy - g.y) / this.geo.rh)); return; }
    if (g.kind === 'warp') { this.strum(g.x - (g.vx || 0) * 0.016, g.x, g.y); return; }
    if (g.sum >= 8 && g.kind === 'cloth' && g.e && !(this.pull && this.pull.g)) this.draw_out(g);
  }
  tap(g) {
    const id = g.e ? g.e.id : null;
    if (g.at) this.pluck(g.at.u, g.at.V, id === null ? 160 : 340);
    this.setState((s) => ({ pin: id !== null && id === s.pin ? null : id, editId: null, flash: null }));
  }
  release(g) {
    if (g.kind === 'beam') this.offT = Math.round(this.offT);
    if (this.pull && this.pull.g === g) { const id = this.pull.e.id; this.pull.g = null; this.pull.t = 0; this.setState({ pulling: null, pin: id, editId: null, flash: null }); }
  }
  step(k) {
    const l = this.sorted(), i = l.findIndex((e) => e.id === this.state.pin), j = i + k, e = j < 0 ? null : l[Math.min(l.length - 1, j)];
    this.last = performance.now() / 1000;
    this.setState({ editId: null, flash: null, pin: e ? e.id : null });
    if (e) { this.reveal(e.d); const b = this.seg && this.seg.get(e.id); if (b) this.pluck((b.a + b.b) / 2, e.d + 0.5, 240); }
  }
  shown() {
    const s = this.state, by = (id) => id === null || id === undefined ? null : s.entries.find((x) => x.id === id);
    return s.rec ? null : by(s.pulling) || by(s.pin) || by(s.hot) || by(s.flash);
  }

  componentDidMount() {
    this.mq = window.matchMedia('(prefers-reduced-motion: reduce)');
    this.last = performance.now() / 1000;
    this.loop = () => {
      this.raf = requestAnimationFrame(this.loop);
      const now = performance.now() / 1000; this.fr = (this.fr || 0) + 1;
      // Left alone, it drops to half rate so it can sit open all day.
      if (!this.ptrs || (!this.ptrs.size && !this.state.rec && !this.live && now - this.last > 5 && this.fr % 2)) return;
      this.frame(now);
    };
    this.loop();
  }
  componentWillUnmount() { cancelAnimationFrame(this.raf); clearInterval(this.timer); clearTimeout(this.t3); }
  voice(t) { return Math.sin(t * 1.3) < -0.75 ? 0.04 : 0.2 + 0.8 * Math.abs(Math.sin(t * 7.3) * Math.sin(t * 3.1 + 1)); }
  ease(a, b, r) { return a + (b - a) * (1 - Math.exp(-r * this.dt)); }

  // ---------- cloth ----------
  // A 46 x 46 sheet of points held by the beam. Threads along a day are rows, warp threads are columns.
  C = 46; R = 46; N = 46 * 46; F = 34; FN = 7;
  measure(w, h) {
    const small = h < 260, y0 = small ? 13 : 20, open = Math.max(20, Math.min(48, h * 0.085)), tail = Math.max(16, Math.min(50, h * 0.085));
    const bw = Math.min(w - (w < 330 ? 34 : 56), Math.max(660, h * 4.2 * (small ? 1 : 0))), room = h - y0 - tail - 14, rh = Math.max(10, Math.min(16, (room - open) / 35));
    const len = open + rh * Math.min(35, Math.floor((room - open) / rh)); // whole days only
    return { w, h, y0, open, tail, bw, x0: (w - bw) / 2, rh, len, span: len / rh, open0: open / rh, nw: Math.round(bw / Math.max(11, Math.min(15, rh * 1.02))), shed: Math.max(2, Math.round(Math.min(44, h * 0.09) / rh)) };
  }
  fit(w, h) {
    const g = this.geo, n = this.measure(w, h), { C, R, N } = this;
    if (g && g.w === w && g.h === h) return;
    this.geo = n;
    if (!g) {
      this.X = new Float32Array(N * 3); this.P = new Float32Array(N * 3); this.NR = new Float32Array(N * 3);
      this.gather = new Float32Array(N); this.off = this.offT = 0; this.shed = 0; this.shedT = 1;
      for (let i = 0; i < N; i++) { const c = i % C, r = (i / C) | 0; this.X.set([n.x0 + n.bw * c / (C - 1), n.y0 + n.len * r / (R - 1), 10 * Math.sin(c * 0.5) * r / R], i * 3); }
      this.P.set(this.X);
      this.fr3 = new Float32Array(this.F * this.FN * 3); this.fp3 = new Float32Array(this.F * this.FN * 3);
      for (let f = 0; f < this.F; f++) for (let k = 0; k < this.FN; k++) this.fr3.set([n.x0 + n.bw * (f + 0.5) / this.F, n.y0 + n.len + n.tail * k / (this.FN - 1), 0], (f * this.FN + k) * 3);
      this.fp3.set(this.fr3);
      this.wo = new Float32Array(200); this.wv = new Float32Array(200);
    } else {
      const map = (A, i, was) => { A[i] = n.x0 + (was[0] - g.x0) * n.bw / g.bw; A[i + 1] = n.y0 + (was[1] - g.y0) * n.len / g.len; };
      for (const A of [this.X, this.P, this.fr3, this.fp3]) for (let i = 0; i < A.length; i += 3) map(A, i, [A[i], A[i + 1]]);
      this.offT = Math.min(this.offT, this.maxOff());
    }
    this.dirty = true;
  }
  maxOff() { const G = this.geo; return Math.max(0, 35 - (G.span - G.open0)); }
  V0() { return this.off - this.geo.open0; }
  reveal(d) { const G = this.geo; if (!G) return; const vis = G.span - G.open0; if (d < this.offT + 0.5) this.offT = Math.max(0, d - 1); else if (d > this.offT + vis - 2) this.offT = Math.min(this.maxOff(), Math.round(d - vis + 2)); }
  // Position on the moving cloth for a fraction across (u) and a day (V).
  at(u, V, o) {
    const { C, R, X } = this, fc = Math.max(0, Math.min(C - 1.001, u * (C - 1))), fr = Math.max(0, Math.min(R - 1.001, (V - this.V0()) / this.geo.span * (R - 1)));
    const c = fc | 0, r = fr | 0, a = fc - c, b = fr - r, i = (r * C + c) * 3, j = i + C * 3;
    for (let k = 0; k < 3; k++) o[k] = (X[i + k] * (1 - a) + X[i + 3 + k] * a) * (1 - b) + (X[j + k] * (1 - a) + X[j + 3 + k] * a) * b;
    return o;
  }
  // Move the cloth at (u, V) by a vector, sharing it over a soft patch.
  tug(u, V, dx, dy, dz, vel) {
    const { C, R, X, P } = this, fc = u * (C - 1), fr = (V - this.V0()) / this.geo.span * (R - 1), k = 2.4;
    for (let r = Math.max(1, Math.floor(fr - k)); r <= Math.min(R - 1, fr + k); r++) for (let c = Math.max(0, Math.floor(fc - k)); c <= Math.min(C - 1, fc + k); c++) {
      const g = Math.exp(-((r - fr) ** 2 + (c - fc) ** 2) / 2.4), i = (r * C + c) * 3, A = vel ? P : X, s = vel ? -g : g;
      A[i] += dx * s; A[i + 1] += dy * s; A[i + 2] += dz * s;
    }
  }
  pluck(u, V, f) { if (this.X) this.tug(u, V, 0, 0, f / 480, true); }
  // A passing hand: pushes cloth back and drags it a little the same way; bare warp gets strummed.
  brush(x0, y0, x1, y1, dt) {
    if (!this.X) return;
    const { X, P, N, C } = this, vx = Math.max(-1600, Math.min(1600, (x1 - x0) / dt)), vy = Math.max(-1600, Math.min(1600, (y1 - y0) / dt)), sp = Math.hypot(vx, vy);
    this.strum(x0, x1, y1);
    const hit = (A, Q, i, m) => { const q = ((A[i] - x1) ** 2 + (A[i + 1] - y1) ** 2) / 1900; if (q < 5) { const g = Math.exp(-q) * m / 480 * Math.min(1, dt * 60); Q[i] -= vx * 0.045 * g; Q[i + 1] -= vy * 0.03 * g; Q[i + 2] += sp * 0.16 * g; } };
    for (let i = C; i < N; i++) hit(X, P, i * 3, 1);
    for (let i = 0; i < this.fr3.length; i += 3) hit(this.fr3, this.fp3, i, 5);
  }
  strum(a, b, y) {
    const G = this.geo, fell = G.y0 - this.V0() * G.rh;
    if (y < G.y0 + 4 || y > fell - 2) return;
    const cell = G.bw / G.nw, i0 = (Math.min(a, b) - G.x0) / cell - 0.5, i1 = (Math.max(a, b) - G.x0) / cell - 0.5, dir = Math.sign(b - a);
    for (let i = Math.max(0, Math.ceil(i0)); i <= Math.min(G.nw - 1, i1); i++) { this.wo[i] = Math.max(-1.1, Math.min(1.1, this.wo[i] + dir * 0.75)); this.wv[i] = 0; this.ringing = true; }
  }
  // Which thread is under a point on the moving cloth.
  pick(x, y, fat) {
    const { X, C, R } = this, G = this.geo;
    let out = null, z = -1e9;
    for (let r = 0; r < R - 1; r++) for (let c = 0; c < C - 1; c++) {
      const i = (r * C + c) * 3, j = i + C * 3;
      if (Math.min(X[i], X[j], X[i + 3], X[j + 3]) > x || Math.max(X[i], X[j], X[i + 3], X[j + 3]) < x || Math.min(X[i + 1], X[i + 4], X[j + 1], X[j + 4]) > y || Math.max(X[j + 1], X[j + 4], X[i + 1], X[i + 4]) < y) continue;
      let a = 0.5, b = 0.5;
      for (let n = 0; n < 4; n++) {
        const f = (k) => (X[i + k] * (1 - a) + X[i + 3 + k] * a) * (1 - b) + (X[j + k] * (1 - a) + X[j + 3 + k] * a) * b - (k ? y : x);
        const da = (k) => (X[i + 3 + k] - X[i + k]) * (1 - b) + (X[j + 3 + k] - X[j + k]) * b, db = (k) => (X[j + k] - X[i + k]) * (1 - a) + (X[j + 3 + k] - X[i + 3 + k]) * a;
        const D = da(0) * db(1) - da(1) * db(0) || 1e-6, fx = f(0), fy = f(1);
        a -= (fx * db(1) - fy * db(0)) / D; b -= (fy * da(0) - fx * da(1)) / D;
      }
      if (a < -0.02 || a > 1.02 || b < -0.02 || b > 1.02 || X[i + 2] < z) continue;
      z = X[i + 2]; out = { u: (c + a) / (C - 1), V: this.V0() + (r + b) / (R - 1) * G.span, e: null };
    }
    if (!out) return null;
    const find = (d) => { if (this.seg) for (const [id, b] of this.seg) if (b.d === d && out.u >= b.a && out.u < b.b) return this.state.entries.find((e) => e.id === id) || null; return null; };
    const d = Math.floor(out.V);
    out.e = find(d);
    if (!out.e && fat) { const s = out.V - d < 0.5 ? -1 : 1; out.e = find(d + s) || find(d - s); }
    if (out.e) out.d = out.e.d;
    return out;
  }

  // ---------- pulling a thread out ----------
  draw_out(g) {
    const b = this.seg.get(g.e.id), G = this.geo, n = 34;
    if (!b) return;
    const u = Math.max(b.a, Math.min(b.b, g.at.u)), H = Math.min(165, G.h * 0.34), q = [];
    this.pull = { g, e: g.e, d: g.e.d, u, b, H, s: 6, L: 14, n, out: 0, X: new Float32Array(n * 3), P: new Float32Array(n * 3), col: this.dye(g.e) };
    this.at(u, g.e.d + 0.5, q);
    for (let i = 0; i < n; i++) this.pull.X.set([q[0] + (i / (n - 1) - 0.5) * 12, q[1], q[2] + 6], i * 3);
    this.pull.P.set(this.pull.X);
    this.setState({ pulling: g.e.id, pin: null, editId: null, flash: null });
  }
  stepPull(dt) {
    const p = this.pull, G = this.geo, V = p.d + 0.5, n = p.n, A = this.qa, B = this.qb, M = this.qm;
    const mx = (u) => Math.max(p.b.a + 0.004, Math.min(p.b.b - 0.004, u));
    p.ua = mx(p.u - p.s / G.bw); p.ub = mx(p.u + p.s / G.bw);
    if (p.ub - p.ua < 8 / G.bw) { p.ua = p.u - 4 / G.bw; p.ub = p.u + 4 / G.bw; }
    this.at(p.ua, V, A); this.at(p.ub, V, B); this.at(p.u, V, M);
    const flat = Math.hypot(B[0] - A[0], B[1] - A[1]);
    let hold = -1;
    if (p.g) {
      const x = p.g.x, y = p.g.y, la = Math.hypot(x - A[0], y - A[1]), lb = Math.hypot(x - B[0], y - B[1]), far = Math.hypot(x - M[0], y - M[1]);
      // The exits slide apart as the thread comes free, and it slips out against friction.
      const sT = 8 + Math.min(1, far / p.H) * Math.min(150, G.bw * 0.3), max = 2 * Math.hypot(p.H, p.s);
      p.s += (sT - p.s) * Math.min(1, dt * 14);
      p.L += (Math.min(max, la + lb) - p.L) * Math.min(1, dt * 26); p.L = Math.max(p.L, flat * 1.02);
      // Past its length, the thread is taut and the whole cloth comes with it.
      const over = la + lb - p.L;
      if (over > 0) { const f = Math.min(0.9, over * 0.012) / 2; this.tug(p.ua, V, (x - A[0]) / (la + 1) * f, (y - A[1]) / (la + 1) * f, 0.1 * f); this.tug(p.ub, V, (x - B[0]) / (lb + 1) * f, (y - B[1]) / (lb + 1) * f, 0.1 * f); }
      const reach = Math.min(1, p.L / (la + lb));
      p.hx = M[0] + (x - M[0]) * reach; p.hy = M[1] + (y - M[1]) * reach;
      hold = Math.max(2, Math.min(n - 3, Math.round(la / (la + lb) * (n - 1))));
      p.out += (Math.min(1, far / p.H) - p.out) * Math.min(1, dt * 12);
    } else {
      p.t += dt;
      p.L += (flat * 1.01 - p.L) * Math.min(1, dt * (3 + p.t * 30));
      if (p.L < flat * 1.12 + 3) p.s += (3 - p.s) * Math.min(1, dt * 11);
      p.out += (0 - p.out) * Math.min(1, dt * 9);
      if (p.s < 5.5 && p.L < flat + 8) { this.pluck(p.u, V, 420); this.pull = null; this.dirty = true; return; }
    }
    const X = p.X, P = p.P, rest = p.L / (n - 1), dmp = Math.exp(-dt * 2.6);
    for (let i = 1; i < n - 1; i++) for (let k = 0; k < 3; k++) { const j = i * 3 + k, v = (X[j] - P[j]) * dmp; P[j] = X[j]; X[j] += v + (k === 1 ? 1900 : k === 2 ? (22 - X[j]) * 60 : 0) * dt * dt; }
    for (let it = 0; it < 7; it++) {
      for (let k = 0; k < 3; k++) { X[k] = A[k] + (k === 2 ? 3 : 0); X[(n - 1) * 3 + k] = B[k] + (k === 2 ? 3 : 0); }
      if (hold > 0) { X[hold * 3] = p.hx; X[hold * 3 + 1] = p.hy; X[hold * 3 + 2] = M[2] + 26; }
      for (let i = 0; i < n - 1; i++) this.link(X, i * 3, i * 3 + 3, rest, 1, 1, 1);
    }
  }
  link(X, i, j, rest, k, wi, wj) {
    const dx = X[j] - X[i], dy = X[j + 1] - X[i + 1], dz = X[j + 2] - X[i + 2], l = Math.sqrt(dx * dx + dy * dy + dz * dz) || 1e-6, s = (l - rest) / l * k / (wi + wj);
    X[i] += dx * s * wi; X[i + 1] += dy * s * wi; X[i + 2] += dz * s * wi; X[j] -= dx * s * wj; X[j + 1] -= dy * s * wj; X[j + 2] -= dz * s * wj;
  }
  qa = [0, 0, 0]; qb = [0, 0, 0]; qm = [0, 0, 0]; q0 = [0, 0, 0];

  // Slack for a pulled thread is drawn from its own row, so the cloth gathers around the exits.
  setGather() {
    const { C, R, gather } = this, p = this.pull, had = this.gathered;
    this.gathered = !!p;
    if (!p && !had) return;
    gather.fill(0);
    if (!p || p.ua === undefined) return;
    const G = this.geo, fr = (p.d + 0.5 - this.V0()) / G.span * (R - 1), taken = Math.min(0.5, (p.L / Math.max(20, 2 * p.s) - 1) * 0.3 * p.out + p.out * 0.16);
    for (let r = Math.max(1, Math.floor(fr - 3)); r <= Math.min(R - 1, fr + 3); r++) { const w = Math.exp(-((r - fr) ** 2) / 1.6) * taken; for (let c = 0; c < C - 1; c++) { const u = (c + 0.5) / (C - 1), o = Math.max(0, p.ua - u, u - p.ub); gather[r * C + c] = w * Math.exp(-o / 0.17); } }
  }

  stepCloth(dt, t) {
    const { X, P, C, R, N, gather } = this, G = this.geo, hx = G.bw / (C - 1), hy = G.len / (R - 1), hd = Math.hypot(hx, hy);
    const dmp = Math.exp(-dt * 1.5), dz = Math.exp(-dt * 2.4), g = 1500 * dt * dt, calm = this.mq.matches ? 0 : 1;
    const gust = calm * (12 + 34 * Math.max(0, Math.sin(t * 0.31)) ** 3 + this.lv * 26) * dt * dt;
    const fell = Math.max(0, -this.V0() / G.span * (R - 1));
    for (let r = 1; r < R; r++) {
      const dep = r / R, a = Math.sin(t * 0.8 - r * 0.09), b = Math.sin(t * 1.27 + r * 0.05);
      for (let c = 0; c < C; c++) {
        const i = (r * C + c) * 3, vx = (X[i] - P[i]) * dmp, vy = (X[i + 1] - P[i + 1]) * dmp, vz = (X[i + 2] - P[i + 2]) * dz;
        P[i] = X[i]; P[i + 1] = X[i + 1]; P[i + 2] = X[i + 2];
        X[i] += vx; X[i + 1] += vy + g; X[i + 2] += vz + gust * dep * (Math.sin(c * 0.21 + t * 1.1) * a + 0.7 * Math.sin(c * 0.11 - t * 0.7) * b) - X[i + 2] * 1.6 * dt * dt;
        if (X[i + 2] < -26) { X[i + 2] = -26; P[i + 2] = -26; }
      }
    }
    for (const h of this.ptrs.values()) if (h.kind === 'cloth' && h.sum >= 8 && !(this.pull && this.pull.g === h)) {
      const c = h.i % C, r = (h.i / C) | 0, j = h.i * 3, k = 0.05;
      this.tug(c / (C - 1), this.V0() + r / (R - 1) * G.span, (h.x + h.ox - X[j]) * k, (h.y + h.oy - X[j + 1]) * k, (30 - X[j + 2]) * k * 0.5);
    }
    const link = this.link;
    for (let r = 0; r < R; r++) {
      const w = r ? 1 : 0, bare = r < fell - 0.2;
      for (let c = 0; c < C; c++) {
        const i = r * C + c, i3 = i * 3;
        if (r < R - 1) link(X, i3, i3 + C * 3, hy, 1, w, 1);
        if (r && c < C - 1) link(X, i3, i3 + 3, hx * (1 - gather[i]), bare ? 0.04 : 0.8, 1, 1);
        if (r && r < R - 1 && c < C - 1 && !bare) { link(X, i3, i3 + C * 3 + 3, hd, 0.1, 1, 1); link(X, i3 + 3, i3 + C * 3, hd, 0.1, 1, 1); }
        if (r < R - 2) link(X, i3, i3 + C * 6, hy * 2, 0.05, w, 1);
        if (r && c < C - 2 && !bare) link(X, i3, i3 + 6, hx * (2 - gather[i] * 2), 0.05, 1, 1);
      }
    }
    // Fringe: loose warp ends, each its own little rope.
    const { fr3: f3, fp3: q3, F, FN } = this, seg = G.tail / (FN - 1), fd = Math.exp(-dt * 3), last = (R - 1) * C;
    for (let f = 0; f < F; f++) {
      const fc = (f + 0.5) / F * (C - 1), c = fc | 0, a = fc - c, i = (last + c) * 3, o = f * FN * 3, ln = seg * (0.82 + 0.3 * this.rnd(f, 3));
      for (let k = 0; k < 3; k++) f3[o + k] = X[i + k] * (1 - a) + X[i + 3 + k] * a;
      for (let j = 1; j < FN; j++) { const q = o + j * 3; for (let k = 0; k < 3; k++) { const v = (f3[q + k] - q3[q + k]) * fd; q3[q + k] = f3[q + k]; f3[q + k] += v + (k === 1 ? g : k === 0 ? calm * Math.sin(t * 1.3 + f * 0.5) * 26 * dt * dt : 0); } }
      for (let it = 0; it < 2; it++) for (let j = 0; j < FN - 1; j++) link(f3, o + j * 3, o + j * 3 + 3, ln, 1, j ? 1 : 0, 1);
    }
  }

  // ---------- dictating: the live thread ----------
  // The voice shakes the shuttle end; the shake then travels down the thread as a real wave and bounces off the edge.
  SN = 120;
  startLive() {
    this.t0 = performance.now() / 1000; this.offT = 0; this.pull = null;
    this.live = { y: new Float32Array(120), p: new Float32Array(120), pass: 0, dir: 1, s: 0, on: 0, land: 0, id: null, col: this.rgb(this.tone(this.now())) };
    this.setState({ pulling: null });
  }
  endLive(id) { const l = this.live; if (l) { l.id = id; l.end = true; if (!l.land) { l.land = 0.001; } } }
  stepLive(dt, t) {
    const l = this.live, n = this.SN, G = this.geo;
    l.on = Math.min(1, l.on + dt * 2.2);
    if (l.land) {
      l.land += dt / 0.6;
      for (let i = 0; i < n; i++) { l.y[i] *= 1 - dt * 14; l.p[i] = l.y[i]; }
      if (l.land >= 1) {
        // The beat: the new thread is packed down against the cloth.
        for (let i = 0; i < 9; i++) this.tug((i + 0.5) / 9, 0.6, 0, (l.end ? 150 : 60) * dt, (i % 2 ? 1 : -1) * (l.end ? 30 : 12) * dt, true);
        l.beaten = this.state.recS || l.beaten || 1;
        if (l.end) { this.shot = { s: l.s, dir: l.dir, a: 1 }; this.live = null; return; }
        l.land = 0; l.s = 0; l.dir *= -1; l.pass++; this.shedT = -this.shedT; l.y.fill(0); l.p.fill(0);
      }
      return;
    }
    if (l.on > 0.45) l.s = Math.min(1, l.s + dt / 11);
    if (l.s >= 1) { l.land = 0.001; return; }
    const top = Math.max(2, Math.floor(l.s * (n - 1))), amp = Math.min(15, G.shed * G.rh * 0.4), c2 = (70 * dt) ** 2, d = Math.exp(-dt * 0.9);
    let prev = l.y[0];
    for (let i = 1; i < top; i++) { const y = l.y[i], a = prev - 2 * y + l.y[i + 1]; prev = y; l.y[i] = y + (y - l.p[i]) * d + a * c2; l.p[i] = y; }
    const drive = this.lv * amp * (Math.sin(t * 19) + 0.45 * Math.sin(t * 31 + 1)) * Math.min(1, l.s * 8);
    for (let i = top; i < Math.min(n, top + 2); i++) { l.p[i] = l.y[i]; l.y[i] = drive; }
  }
  // Threads in a day sit side by side, as long as they took to say; lengths ease when a new one joins.
  layoutRows() {
    const s = this.state, days = new Map(), seg = this.seg = this.seg || new Map(), l = this.live, first = !this.laid; this.laid = true;
    let moving = false;
    for (const e of s.entries) { if (!days.has(e.d)) days.set(e.d, []); days.get(e.d).push(e); }
    if (s.rec && l && l.beaten) { if (!days.has(0)) days.set(0, []); days.get(0).push({ id: 'live', d: 0, m: this.now(), secs: l.beaten }); }
    if (l && l.end && seg.has('live')) { seg.set(l.id, seg.get('live')); seg.delete('live'); }
    const seen = new Set();
    for (const [d, es] of days) {
      es.sort((a, b) => a.m - b.m || a.id - b.id);
      const len = es.map((e) => Math.max(0.09, Math.min(1, (e.secs || 6) / 45))), sum = len.reduce((a, b) => a + b, 0);
      let u = 0;
      es.forEach((e, i) => {
        const a = u, b = i === es.length - 1 ? 1 : (u += len[i] / sum); seen.add(e.id);
        let q = seg.get(e.id);
        if (!q) seg.set(e.id, q = first ? { a, b, d } : { a: 1, b: 1, d });
        if (Math.abs(q.a - a) + Math.abs(q.b - b) > 0.0005) { q.a = this.ease(q.a, a, 6); q.b = this.ease(q.b, b, 6); moving = true; } else { q.a = a; q.b = b; }
      });
    }
    for (const id of [...seg.keys()]) if (!seen.has(id)) seg.delete(id);
    return moving;
  }
  paintRows() {
    const s = this.state, W = 512, D = this.tex = this.tex || new Uint8Array(W * 64 * 4), lit = s.rec ? null : s.pulling ?? s.pin ?? s.hot ?? s.flash;
    const moving = this.layoutRows();
    this.glow = this.glow || new Map();
    let fading = false;
    const deep = s.pin !== null || s.pulling !== null ? 0.36 : 0.16; if (Math.abs((this.deep || 0.16) - deep) > 0.004) { this.deep = this.ease(this.deep || 0.16, deep, 9); fading = true; }
    const want = lit === null || lit === undefined ? 0 : 1;
    this.dimmed = this.dimmed || 0; if (Math.abs(this.dimmed - want) > 0.004) { this.dimmed = this.ease(this.dimmed, want, 9); fading = true; } else this.dimmed = want;
    if (lit !== null && lit !== undefined && !this.glow.has(lit)) this.glow.set(lit, 0);
    for (const [id, v] of this.glow) { const g = id === lit ? 1 : 0; if (Math.abs(v - g) > 0.004) { this.glow.set(id, this.ease(v, g, 9)); fading = true; } else if (!g) this.glow.delete(id); else this.glow.set(id, 1); }
    if (!moving && !fading && !this.dirty && s.entries === this.wasE) return;
    this.dirty = false; this.wasE = s.entries; this.texNew = true;
    const g0 = this.rgb('#d6cee7'), g1 = this.rgb('#c9bfdf');
    for (let d = 0; d < 62; d++) for (let x = 0, q = d * W * 4, g = d % 2 ? g0 : g1; x < W; x++, q += 4) { D[q] = g[0]; D[q + 1] = g[1]; D[q + 2] = g[2]; D[q + 3] = 118 + 26 * this.rnd(x >> 5, d); }
    for (const [id, b] of this.seg) {
      const e = id === 'live' ? { id: 77, m: this.now(), secs: 9 } : s.entries.find((v) => v.id === id);
      if (!e) continue;
      const on = this.glow.get(id) || 0, k = this.dimmed * (1 - on) * (this.deep = this.deep || 0.16), col = this.dye(e), x0 = Math.round(b.a * W), x1 = Math.round(b.b * W), bump = e.secs ? 78 : 14;
      for (let x = x0; x < x1; x++) {
        const q = (b.d * W + x) * 4, f = (x - x0) / 9, i = Math.floor(f), m = f - i, sm = m * m * (3 - 2 * m), v = this.rnd(i, e.id) * (1 - sm) + this.rnd(i + 1, e.id) * sm;
        for (let c = 0; c < 3; c++) D[q + c] = col[c] + (D[q + c] - col[c]) * k + (255 - col[c]) * on * 0.1;
        D[q + 3] = Math.min(255, 104 + bump * v + on * 34);
      }
    }
  }

  frame(now) {
    const el = this.el;
    if (!el) return;
    const w = el.clientWidth, h = el.clientHeight;
    if (w < 40 || h < 60) return;
    const raw = now - (this.pt0 || now); this.pt0 = now; this.dt = Math.min(0.05, raw);
    // If a machine cannot keep up, sharpness gives way before smoothness does.
    this.sharp = this.sharp || 1;
    if (now - this.last < 4 && raw < 0.2) { this.slow = (this.slow || 0.016) * 0.96 + raw * 0.04; if (this.slow > 0.026 && this.sharp > 0.5) { this.sharp *= 0.8; this.slow = 0.016; } }
    const k = Math.min(2, Math.max(2, window.devicePixelRatio || 1)) * this.sharp;
    for (const n of [el, this.ovEl]) if (n && (n.width !== Math.round(w * k) || n.height !== Math.round(h * k))) { n.width = Math.round(w * k); n.height = Math.round(h * k); }
    this.fit(w, h);
    const s = this.state, G = this.geo, still = this.mq.matches;
    if (s.pin !== null && s.editId === null && this.px === undefined && now - this.last > 40) { this.setState({ pin: null }); this.offT = 0; }
    this.lv = this.ease(this.lv || 0, s.rec && !still ? this.voice(now) : 0, 11);
    this.off = this.ease(this.off, s.rec || this.live ? -G.shed : this.offT, 5);
    this.shed = this.ease(this.shed, (this.live ? 1 : 0.35) * this.shedT, 7);
    // Fixed small steps keep the cloth steady at any frame rate.
    this.rest = Math.min(0.034, (this.rest || 0) + this.dt);
    this.setGather();
    for (const H = 1 / 480; this.rest >= H; this.rest -= H) {
      this.ph = (this.ph || 0) + H;
      this.stepCloth(H, this.ph);
      if (this.pull) this.stepPull(H);
      if (this.live) this.stepLive(H, this.ph);
      if (this.ringing || this.lv > 0.02) this.ring(H);
    }
    if (this.shot) { this.shot.a -= this.dt * 2.4; this.shot.s += this.dt * 0.9; if (this.shot.a <= 0) this.shot = null; }
    const over = !s.rec && !this.ptrs.size && this.px !== undefined ? this.pick(this.px, this.py) : null, hot = over && over.e ? over.e.id : null;
    if (hot !== s.hot) { this.setState({ hot }); if (hot !== null) this.pluck(over.u, over.d + 0.5, 46); }
    el.style.cursor = this.ptrs.size ? 'grabbing' : over ? (over.V < 0 ? 'default' : 'grab') : 'default';
    this.paintRows();
    this.render3(w, h, k);
    this.words(w, h, k);
    this.type();
  }
  ring(dt) {
    let e = 0; const n = this.geo.nw;
    for (let i = 0; i < n; i++) { this.wv[i] += (-this.wo[i] * 3600 - this.wv[i] * 3.4 + this.lv * 420 * Math.sin(this.ph * 50 + i * 0.6)) * dt; this.wo[i] += this.wv[i] * dt; e += Math.abs(this.wo[i]); }
    if (e < 0.02) { this.ringing = false; this.wo.fill(0); this.wv.fill(0); }
  }
  // Size the caption so the whole entry fits its corner of the tile.
  type() {
    const n = this.capEl, e = this.shown();
    if (!n) return;
    const wide = n.parentElement.clientWidth > 760 && n.parentElement.clientHeight > 330, side = wide ? Math.round(this.geo.x0) + 'px' : ''; if (n.style.left !== side) { n.style.left = side; n.style.right = side; }
    const len = e ? e.text.length : 16, W = n.clientWidth, H = n.clientHeight > 60 && n.clientHeight < 180 ? n.clientHeight : Math.max(90, n.parentElement.clientHeight - 20);
    let f = W > 420 ? 24 : 20;
    while (f > 14 && Math.ceil(len * f * 0.5 / W + 0.4) * f * 1.24 > H - 36) f--;
    if (n.dataset.f !== String(f)) { n.dataset.f = String(f); n.style.setProperty('--fs', f + 'px'); }
  }
  // The thread of thought: the entry's words ride on its thread while it is held out.
  words(w, h, k) {
    const n = this.ovEl, p = this.pull;
    if (!n) return;
    const c = n.getContext('2d');
    if (!p && !this.inked && this.gl) return;
    c.setTransform(k, 0, 0, k, 0, 0); c.clearRect(0, 0, w, h); this.inked = !!p;
    if (!this.gl) this.plain(c, w, h);
    if (!p || p.out < 0.12) return;
    const X = this.tp = this.tp || new Float32Array(p.n * 3), m = p.n, size = 16, below = p.hy > this.qm[1];
    X.set(p.X);
    for (let it = 0; it < 14; it++) for (let i = 1, a = X[0], b = X[1]; i < m - 1; i++) { const j = i * 3, x = X[j], y = X[j + 1]; X[j] = (a + 2 * x + X[j + 3]) / 4; X[j + 1] = (b + 2 * y + X[j + 4]) / 4; a = x; b = y; }
    // Set the letters on a line just outside the thread, so they never crowd the kink at the hand.
    const lift = below ? this.geo.rh * 0.36 + 15 : -(this.geo.rh * 0.36 + 5), Y = X.slice();
    for (let i = 0; i < m; i++) { const j = Math.max(0, i - 1) * 3, q = Math.min(m - 1, i + 1) * 3, dx = Y[q] - Y[j], dy = Y[q + 1] - Y[j + 1], l = Math.hypot(dx, dy) || 1, o = lift + Math.hypot(p.X[i * 3] - Y[i * 3], p.X[i * 3 + 1] - Y[i * 3 + 1]) * Math.sign(lift); X[i * 3] = Y[i * 3] - dy / l * o; X[i * 3 + 1] = Y[i * 3 + 1] + dx / l * o; }
    c.font = size + "px 'Young Serif', serif"; c.fillStyle = '#22163f'; c.strokeStyle = 'rgba(240,236,248,.92)'; c.lineWidth = 4; c.lineJoin = 'round'; c.textAlign = 'center';
    const lens = [0]; for (let i = 1; i < m; i++) lens.push(lens[i - 1] + Math.hypot(X[i * 3] - X[i * 3 - 3], X[i * 3 + 1] - X[i * 3 - 2]));
    const total = lens[m - 1], room = total - 20; let text = p.e.text;
    if (c.measureText(text).width > room) { while (text.length > 1 && c.measureText(text + '…').width > room) text = text.slice(0, -1); text = text.replace(/[\s,.;]+\S{0,2}$/, '') + '…'; }
    if (text.length < 5) return;
    let at = (total - c.measureText(text).width) / 2, i = 1;
    const put = [];
    for (const ch of text) {
      const cw = c.measureText(ch).width, mid = at + cw / 2; at += cw;
      while (i < m - 1 && lens[i] < mid) i++;
      const f = (mid - lens[i - 1]) / (lens[i] - lens[i - 1] || 1), a = Math.max(0, i - 2) * 3, b = Math.min(m - 1, i + 1) * 3;
      put.push([ch, X[i * 3 - 3] + (X[i * 3] - X[i * 3 - 3]) * f, X[i * 3 - 2] + (X[i * 3 + 1] - X[i * 3 - 2]) * f, Math.atan2(X[b + 1] - X[a + 1], X[b] - X[a])]);
    }
    c.globalAlpha = Math.min(1, (p.out - 0.12) * 4);
    for (const pass of [0, 1]) for (const [ch, x, y, r] of put) { c.save(); c.translate(x, y); c.rotate(r); if (pass) c.fillText(ch, 0, 0); else c.strokeText(ch, 0, 0); c.restore(); }
    c.globalAlpha = 1;
  }
  // Without a graphics card: same cloth, drawn simply.
  plain(c) {
    const G = this.geo, q = this.q0, D = this.tex; c.lineCap = 'butt'; c.lineWidth = G.rh * 0.86; this.inked = true;
    for (let d = Math.max(0, Math.ceil(this.V0())); d < Math.min(35, this.V0() + G.span); d++) for (let i = 0; i < 40; i++) { const o = (d * 512 + Math.floor((i + 0.5) * 12.8)) * 4; c.strokeStyle = `rgb(${D[o]},${D[o + 1]},${D[o + 2]})`; c.beginPath(); this.at(i / 40, d + 0.5, q); c.moveTo(q[0], q[1]); this.at((i + 1) / 40, d + 0.5, q); c.lineTo(q[0] + 0.5, q[1]); c.stroke(); }
    const line = (X, a, n, col, lw) => { c.strokeStyle = col; c.lineWidth = lw; c.beginPath(); for (let i = 0; i < n; i++) c.lineTo(X[a + i * 3], X[a + i * 3 + 1]); c.stroke(); };
    for (let f = 0; f < this.F; f++) line(this.fr3, f * this.FN * 3, this.FN, '#8f80b8', 3);
    if (this.pull) line(this.pull.X, 0, this.pull.n, `rgb(${this.pull.col.map(Math.round)})`, G.rh * 0.6);
  }

  // ---------- drawing ----------
  initGL(el) {
    const gl = el.getContext('webgl2', { alpha: false, antialias: true, preserveDrawingBuffer: true });
    this.gl = gl;
    if (!gl) return;
    const lib = `#version 300 es
precision highp float;precision highp int;
const float PI=3.14159265;
const vec3 L=vec3(-.46,-.58,.67);
float h1(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+1.),f.x),f.y);}
vec3 lit(vec3 col,vec3 n,float ao){float d=max(0.,(dot(n,L)+.3)/1.3);vec3 c=col*(vec3(.50,.47,.60)+vec3(.74,.71,.62)*d)*ao;return c+vec3(1.,.96,.9)*pow(1.-clamp(n.z,0.,1.),3.)*.07*ao+col*pow(max(0.,dot(n,normalize(L+vec3(0,0,1)))),14.)*.10;}
vec3 yarn(vec3 col,float along,float a,vec2 dir,vec3 base,float slope){
 float tw=sin(PI*2.*(along*1.05+a*.30)),fib=ns(vec2(along*3.+a*2.6,a*8.+along*5.3));
 vec2 side=vec2(-dir.y,dir.x);
 vec2 t=side*a*.95+dir*(slope+tw*.17);
 vec3 n=normalize(base+vec3(t,0.));
 float gr=smoothstep(-1.,-.45,tw);
 return lit(col*(.86+.26*fib),n,mix(.80,1.,gr));}
`;
    const vsP = 'uniform vec2 uR;uniform vec3 uS;vec4 pj(vec3 p){vec2 c=uR*.5;p.xy=c+(p.xy-c)*(1.+p.z*.0011);p.xy+=uS.xy+uS.z*vec2(.34,.5)*max(0.,p.z+26.);return vec4(p.x/uR.x*2.-1.,1.-p.y/uR.y*2.,-p.z*.001,1.);}';
    const prog = (v, f) => {
      const p = gl.createProgram();
      for (const [t, src] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const s = gl.createShader(t); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) console.error('loom shader', gl.getShaderInfoLog(s)); gl.attachShader(p, s); }
      ['a0', 'a1', 'a2'].forEach((n, i) => gl.bindAttribLocation(p, i, n));
      gl.linkProgram(p);
      const u = {}; for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const n = gl.getActiveUniform(p, i).name; u[n] = gl.getUniformLocation(p, n); }
      return { p, u };
    };
    const cloth = prog(lib + 'in vec3 a0;in vec3 a1;in vec2 a2;uniform vec2 uV;out vec3 n;out vec2 q;out float z;' + vsP + 'void main(){n=a1;q=vec2(a2.x,uV.x+a2.y*uV.y);z=a0.z;gl_Position=pj(a0);}', lib + `
in vec3 n;in vec2 q;in float z;out vec4 o;
uniform sampler2D uT;uniform float uNw,uAsp,uShed,uMask,uTop;uniform vec3 uLift;
void main(){
 float U=q.x*uNw,V=q.y,best=-9.,zf=0.,cov=0.;vec3 col=vec3(0);vec3 N=normalize(n);if(N.z<0.)N=-N;
 float bare=smoothstep(.12,-.12,V),fd=floor(V),fi=floor(U),aaU=fwidth(U);
 int kind=0;float A=0.,al=0.,sl=0.;vec3 cc=vec3(0);
 for(int j=-1;j<=1;j++){float d=fd+float(j);if(d<0.||d>34.)continue;
  if(d==uLift.x&&q.x>uLift.y&&q.x<uLift.z)continue;
  vec4 t=texelFetch(uT,ivec2(clamp(int(q.x*512.),0,511),int(d)),0);
  float w=cos(PI*(U-.5+d)),rv=(.40+.27*t.a)*(1.+.07*w),a=(V-d-.5)/rv;if(abs(a)>=1.)continue;
  float h=.24*w+.8*sqrt(1.-a*a);
  if(h>best){best=h;kind=1;A=a;al=U*uAsp+h1(vec2(d,3.))*9.;sl=.62*sin(PI*(U-.5+d))*(1.-.5*w);cc=t.rgb;}}
 float grow=smoothstep(uTop,uTop+.6,V)*smoothstep(0.,-.8,V);
 for(int j=-1;j<=1;j++){float i=fi+float(j);if(i<0.||i>=uNw)continue;
  float off=0.;if(bare>0.){vec4 t=texelFetch(uT,ivec2(int(i),63),0);float s=clamp((V-uTop)/(0.-uTop),0.,1.);off=(t.r*255.-128.)/100.*sin(PI*s);}
  float pr=mod(i,2.)<.5?1.:-1.,rp=mix(.15,.115,bare),b=(U-i-.5-off)/rp;
  if(abs(b)>=1.+aaU/rp)continue;float bb=min(1.,abs(b));
  float h=mix(-.62*cos(PI*(V-.5+i))+.12,pr*uShed*.01,bare)+.42*sqrt(max(0.,1.-bb*bb));
  if(h>best){best=h;kind=2;A=clamp(b,-1.,1.);al=V*1.7+i*.37;sl=0.;zf=pr*uShed*grow*5.*bare;
   cc=mix(vec3(.60,.53,.76),vec3(.47,.39,.66),bare)*(1.+.10*pr*uShed*bare);cov=mix(1.,clamp((1.-abs(b))*rp/aaU+.5,0.,1.),bare);}}
 if(kind==0)discard;
 if(kind==1)cov=1.;
 float ed=min(U,uNw-U);
 if(uMask>.5){o=vec4(vec3(cov),1.);if(cov<.4)discard;gl_FragDepth=.5;return;}
 float ao=mix(.50,1.,smoothstep(-.15,.78,best));if(kind==2)ao=mix(ao,1.,bare);
 vec3 c=kind==1?yarn(cc,al,A,vec2(1,0),N,sl):yarn(cc,al,-A,vec2(0,1),N,sl);
 col=c*ao;
 o=vec4(col,cov);gl_FragDepth=.5-(z+zf+best*1.5*(1.-bare))*.0005;}`);
    const rib = prog(lib + 'in vec4 a0;in vec4 a1;in vec4 a2;out vec4 g;out vec4 k;' + vsP + 'void main(){g=a1;k=a2;gl_Position=pj(a0.xyz);}', lib + `
in vec4 g;in vec4 k;out vec4 o;uniform float uMask;
void main(){float a=g.x;
 if(uMask>1.5){float s=1.-a*a;o=vec4(.16,.08,.30,.34*s*k.a);return;}
 if(uMask>.5){o=vec4(vec3(k.a),1.);return;}
 vec2 d=normalize(g.zw);float w=max(fwidth(a),.001);
 vec3 c=yarn(k.rgb,g.y,a,d,vec3(0,0,1),0.);
 o=vec4(c*mix(1.,.66,a*a*a*a),k.a*clamp((1.-abs(a))/w+.5,0.,1.));}`);
    const spr = prog(lib + 'in vec4 a0;in vec4 a1;in vec4 a2;out vec4 g;out vec4 k;' + vsP + 'void main(){g=a1;k=a2;gl_Position=pj(a0.xyz);}', lib + `
in vec4 g;in vec4 k;out vec4 o;uniform float uMask,uRoll;uniform vec4 uB;
void main(){vec2 p=g.xy;float r=g.w,hw=g.z,al;vec3 c;
 if(k.a<0.){
  float dx=max(0.,abs(p.x)-(hw-r));float d=length(vec2(dx,p.y))-r;al=clamp(.5-d/fwidth(p.y),0.,1.);
  float y=clamp(p.y/r,-1.,1.);float an=asin(y)*r+uRoll;
  float gr=ns(vec2(p.x*.018,an*.55))*.65+ns(vec2(p.x*.09+3.,an*1.7))*.35;
  vec3 wood=mix(vec3(.72,.50,.33),vec3(.90,.72,.53),gr);
  vec3 n=normalize(vec3(dx>0.?p.x/abs(p.x)*dx/r:0.,y,sqrt(max(.02,1.-y*y))));c=lit(wood,n,1.);
  float U=(p.x+uB.x*.5)/uB.x*uB.y;
  if(U>0.&&U<uB.y){float b=(fract(U)-.5)/.15;if(abs(b)<1.){vec3 cc=mix(vec3(.52,.44,.70),k.rgb,uB.z);c=lit(cc,normalize(vec3(b*.8,y,.6)),1.);}else c*=.86;}
 }else{
  float x=p.x/hw,e=r*(1.-pow(abs(x),2.6));float d=abs(p.y)-e;al=clamp(.5-d/fwidth(p.y),0.,1.)*step(abs(x),1.);
  float y=clamp(p.y/max(e,.5),-1.,1.);float gr=ns(vec2(p.x*.05,p.y*1.1));
  c=lit(mix(vec3(.55,.34,.22),vec3(.76,.53,.36),gr),normalize(vec3(x*.5,y*.9,.6)),1.);
  vec2 s=vec2(p.x/(hw*.5),p.y/(r*.56));float inn=pow(abs(s.x),4.)+s.y*s.y;
  if(inn<1.){float w=sin(p.x*2.1+p.y*.5);c=lit(k.rgb,normalize(vec3(w*.45,s.y*.8,.7)),.72+.28*smoothstep(-1.,0.,w));c*=.62+.38*smoothstep(1.,.6,inn);}
  al*=k.a;}
 if(uMask>.5){if(al<.5)discard;o=vec4(vec3(al),1.);return;}
 o=vec4(c,al);}`);
    const full = prog('#version 300 es\nprecision highp float;out vec2 q;void main(){vec2 p=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);q=p*.5+.5;gl_Position=vec4(p,0,1);}', lib + `
in vec2 q;out vec4 o;uniform sampler2D uT;uniform vec2 uD;uniform float uMask;
void main(){if(uMask>.5){float s=0.,w=0.;for(int i=-6;i<=6;i++){float g=exp(-float(i*i)/14.);s+=g*texture(uT,q+uD*float(i)).r;w+=g;}o=vec4(vec3(s/w),1.);return;}
 float m=texture(uT,q).r;vec3 wall=vec3(.9137,.8980,.9490);m*=smoothstep(0.,.05,q.y)*smoothstep(0.,.04,q.x);
 wall*=mix(vec3(1.),vec3(.66,.60,.79),m*.85);o=vec4(wall,1.);}`);
    const { C, R, N } = this, uv = new Float32Array(N * 2), ix = [];
    for (let i = 0; i < N; i++) { uv[i * 2] = i % C / (C - 1); uv[i * 2 + 1] = ((i / C) | 0) / (R - 1); }
    for (let r = 0; r < R - 1; r++) for (let c = 0; c < C - 1; c++) { const i = r * C + c; ix.push(i, i + 1, i + C, i + 1, i + C + 1, i + C); }
    const buf = (t, d, m) => { const b = gl.createBuffer(); gl.bindBuffer(t, b); gl.bufferData(t, d, m); return b; }, AB = gl.ARRAY_BUFFER;
    const vaC = gl.createVertexArray(); gl.bindVertexArray(vaC);
    const bp = buf(AB, N * 12, gl.DYNAMIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
    const bn = buf(AB, N * 12, gl.DYNAMIC_DRAW); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 0, 0);
    buf(AB, uv, gl.STATIC_DRAW); gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 2, gl.FLOAT, false, 0, 0);
    buf(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(ix), gl.STATIC_DRAW);
    const vaR = gl.createVertexArray(); gl.bindVertexArray(vaR);
    const br = buf(AB, 48 * 9000, gl.DYNAMIC_DRAW); for (let i = 0; i < 3; i++) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 4, gl.FLOAT, false, 48, i * 16); }
    const vaF = gl.createVertexArray();
    const tex = (f, w, h) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null); for (const [p, v] of [[gl.TEXTURE_MIN_FILTER, f], [gl.TEXTURE_MAG_FILTER, f], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, p, v); return t; };
    this.R3 = { cloth, rib, spr, full, vaC, vaR, vaF, bp, bn, br, ni: ix.length, data: new Float32Array(12 * 9000), rows: tex(gl.NEAREST, 512, 64), tex };
    this.dirty = true;
  }
  normals() {
    const { X, NR, C, R } = this;
    for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) {
      const l = (r * C + Math.max(0, c - 1)) * 3, i = (r * C + Math.min(C - 1, c + 1)) * 3, u = (Math.max(0, r - 1) * C + c) * 3, d = (Math.min(R - 1, r + 1) * C + c) * 3, o = (r * C + c) * 3;
      const ax = X[i] - X[l], ay = X[i + 1] - X[l + 1], az = (X[i + 2] - X[l + 2]) * 1.5, bx = X[d] - X[u], by = X[d + 1] - X[u + 1], bz = (X[d + 2] - X[u + 2]) * 1.5;
      const nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx, m = Math.hypot(nx, ny, nz) || 1;
      NR[o] = nx / m; NR[o + 1] = ny / m; NR[o + 2] = nz / m;
    }
  }
  // Turn a line of points into a round, twisted yarn.
  ribbon(X, o, n, half, col, alpha, tip) {
    const D = this.R3.data; let along = 0, a = null;
    for (let i = 0; i < n; i++) {
      const j = o + i * 3, p = o + Math.max(0, i - 1) * 3, q = o + Math.min(n - 1, i + 1) * 3; let dx = X[q] - X[p], dy = X[q + 1] - X[p + 1]; const m = Math.hypot(dx, dy) || 1; dx /= m; dy /= m;
      if (i) along += Math.hypot(X[j] - X[j - 3], X[j + 1] - X[j - 2]) / (half * 2);
      const hw = half * (tip ? 1 - 0.35 * i / n : 1), b = [X[j], X[j + 1], X[j + 2], dx, dy, along, hw];
      if (a) for (const [v, s] of [[a, -1], [a, 1], [b, -1], [a, 1], [b, 1], [b, -1]]) {
        if (this.nv >= 8990) return;
        D.set([v[0] - v[4] * v[6] * s, v[1] + v[3] * v[6] * s, v[2], 1, s, v[5], v[3], v[4], col[0] / 255, col[1] / 255, col[2] / 255, alpha], this.nv++ * 12);
      }
      a = b;
    }
  }
  smooth(X, n) { const out = this.sm = this.sm || new Float32Array(3 * 400); let m = 0; for (let i = 0; i < n - 1; i++) for (let s = 0; s < 3; s++) { const t = s / 3, a = Math.max(0, i - 1) * 3, b = i * 3, c = b + 3, d = Math.min(n - 1, i + 2) * 3; for (let k = 0; k < 3; k++) out[m * 3 + k] = 0.5 * (2 * X[b + k] + (X[c + k] - X[a + k]) * t + (2 * X[a + k] - 5 * X[b + k] + 4 * X[c + k] - X[d + k]) * t * t + (3 * X[b + k] - X[a + k] - 3 * X[c + k] + X[d + k]) * t * t * t); m++; } for (let k = 0; k < 3; k++) out[m * 3 + k] = X[(n - 1) * 3 + k]; return m + 1; }
  quad(x, y, z, hw, hh, ang, col, a, flip) {
    const D = this.R3.data, c = Math.cos(ang), s = Math.sin(ang), e = 3;
    for (const [i, j] of [[-1, -1], [1, -1], [-1, 1], [1, -1], [1, 1], [-1, 1]]) { const p = i * (hw + e), q = j * (hh + e); D.set([x + p * c - q * s, y + p * s + q * c, z, 1, p * flip, q, hw, hh, col[0] / 255, col[1] / 255, col[2] / 255, a], this.nv++ * 12); }
  }
  render3(w, h, k) {
    const gl = this.gl;
    if (!gl || gl.isContextLost()) return;
    const S = this.R3, G = this.geo, l = this.live, V0 = this.V0(), q = this.q0;
    this.normals(); this.nv = 0;
    for (let f = 0; f < this.F; f++) this.ribbon(this.fr3, f * this.FN * 3, this.FN, Math.min(3.1, G.bw / this.F * 0.24), [140, 122, 184], 1, true);
    const nF = this.nv;
    if (this.pull && this.pull.ua !== undefined) { const m = this.smooth(this.pull.X, this.pull.n); this.ribbon(this.sm, 0, m, G.rh * 0.34, this.pull.col, 1); }
    // Live thread, from the edge of the cloth through the open warp to the shuttle.
    let sh = null;
    if (l && l.s > 0) {
      const m = 200, B = this.lb = this.lb || new Float32Array(m * 3), land = l.land ? l.land ** 2 * (3 - 2 * l.land) : 0, Vs = -G.shed * 0.56 - 0.35, tgt = l.end ? this.seg.get(l.id) : this.seg.get('live');
      for (let i = 0; i < m; i++) {
        const f = i / (m - 1), s = f * l.s, u = l.dir > 0 ? s : 1 - s, a = s * (this.SN - 1), j = Math.min(this.SN - 2, a | 0), y = l.y[j] + (l.y[j + 1] - l.y[j]) * (a - j);
        const start = Math.min(1, f * l.s * 14), V = Vs * start * (1 - land) + (0.5 * land), to = tgt && l.end ? tgt.a + (tgt.b - tgt.a) * (l.dir > 0 ? f : 1 - f) : u;
        this.at(u + (to - u) * land, V, q);
        B[i * 3] = q[0]; B[i * 3 + 1] = q[1] + (y + Math.sin(f * Math.PI) * 5 * l.s) * (1 - land); B[i * 3 + 2] = q[2] + land * 3;
      }
      this.ribbon(B, 0, m, G.rh * 0.3, l.col, 1);
      const e = (m - 1) * 3; if (!l.end) sh = { x: B[e] + l.dir * 20, y: B[e + 1], a: Math.atan2(B[e + 1] - B[e - 8], Math.abs(B[e] - B[e - 9]) + 4) * 0.4 * l.dir, al: 1, dir: l.dir, col: l.col };
      else sh = { x: B[e] + l.dir * 20, y: G.y0 - V0 * G.rh * 0.5, a: 0, al: Math.max(0, 1 - l.land * 2.5), dir: l.dir, col: l.col };
    } else if (l) sh = { x: G.x0 - 24, y: G.y0 - V0 * G.rh * 0.5, a: 0, al: l.on, dir: 1, col: l.col };
    const nT = this.nv;
    if (sh && sh.al > 0.02) this.quad(sh.x, sh.y, 1, Math.min(27, G.rh * 2), Math.min(8, G.shed * G.rh * 0.22), sh.a, sh.col, sh.al, sh.dir);
    const topd = Math.max(0, Math.min(34, Math.floor(V0))), o = (topd * 512 + 256) * 4, D = this.tex;
    this.quad(w / 2, G.y0, 34, G.bw / 2 + Math.min(20, G.x0 - 5), Math.min(9, G.y0 - 4), 0, [D[o], D[o + 1], D[o + 2]], -1, 1);
    const nS = this.nv;
    // upload
    gl.bindBuffer(gl.ARRAY_BUFFER, S.bp); gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.X);
    gl.bindBuffer(gl.ARRAY_BUFFER, S.bn); gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.NR);
    gl.bindBuffer(gl.ARRAY_BUFFER, S.br); gl.bufferSubData(gl.ARRAY_BUFFER, 0, S.data.subarray(0, nS * 12));
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, S.rows);
    if (this.texNew || S.fresh === undefined) { gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 512, 63, gl.RGBA, gl.UNSIGNED_BYTE, this.tex); this.texNew = false; S.fresh = 1; }
    const wr = this.wr = this.wr || new Uint8Array(200 * 4); for (let i = 0; i < 200; i++) wr[i * 4] = Math.max(0, Math.min(255, 128 + this.wo[i] * 100));
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 63, 200, 1, gl.RGBA, gl.UNSIGNED_BYTE, wr);
    const scene = (mask, sx, sy, sz) => {
      const p = this.pull, set = (P) => { gl.useProgram(P.p); gl.uniform2f(P.u.uR, w, h); gl.uniform3f(P.u.uS, sx, sy, sz); gl.uniform1f(P.u.uMask, mask); };
      gl.bindVertexArray(S.vaR);
      set(S.rib); gl.drawArrays(gl.TRIANGLES, 0, nF);
      set(S.cloth); gl.bindVertexArray(S.vaC); const u = S.cloth.u;
      gl.uniform2f(u.uV, V0, G.span); gl.uniform1f(u.uNw, G.nw); gl.uniform1f(u.uAsp, G.bw / G.nw / G.rh); gl.uniform1f(u.uShed, this.shed); gl.uniform1f(u.uTop, Math.min(-0.01, V0));
      gl.uniform3f(u.uLift, p && p.ua !== undefined ? p.d : -5, p && p.ua || 0, p && p.ub || 0);
      gl.drawElements(gl.TRIANGLES, S.ni, gl.UNSIGNED_SHORT, 0);
      gl.bindVertexArray(S.vaR);
      if (nT > nF) { if (!mask) { gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE); gl.enable(gl.BLEND); gl.depthMask(false); if (p) gl.depthFunc(gl.ALWAYS); set(S.rib); gl.uniform1f(S.rib.u.uMask, 2); gl.uniform3f(S.rib.u.uS, 2, 3, 0.16); gl.drawArrays(gl.TRIANGLES, nF, nT - nF); gl.depthMask(true); gl.disable(gl.BLEND); gl.enable(gl.SAMPLE_ALPHA_TO_COVERAGE); } if (p) gl.depthFunc(gl.ALWAYS); set(S.rib); gl.drawArrays(gl.TRIANGLES, nF, nT - nF); gl.depthFunc(gl.LEQUAL); }
      set(S.spr); gl.uniform1f(S.spr.u.uRoll, this.off * G.rh); gl.uniform4f(S.spr.u.uB, G.bw, G.nw, V0 > 0 ? 1 : 0, 0); gl.drawArrays(gl.TRIANGLES, nT, nS - nT);
    };
    // Soft shadow on the wall: silhouette, small, blurred twice.
    const mw = Math.max(8, Math.round(w / 3)), mh = Math.max(8, Math.round(h / 3));
    if (S.mw !== mw || S.mh !== mh) { for (const f of S.fb || []) { gl.deleteFramebuffer(f.f); gl.deleteTexture(f.t); } S.fb = [0, 1].map(() => { const t = S.tex(gl.LINEAR, mw, mh), f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return { t, f }; }); S.mw = mw; S.mh = mh; gl.bindTexture(gl.TEXTURE_2D, S.rows); }
    gl.viewport(0, 0, mw, mh); gl.bindFramebuffer(gl.FRAMEBUFFER, S.fb[0].f); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.disable(gl.DEPTH_TEST); gl.disable(gl.BLEND); gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE);
    scene(1, 5, 8, 0.32);
    const F = S.full; gl.useProgram(F.p); gl.bindVertexArray(S.vaF); gl.uniform1f(F.u.uMask, 1);
    for (const [src, dst, x, y] of [[0, 1, 1 / mw, 0], [1, 0, 0, 1 / mh]]) { gl.bindFramebuffer(gl.FRAMEBUFFER, S.fb[dst].f); gl.bindTexture(gl.TEXTURE_2D, S.fb[src].t); gl.uniform2f(F.u.uD, x, y); gl.drawArrays(gl.TRIANGLES, 0, 3); }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, this.el.width, this.el.height); gl.clear(gl.DEPTH_BUFFER_BIT);
    gl.uniform1f(F.u.uMask, 0); gl.bindTexture(gl.TEXTURE_2D, S.fb[0].t); gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.bindTexture(gl.TEXTURE_2D, S.rows); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.enable(gl.SAMPLE_ALPHA_TO_COVERAGE);
    gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE);
    scene(0, 0, 0, 0);
    gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE);
  }
