s=open('project/Loom.orig.html').read()
def r(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a)
    s=s.replace(a,b)
r('<title>Loom</title>','<title>Loom, calmer</title>')
r("  grab() {} drag() {} drop() {} wheel(d)","""  // Press a thread and it follows your hand; let go and it settles back in.
  grab(p) {
    if (this.state.rec) return;
    this.frame(performance.now() / 1000);
    const g = this.g, d = g ? Math.floor((p.y - g.top) / g.rh) : -1;
    if (d >= 0 && d < 35 && p.x >= g.x0 && p.x <= g.x0 + g.bw) this.pulled = { d, id: this.hit2, y0: g.top + (d + 0.5) * g.rh, on: true };
  }
  drag() {}
  drop() { const q = this.pulled; if (!q) return; q.on = false; this.setState({ pin: q.id, editId: null }); }
  // Every day is a string of points: each pulls on its neighbours along the thread, and lightly on the days above and below.
  settle(n) {
    const D = 35, M = 130;
    if (!this.Y) { this.Y = new Float32Array(D * M); this.V = new Float32Array(D * M); }
    const { Y, V, g } = this, q = this.pulled, held = q && q.on && this.dn && this.dn.sum >= 8 ? q : null;
    if (!held && !this.busy) return;
    this.rest = Math.min(0.04, (this.rest || 0) + this.dt);
    let e = 0;
    for (const h = 1 / 240; this.rest >= h; this.rest -= h) {
      e = 0;
      for (let d = 0; d < D; d++) for (let i = 0; i < n; i++) {
        const o = d * M + i, y = Y[o], l = i ? Y[o - 1] : y, r = i < n - 1 ? Y[o + 1] : y, u = d ? Y[o - M] : 0, b = d < D - 1 ? Y[o + M] : 0, mine = held && held.d === d;
        V[o] += (6000 * (l + r - 2 * y) - (mine ? 34 : 130) * y + (mine ? 0 : 34 * (u + b - 2 * y)) - 7 * V[o]) * h;
      }
      for (let o = 0; o < D * M; o++) { Y[o] += V[o] * h; e = Math.max(e, Math.abs(Y[o]) + Math.abs(V[o]) * 0.05); }
      if (held) { const i = Math.max(0, Math.min(n - 1, Math.round((this.dn.x - g.x0) / g.warp - 0.5))), a = this.dn.y - held.y0, lim = Math.min(110, g.h * 0.28), o = held.d * M + i, to = lim * Math.tanh(a / lim); V[o] = 0; Y[o] += (to - Y[o]) * 0.2; }
    }
    this.busy = held || e > 0.05;
    if (!this.busy) { Y.fill(0); V.fill(0); this.pulled = null; }
  }
  wheel(d)""")
r("const warp = 7, sway","""const warp = 7;
    this.g = { x0, bw, rh, top, warp, h };
    const cells = Math.ceil(bw / warp); this.settle(cells);
    const hand = this.pulled && this.pulled.on && this.dn && this.dn.sum >= 8 ? this.pulled : null, front = this.pulled ? this.pulled.d : -1, lit = hand ? hand.id : this.lit;
    const sway""")
r("sway = (x, y) => this.px === undefined ? 0","sway = (x, y) => this.px === undefined || hand ? 0")
r("for (let d = 0; d < days; d++) {\n","for (let n = 0; n < days; n++) {\n      const d = front < 0 ? n : n === days - 1 ? front : n < front ? n : n + 1; // a pulled thread sits on top\n")
r("on = e && this.lit === e.id;","on = e && lit === e.id, o = d * 130 + Math.round(x / warp), dy = this.busy ? this.Y[o] : 0, tilt = this.busy ? Math.atan(((this.Y[o + (x + warp < bw ? 1 : 0)] || 0) - (x ? this.Y[o - 1] : dy)) / (2 * warp)) : 0;")
r("on ? 1 : this.lit !== null && e ? 0.5 : 1;","on ? 1 : lit !== null && lit !== undefined && e ? 0.5 : 1;\n        if (d === front && Math.abs(dy) > rh * 0.6) { const a = c.fillStyle; c.fillStyle = '#b9aed4'; c.fillRect(x0 + x + 3, y, 1.5, rh); c.fillStyle = a; }\n        if (d === front && c.globalAlpha < 1) { c.fillStyle = this.mix(c.fillStyle, '#e9e5f2', 0.5); c.globalAlpha = 1; }\n        if (dy) { c.save(); const mx = x0 + x + warp / 2, my = y + rh / 2; c.translate(mx, my + dy); c.rotate(tilt); c.scale(1 / Math.cos(tilt), 1); c.translate(-mx, -my); }")
r("Math.max(1, rh * 0.18)); }\n","Math.max(1, rh * 0.18)); }\n        if (dy) c.restore();\n")
r("c.globalAlpha = 1; this.hit2 = hit;","c.globalAlpha = 1; this.hit2 = hand ? hand.id : hit;\n    if (!hand && !this.busy) this.over = this.g && this.py >= top && this.py < y1 && this.px >= x0 && this.px <= x0 + bw ? 'grab' : 'default';")
# new entry: one soft beat through the top days
r("this.born = { id: e.id, t: performance.now() / 1000 };","if (this.V && !this.mq.matches) { for (let i = 0; i < 390; i++) this.V[i] += 70 - Math.floor(i / 130) * 22; this.busy = true; }")
open('project/LoomCalm.dc.html','w').write(s)
