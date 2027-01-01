s5=open('build5.py').read()
s5=s5.replace("def sketch(name,title,face,fonts,bg,fg,js,drag=False):","def sketch(name,title,face,fonts,bg,fg,js,drag=False,hour=False,extra=''):").replace("ambient3(name,title,face,fonts,bg,fg,SHARED+js)","ambient3(name,title,face,fonts,bg,fg,SHARED+js,hour,extra)")
s5=s5.replace("CSS='''","CSS='''\n.deck-sw{left:6px}\n@container (min-aspect-ratio: 9/5) and (max-height: 330px){.deck-sw{left:calc(38% + 6px)}}")
exec(s5[:s5.index("def patch(js,pairs):")])

# ---------------- Rose window ----------------
sketch('Glass.dc.html','Rose window',"'Young Serif', serif",'family=Young+Serif','#121018','#f4efe6',r'''
  T = ['#2f55e8', '#ffb414', '#e93426', '#a23bd0'];
  TAU = 6.2832;
  petal(c, a, r0, r1, half) {
    const P = (r, q) => [Math.cos(a + q) * r, Math.sin(a + q) * r], m = r0 + (r1 - r0) * 0.62;
    c.moveTo(...P(r0, 0));
    c.bezierCurveTo(...P(r0 + (r1 - r0) * 0.3, half * 1.05), ...P(m, half * 1.12), ...P(r1, 0));
    c.bezierCurveTo(...P(m, -half * 1.12), ...P(r0 + (r1 - r0) * 0.3, -half * 1.05), ...P(r0, 0));
    c.closePath();
  }
  arch(c, a, side, r0, r1, half) {
    const P = (r, q) => [Math.cos(a + q * side) * r, Math.sin(a + q * side) * r];
    c.moveTo(...P(r0, 0.008));
    c.lineTo(...P(r1, 0.008));
    c.bezierCurveTo(...P(r1 - (r1 - r0) * 0.04, half * 0.6), ...P(r1 - (r1 - r0) * 0.16, half * 0.97), ...P(r1 - (r1 - r0) * 0.34, half));
    c.lineTo(...P(r0, half * 0.9));
    c.closePath();
  }
  slots(R) {
    const L = [], T = this.TAU, up = -T / 4;
    for (let i = 0; i < 12; i++) { const a = up + i * T / 12; L.push({ a, r: R * 0.37, path: (c) => this.petal(c, a, R * 0.19, R * 0.53, 0.19) }); }
    for (let i = 0; i < 12; i++) for (const side of [-1, 1]) { const a = up + (i + 0.5) * T / 12; L.push({ a: a + side * 0.11, r: R * 0.66, path: (c) => this.arch(c, a, side, R * 0.56, R * 0.77, 0.215) }); }
    for (let i = 0; i < 24; i++) { const a = up + (i + 0.5) * T / 24; L.push({ a, r: R * 0.885, path: (c) => { const x = Math.cos(a) * R * 0.885, y = Math.sin(a) * R * 0.885; c.moveTo(x + R * 0.085, y); c.arc(x, y, R * 0.085, 0, T); } }); }
    return L;
  }
  glass(c, path, x, y, size, col, seed, lum, glow) {
    const base = lum < 1 ? this.mix('#0a0812', col, lum) : this.mix(col, '#fff6dd', Math.min(1, lum - 1));
    c.beginPath(); path(c); c.fillStyle = base; c.fill();
    c.save(); c.clip();
    for (let i = 0; i < 4; i++) { const qx = x + (this.rnd(seed, i + 2) - 0.5) * size, qy = y + (this.rnd(seed, i + 7) - 0.5) * size; c.globalAlpha = 0.12; c.fillStyle = i % 2 ? '#000000' : '#ffffff'; c.beginPath(); c.ellipse(qx, qy, size * (0.12 + this.rnd(seed, i + 11) * 0.22), size * 0.07, this.rnd(seed, i + 13) * 3, 0, 7); c.fill(); }
    const g = c.createRadialGradient(x - size * 0.12, y - size * 0.16, 0, x, y, size * 0.7); g.addColorStop(0, 'rgba(255,255,255,' + (0.3 + glow * 0.45) + ')'); g.addColorStop(0.55, 'rgba(255,255,255,' + glow * 0.12 + ')'); g.addColorStop(1, 'rgba(0,0,0,.28)');
    c.globalAlpha = 1; c.fillStyle = g; c.fillRect(x - size, y - size, size * 2, size * 2);
    c.restore();
  }
  lead(c, path, R, hot) {
    c.lineJoin = 'round'; c.beginPath(); path(c); c.strokeStyle = '#4a4458'; c.lineWidth = Math.max(2.4, R * 0.026); c.stroke();
    c.strokeStyle = hot ? '#fff7df' : '#0b0910'; c.lineWidth = Math.max(1.2, R * (hot ? 0.016 : 0.012)); c.stroke();
  }
  draw(c, w, h, t, lv) {
    const s = this.state, T = this.TAU, k = this.el.width / w;
    const list = this.sorted().slice().reverse(), litId = s.rec ? null : s.pin ?? s.hot;
    const at = list.findIndex((e) => e.id === s.pin), page = Math.floor((at >= 0 ? at : Math.max(0, list.length - (s.rec ? 0 : 1))) / 60), win = list.slice(page * 60, page * 60 + 60);
    const hm = this.clock(), day = Math.max(0, Math.sin((hm - 390) / 780 * Math.PI)), sunA = -T / 4 + (hm - 750) / 720 * 2;
    const floor = h > w * 0.95 ? 0 : 0, R = Math.max(30, Math.min(w * 0.47, (h - floor) * 0.47)), cx = w / 2, cy = h * 0.5 - floor / 2;
    c.fillStyle = this.mix('#121018', '#2a2030', day * 0.6); c.fillRect(0, 0, w, h);
    const halo = c.createRadialGradient(cx + Math.cos(sunA) * R * 0.5, cy + Math.sin(sunA) * R * 0.5, R * 0.2, cx, cy, R * 1.7); halo.addColorStop(0, day > 0.05 ? 'rgba(255,205,140,' + (0.1 + day * 0.2) + ')' : 'rgba(120,150,255,.14)'); halo.addColorStop(1, 'rgba(0,0,0,0)'); c.fillStyle = halo; c.fillRect(0, 0, w, h);
    const hits = [];
    const lumAt = (a, r) => (day > 0.05 ? 0.78 + day * 0.14 : 0.66) + 0.2 * Math.max(0, Math.cos(a - sunA)) * (r / R);
    // side lancets on wide tiles: one pane per day
    if (w > h * 1.7 && (w / 2 - R) > R * 0.55) {
      const lw = Math.min(R * 0.34, (w / 2 - R) * 0.34), lh = R * 1.9, gap = (w / 2 - R);
      [[-0.72, 0], [-0.3, 1], [0.3, 2], [0.72, 3]].forEach(([q, n]) => {
        const x = cx + Math.sign(q) * (R + gap * (Math.abs(q) > 0.5 ? 0.7 : 0.3)), top = cy - lh / 2, order = [3, 2, 1, 0][n];
        c.fillStyle = '#35303f'; c.beginPath(); c.moveTo(x - lw / 2 - 6, top + lh + 6); c.lineTo(x - lw / 2 - 6, top + lw * 0.7); c.quadraticCurveTo(x - lw / 2 - 6, top - 4, x, top - 14); c.quadraticCurveTo(x + lw / 2 + 6, top - 4, x + lw / 2 + 6, top + lw * 0.7); c.lineTo(x + lw / 2 + 6, top + lh + 6); c.fill();
        for (let j = 0; j < 7; j++) {
          const d = (n < 2 ? (1 - n) : (n - 2)) * 7 + (6 - j) + (n < 2 ? 14 : 0), es = list.filter((e) => e.d === d), ph = lh / 7, y = top + j * ph;
          const path = (p) => { if (j === 0) { p.moveTo(x - lw / 2, y + ph); p.lineTo(x - lw / 2, y + ph * 0.8); p.quadraticCurveTo(x - lw / 2, y + 6, x, y); p.quadraticCurveTo(x + lw / 2, y + 6, x + lw / 2, y + ph * 0.8); p.lineTo(x + lw / 2, y + ph); p.closePath(); } else p.rect(x - lw / 2, y, lw, ph); };
          const main = es.length ? es.reduce((a, b) => (b.secs || 0) > (a.secs || 0) ? b : a) : null, on = !!es.find((e) => e.id === litId);
          this.glass(c, path, x, y + ph / 2, Math.max(lw, ph), main ? this.tone(main.m) : '#5a6c8c', d + 200, main ? lumAt(Math.atan2(y - cy, x - cx), R) + (on ? 0.4 : 0) : 0.3, on ? 1 : 0.2);
          this.lead(c, path, R, on);
          if (main) hits.push([path, main.id, 0, 0]);
        }
      });
    }
    c.save(); c.translate(cx, cy);
    // stone
    const stone = c.createRadialGradient(-R * 0.3, -R * 0.4, R * 0.1, 0, 0, R * 1.1); stone.addColorStop(0, '#4d4759'); stone.addColorStop(1, '#2b2735');
    c.fillStyle = 'rgba(0,0,0,.35)'; c.beginPath(); c.arc(R * 0.02, R * 0.035, R * 1.03, 0, T); c.fill();
    c.fillStyle = stone; c.beginPath(); c.arc(0, 0, R * 1.035, 0, T); c.fill();
    c.strokeStyle = '#6a6378'; c.lineWidth = Math.max(1, R * 0.008); c.beginPath(); c.arc(0, 0, R * 1.02, 0, T); c.stroke(); c.beginPath(); c.arc(0, 0, R * 0.79, 0, T); c.stroke(); c.beginPath(); c.arc(0, 0, R * 0.545, 0, T); c.stroke();
    // small fixed panes between the tracery
    for (let i = 0; i < 12; i++) { const a = -T / 4 + (i + 0.5) * T / 12, x = Math.cos(a) * R * 0.45, y = Math.sin(a) * R * 0.45; const p = (q) => { q.moveTo(x + R * 0.048, y); q.arc(x, y, R * 0.048, 0, T); }; this.glass(c, p, x, y, R * 0.12, '#1f8f86', i + 90, lumAt(a, R * 0.45), 0.2); this.lead(c, p, R, false); }
    const slots = this.slots(R), newSlot = s.rec ? list.length % 60 : -1;
    slots.forEach((q, i) => {
      const e = i === newSlot ? null : win[i], x = Math.cos(q.a) * q.r, y = Math.sin(q.a) * q.r, size = R * (i < 12 ? 0.3 : i < 36 ? 0.22 : 0.17), on = e && e.id === litId;
      const g = e ? (this.gl || (this.gl = {}))[e.id] = this.to((this.gl || {})[e.id] ?? 0, on ? 1 : 0, 0.14) : 0;
      if (e) this.glass(c, q.path, x, y, size, this.tone(e.m), e.id, lumAt(q.a, q.r) + g * 0.35 - (litId !== null && !on ? 0.14 : 0), 0.15 + g * 0.85);
      else this.glass(c, q.path, x, y, size, '#8e9fc4', i + 300, 0.42 + 0.06 * Math.sin(t * 0.4 + i), 0.12);
      if (i === newSlot) {
        const col = this.tone(this.now()), fill = this.mq.matches ? 1 : Math.min(1, 0.15 + this.live / 8);
        c.save(); c.beginPath(); q.path(c); c.clip(); const gg = c.createRadialGradient(x, y, 0, x, y, size * fill * (1 + lv * 0.4)); gg.addColorStop(0, '#fff4cf'); gg.addColorStop(0.45, col); gg.addColorStop(1, 'rgba(0,0,0,0)'); c.fillStyle = gg; c.fillRect(x - size, y - size, size * 2, size * 2); c.restore();
      }
      this.lead(c, q.path, R, !!on);
      if (e) hits.push([q.path, e.id, cx, cy]);
      if (i === newSlot || (e && g > 0.05)) { const col = i === newSlot ? this.tone(this.now()) : this.tone(e.m), al = i === newSlot ? 0.35 + lv * 0.45 : g * 0.5; c.globalCompositeOperation = 'lighter'; const gg = c.createRadialGradient(x, y, 0, x, y, size * 1.5); gg.addColorStop(0, col); gg.addColorStop(1, 'rgba(0,0,0,0)'); c.globalAlpha = al; c.fillStyle = gg; c.fillRect(x - size * 1.5, y - size * 1.5, size * 3, size * 3); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; this.beam = { x: x + cx, y: y + cy, col, al }; }
    });
    // heart
    const hb = R * 0.165, turn = s.rec ? this.live * 0.5 : t * 0.02, col = s.rec ? this.tone(this.now()) : '#ffe7ad';
    const heart = (p) => { p.moveTo(hb, 0); p.arc(0, 0, hb, 0, T); };
    this.glass(c, heart, 0, 0, hb * 2, '#1c2f7a', 7, 0.9, 0.2);
    for (let i = 0; i < 6; i++) { const a = turn + i * T / 6, lobe = (p) => this.petal(p, a, hb * 0.18, hb * (0.95 + (s.rec ? lv * 0.25 : 0)), 0.42); this.glass(c, lobe, Math.cos(a) * hb * 0.55, Math.sin(a) * hb * 0.55, hb, col, i + 60, 1 + (s.rec ? lv * 0.4 : 0), 0.6); this.lead(c, lobe, R * 0.7, false); }
    this.lead(c, heart, R, false);
    c.restore();
    // a shaft of coloured light falls from the pane being read or filled
    if (this.beam && (litId !== null || s.rec)) { const b = this.beam, gg = c.createLinearGradient(b.x, b.y, b.x - Math.cos(sunA) * R * 0.8, h); gg.addColorStop(0, b.col); gg.addColorStop(1, 'rgba(0,0,0,0)'); c.globalCompositeOperation = 'lighter'; c.globalAlpha = b.al * 0.45; c.fillStyle = gg; c.beginPath(); c.moveTo(b.x - R * 0.06, b.y); c.lineTo(b.x + R * 0.06, b.y); c.lineTo(b.x - Math.cos(sunA) * R * 0.8 + R * 0.26, h); c.lineTo(b.x - Math.cos(sunA) * R * 0.8 - R * 0.26, h); c.fill(); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; }
    // dust in the light
    if (!this.mq.matches) for (let i = 0; i < 26; i++) { const q = (this.rnd(i, 41) + t * 0.012 * (0.4 + this.rnd(i, 42))) % 1; c.globalAlpha = 0.35 * Math.sin(q * Math.PI) * (0.3 + day * 0.7); c.fillStyle = '#ffe9c2'; c.beginPath(); c.arc(this.rnd(i, 43) * w + Math.sin(t * 0.4 + i) * 10, q * h, 1 + this.rnd(i, 44), 0, T); c.fill(); }
    c.globalAlpha = 1;
    if (this.px !== undefined && !s.rec) for (const [path, id, ox, oy] of hits) { c.save(); c.setTransform(k, 0, 0, k, ox * k, oy * k); c.beginPath(); path(c); if (c.isPointInPath(this.px * k, this.py * k)) this.hit2 = id; c.restore(); }
  }''',hour=True)

# ---------------- Little street ----------------
sketch('Street.dc.html','Little street',"'Young Serif', serif",'family=Young+Serif','#1b2440','#fff3df',r'''
  T = ['#b9c8ff', '#ffd86b', '#ff9d52', '#ff8fc0'];
  WALL = ['#b5564b', '#3f7a73', '#c98a3c', '#5a679e', '#8f5a7d', '#5b8a58', '#a8724f', '#4f7f9c'];
  lay(k) {
    let x = 0; const L = [];
    for (let d = 0; d < 35; d++) { const wd = (76 + Math.floor(this.rnd(d, 61) * 3) * 12) * k; L.push({ d, x: x + wd, wd }); x += wd + (d % 4 === 3 ? 34 : 7) * k; }
    return { L, total: x };
  }
  sky(m) {
    const K = [[0, '#0e1533', '#26335e'], [330, '#1a2350', '#4a4a7c'], [420, '#6e79b8', '#ffc3a0'], [540, '#8fc4ee', '#e9f4fb'], [900, '#7fbbea', '#dcedf8'], [1020, '#6f8fd0', '#ffd2a1'], [1090, '#4d4c8f', '#ff9474'], [1170, '#242a5e', '#8a5c8e'], [1260, '#121a3d', '#35406e'], [1440, '#0e1533', '#26335e']];
    const i = Math.max(1, K.findIndex((q) => q[0] >= m)), a = K[i - 1], b = K[i], q = (m - a[0]) / (b[0] - a[0]);
    return [this.mix(a[1], b[1], q), this.mix(a[2], b[2], q)];
  }
  drag(p, dx) { if (this.dn.sum >= 8) { this.off = (this.off || 0) + dx; this.vel = (this.vel || 0) * 0.5 + dx * 0.5; if (this.state.pin !== null) this.setState({ pin: null, editId: null }); } }
  wheel(d) { this.off = (this.off || 0) + d; }
  draw(c, w, h, t, lv) {
    const s = this.state, hm = this.hm = this.hm === undefined ? this.clock() : this.to(this.hm, this.clock(), 0.12), T = 6.2832;
    const [top, low] = this.sky(hm), night = hm < 390 || hm > 1140 ? 1 : hm < 480 ? (480 - hm) / 90 : hm > 1050 ? (hm - 1050) / 90 : 0;
    const k = Math.max(0.42, Math.min(1.6, h / 330, w / 300)), ground = h - 30 * k;
    const g = c.createLinearGradient(0, 0, 0, ground); g.addColorStop(0, top); g.addColorStop(1, low); c.fillStyle = g; c.fillRect(0, 0, w, h);
    if (night > 0) for (let i = 0; i < 60; i++) { c.globalAlpha = night * (0.25 + 0.55 * Math.abs(Math.sin(t * 0.6 + i))); c.fillStyle = '#fff'; c.fillRect(this.rnd(i, 1) * w, this.rnd(i, 2) * h * 0.55, 1.6, 1.6); }
    c.globalAlpha = 1;
    const day = hm > 360 && hm < 1140, q = day ? (hm - 360) / 780 : ((hm + 300) % 1440) / 660, sx = w * (0.1 + 0.8 * q), sy = h * 0.46 - Math.sin(q * Math.PI) * h * 0.34, sr = 19 * k;
    const gl = c.createRadialGradient(sx, sy, sr * 0.6, sx, sy, sr * 4.5); gl.addColorStop(0, day ? 'rgba(255,232,160,.55)' : 'rgba(220,230,255,.3)'); gl.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = gl; c.fillRect(sx - sr * 5, sy - sr * 5, sr * 10, sr * 10);
    c.fillStyle = day ? '#fff0b4' : '#f3f1e2'; c.beginPath(); c.arc(sx, sy, sr, 0, T); c.fill(); if (!day) { c.fillStyle = 'rgba(150,160,190,.28)'; [[-0.3, -0.2, 0.22], [0.35, 0.1, 0.15], [-0.05, 0.45, 0.12]].forEach(([a, b, r]) => { c.beginPath(); c.arc(sx + a * sr, sy + b * sr, r * sr, 0, T); c.fill(); }); }
    for (let i = 0; i < 4; i++) { const x = ((this.rnd(i, 51) * w + t * (3 + i)) % (w + 240)) - 120, y = h * (0.08 + this.rnd(i, 52) * 0.3); c.fillStyle = night > 0.5 ? 'rgba(120,135,190,.2)' : 'rgba(255,255,255,.55)'; c.beginPath(); c.ellipse(x, y, 52 * k, 9 * k, 0, 0, T); c.ellipse(x - 16 * k, y - 7 * k, 22 * k, 13 * k, 0, 0, T); c.ellipse(x + 14 * k, y - 5 * k, 26 * k, 11 * k, 0, 0, T); c.fill(); }
    const { L, total } = this.lay(k), far = Math.max(0, total + 40 - w);
    const pin = s.entries.find((e) => e.id === s.pin);
    if (pin && this.seen !== pin.id) { const hz = L[pin.d]; this.off = hz.x - hz.wd / 2 + 20 - w / 2; this.vel = 0; }
    this.seen = pin ? pin.id : null;
    if (s.rec) this.off = 0;
    if (!this.dn && Math.abs(this.vel || 0) > 0.2) { this.off += this.vel; this.vel *= 0.93; }
    this.off = Math.max(0, Math.min(far, this.off || 0));
    this.pan = this.to(this.pan || 0, this.off, this.dn ? 0.6 : 0.1);
    // hills with a distant village, then snowy pines
    const hill = (col, base, amp, par, wave, seed) => { c.fillStyle = col; c.beginPath(); c.moveTo(0, h); for (let x = 0; x <= w + 10; x += 10) { const u = (x - this.pan * par) / (wave * k); c.lineTo(x, ground - base * k - (Math.sin(u + seed) + Math.sin(u * 0.47 + seed * 3) * 0.6) * amp * k); } c.lineTo(w, h); c.fill(); };
    hill(this.mix(low, '#2b3566', 0.34), 108, 17, 0.12, 80, 1);
    for (let i = -1; i < w / (46 * k) + 2; i++) { const par = this.pan * 0.2, step = 46 * k, n = i - Math.floor(par / step), x = i * step + (par % step) + this.rnd(n, 71) * 18 * k, y = ground - (74 + this.rnd(n, 72) * 16) * k, hw = (13 + this.rnd(n, 73) * 10) * k; c.fillStyle = this.mix(low, '#1c2450', 0.55); c.fillRect(x, y, hw, 22 * k); c.beginPath(); c.moveTo(x - 2, y); c.lineTo(x + hw / 2, y - 11 * k); c.lineTo(x + hw + 2, y); c.fill(); if (this.rnd(n, 74) > 0.45) { c.fillStyle = 'rgba(255,214,120,' + (0.3 + night * 0.6) + ')'; c.fillRect(x + hw * 0.35, y + 5 * k, 3.4 * k, 4.6 * k); } }
    hill(this.mix(this.mix(low, '#dfe8ff', 0.45), '#3b4a7c', 0.2 + night * 0.4), 56, 9, 0.3, 120, 4);
    const pine = (x, y, s2, col) => { c.fillStyle = col; for (let j = 0; j < 3; j++) { c.beginPath(); c.moveTo(x, y - s2 * (1 - j * 0.22) - s2 * 0.3); c.lineTo(x - s2 * (0.24 + j * 0.1), y - s2 * (0.55 - j * 0.24)); c.lineTo(x + s2 * (0.24 + j * 0.1), y - s2 * (0.55 - j * 0.24)); c.fill(); } };
    for (let i = -1; i < w / (64 * k) + 2; i++) { const par = this.pan * 0.5, step = 64 * k, n = i - Math.floor(par / step), x = i * step + (par % step) + this.rnd(n, 81) * 30 * k; pine(x, ground - 2, (44 + this.rnd(n, 82) * 46) * k, this.mix(low, '#16392f', 0.72)); }
    let hit = null;
    const sn = this.mix('#f4f8ff', top, 0.12 + night * 0.34), trim = this.mix('#fff6e6', '#8890b8', night * 0.45), fs = Math.max(9, 11.5 * k);
    L.forEach(({ d, x: rx, wd }) => {
      const x = w - 20 * k - rx + this.pan; if (x > w + 20 || x + wd < -20) return;
      const es = s.entries.filter((e) => e.d === d).sort((a, b) => a.m - b.m), extraW = s.rec && d === 0 ? 1 : 0, rows = Math.max(2, Math.ceil((es.length + extraW) / 2)), ht = (40 + rows * 38 + this.rnd(d, 62) * 18) * k, y = ground - ht, col = this.mix(this.WALL[(d * 3 + 2) % 8], '#141a36', night * 0.42), style = (d * 7 + 1) % 4;
      const wall = c.createLinearGradient(x, 0, x + wd, 0); wall.addColorStop(0, this.mix(col, '#ffffff', 0.1)); wall.addColorStop(1, this.mix(col, '#000000', 0.16)); c.fillStyle = wall; c.fillRect(x, y, wd, ht);
      c.strokeStyle = 'rgba(0,0,0,.13)'; c.lineWidth = 1; for (let yy = y + 8 * k; yy < ground - 4; yy += 8 * k) { c.beginPath(); c.moveTo(x, yy); c.lineTo(x + wd, yy); c.stroke(); }
      const chx = x + wd * (style % 2 ? 0.2 : 0.7), rh = (style === 1 ? 26 : 34) * k;
      c.fillStyle = this.mix(col, '#000000', 0.35); c.fillRect(chx, y - rh - 2 * k, 10 * k, rh); c.fillStyle = sn; c.fillRect(chx - 2 * k, y - rh - 5 * k, 14 * k, 4 * k);
      const roof = this.mix(col, '#10142c', 0.55), shape = (pts) => { c.beginPath(); pts.forEach((p, i) => i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1])); c.closePath(); };
      if (style === 0) { shape([[x - 5 * k, y], [x + wd / 2, y - 36 * k], [x + wd + 5 * k, y]]); c.fillStyle = roof; c.fill(); c.strokeStyle = sn; c.lineWidth = 7 * k; c.lineCap = 'round'; c.lineJoin = 'round'; c.beginPath(); c.moveTo(x - 4 * k, y - 2 * k); c.lineTo(x + wd / 2, y - 37 * k); c.lineTo(x + wd + 4 * k, y - 2 * k); c.stroke(); c.fillStyle = trim; c.beginPath(); c.arc(x + wd / 2, y - 14 * k, 6.5 * k, 0, T); c.fill(); c.fillStyle = night > 0.4 ? '#ffd98a' : '#40507e'; c.beginPath(); c.arc(x + wd / 2, y - 14 * k, 4.5 * k, 0, T); c.fill(); }
      else if (style === 1) { shape([[x - 4 * k, y], [x + 8 * k, y - 26 * k], [x + wd - 8 * k, y - 26 * k], [x + wd + 4 * k, y]]); c.fillStyle = roof; c.fill(); c.fillStyle = sn; c.beginPath(); c.roundRect(x + 6 * k, y - 31 * k, wd - 12 * k, 8 * k, 4 * k); c.fill(); c.fillStyle = col; c.fillRect(x + wd / 2 - 9 * k, y - 19 * k, 18 * k, 16 * k); c.fillStyle = sn; shape([[x + wd / 2 - 13 * k, y - 18 * k], [x + wd / 2, y - 29 * k], [x + wd / 2 + 13 * k, y - 18 * k]]); c.fill(); c.fillStyle = night > 0.4 ? '#ffd98a' : '#40507e'; c.fillRect(x + wd / 2 - 4 * k, y - 16 * k, 8 * k, 10 * k); }
      else if (style === 2) { const st = wd / 8; c.fillStyle = col; const pts = [[x, y]]; for (let j = 1; j <= 3; j++) pts.push([x + st * (j - 1), y - 11 * k * j], [x + st * j, y - 11 * k * j]); pts.push([x + wd - st * 3, y - 33 * k]); for (let j = 3; j >= 1; j--) pts.push([x + wd - st * j, y - 11 * k * j], [x + wd - st * (j - 1), y - 11 * k * j]); pts.push([x + wd, y]); shape(pts); c.fill(); c.fillStyle = sn; for (let j = 1; j <= 3; j++) { c.fillRect(x + st * (j - 1) - 2, y - 11 * k * j - 3 * k, st + 4, 4.5 * k); c.fillRect(x + wd - st * j - 2, y - 11 * k * j - 3 * k, st + 4, 4.5 * k); } c.fillRect(x + st * 3, y - 36 * k, wd - st * 6, 4.5 * k); }
      else { c.fillStyle = roof; c.beginPath(); c.moveTo(x - 4 * k, y); c.quadraticCurveTo(x + wd * 0.06, y - 40 * k, x + wd / 2, y - 40 * k); c.quadraticCurveTo(x + wd * 0.94, y - 40 * k, x + wd + 4 * k, y); c.fill(); c.strokeStyle = sn; c.lineWidth = 7 * k; c.lineCap = 'round'; c.beginPath(); c.moveTo(x + wd * 0.14, y - 26 * k); c.quadraticCurveTo(x + wd / 2, y - 50 * k, x + wd * 0.86, y - 26 * k); c.stroke(); }
      c.fillStyle = trim; c.fillRect(x - 2 * k, y - 2 * k, wd + 4 * k, 4 * k);
      for (let i = 0; i < rows * 2; i++) {
        const ww = 19 * k, wh = 25 * k, wx = x + wd / 2 + (i % 2 ? 7 * k : -7 * k - ww), wy = y + 10 * k + Math.floor(i / 2) * 38 * k, e = es[i], live = extraW && i === es.length, on = e && (s.pin === e.id || (s.hot === e.id && !s.rec));
        const gw = e ? (this.gw || (this.gw = {}))[e.id] = this.to((this.gw || {})[e.id] ?? 0, on ? 1 : 0, 0.16) : 0;
        c.fillStyle = trim; c.beginPath(); c.roundRect(wx - 2.5 * k, wy - 2.5 * k, ww + 5 * k, wh + 5 * k, [12 * k, 12 * k, 2, 2]); c.fill();
        const pane = () => { c.beginPath(); c.roundRect(wx, wy, ww, wh, [9.5 * k, 9.5 * k, 1, 1]); };
        if (e || live) {
          const tone = live ? this.tone(this.now()) : this.tone(e.m), flick = live ? 0.45 + lv * 0.55 : 0.92 + 0.08 * Math.sin(t * 2.3 + e.id);
          const a = c.createRadialGradient(wx + ww / 2, wy + wh * 0.6, 0, wx + ww / 2, wy + wh * 0.6, (30 + gw * 16 + (live ? lv * 30 : 0)) * k); a.addColorStop(0, tone); a.addColorStop(1, 'rgba(0,0,0,0)'); c.globalAlpha = (0.16 + night * 0.3 + gw * 0.3) * flick; c.fillStyle = a; c.fillRect(wx - 30 * k, wy - 30 * k, ww + 60 * k, wh + 60 * k); c.globalAlpha = 1;
          pane(); c.fillStyle = this.mix(tone, '#fff3cf', 0.45 * flick + gw * 0.35); c.fill(); c.save(); c.clip();
          c.fillStyle = tone; const open = 0.34 - gw * 0.2; c.beginPath(); c.moveTo(wx, wy); c.lineTo(wx + ww * open * 1.5, wy); c.quadraticCurveTo(wx + ww * open * 0.3, wy + wh * 0.5, wx + ww * open, wy + wh); c.lineTo(wx, wy + wh); c.fill(); c.beginPath(); c.moveTo(wx + ww, wy); c.lineTo(wx + ww - ww * open * 1.5, wy); c.quadraticCurveTo(wx + ww - ww * open * 0.3, wy + wh * 0.5, wx + ww - ww * open, wy + wh); c.lineTo(wx + ww, wy + wh); c.fill();
          if (live || (e && this.rnd(e.id, 90) > 0.7)) { c.fillStyle = 'rgba(40,22,30,.72)'; const bx = wx + ww * 0.5, by = wy + wh * 0.62 - (live ? lv * 2 * k : 0); c.beginPath(); c.arc(bx, by, 3.8 * k, 0, T); c.ellipse(bx, by + 10 * k, 6.5 * k, 8 * k, 0, 0, T); c.fill(); }
          c.restore();
        } else { pane(); const a = c.createLinearGradient(wx, wy, wx + ww, wy + wh); a.addColorStop(0, this.mix(low, '#26315c', 0.45)); a.addColorStop(1, '#1b2346'); c.fillStyle = a; c.fill(); }
        c.strokeStyle = trim; c.lineWidth = Math.max(1, 1.4 * k); c.beginPath(); c.moveTo(wx + ww / 2, wy); c.lineTo(wx + ww / 2, wy + wh); c.moveTo(wx, wy + wh * 0.46); c.lineTo(wx + ww, wy + wh * 0.46); c.stroke();
        c.fillStyle = sn; c.beginPath(); c.roundRect(wx - 4 * k, wy + wh + 1.5 * k, ww + 8 * k, 4.5 * k, 2.5 * k); c.fill();
        if (e && this.px >= wx - 5 && this.px < wx + ww + 5 && this.py >= wy - 5 && this.py < wy + wh + 7) hit = e.id;
      }
      const dw = 17 * k, dx = x + wd / 2 - dw / 2; c.fillStyle = trim; c.beginPath(); c.roundRect(dx - 2 * k, ground - 28 * k, dw + 4 * k, 28 * k, [11 * k, 11 * k, 0, 0]); c.fill(); c.fillStyle = this.mix(this.WALL[(d * 5 + 3) % 8], '#10142c', 0.35 + night * 0.25); c.beginPath(); c.roundRect(dx, ground - 26 * k, dw, 26 * k, [8.5 * k, 8.5 * k, 0, 0]); c.fill(); c.strokeStyle = '#2f7d4a'; c.lineWidth = 3 * k; c.beginPath(); c.arc(x + wd / 2, ground - 17 * k, 4.2 * k, 0, T); c.stroke(); c.fillStyle = '#e4453a'; c.beginPath(); c.arc(x + wd / 2, ground - 12.8 * k, 1.6 * k, 0, T); c.fill();
      if (es.length && this.px >= x && this.px < x + wd && this.py > y - 36 * k && this.py < ground && hit === null) hit = es[es.length - 1].id;
      if (d === 0 || es.some((e) => e.id === s.pin)) for (let p = 0; p < (extraW ? 8 : 3); p++) { const q = (t * (extraW ? 0.42 : 0.14) + p / (extraW ? 8 : 3)) % 1; c.fillStyle = 'rgba(235,240,255,' + (1 - q) * 0.5 + ')'; c.beginPath(); c.arc(chx + 5 * k + Math.sin(q * 6 + p) * 6 * k - q * 26 * k, y - rh - 8 * k - q * 68 * k, (3.5 + q * 9 + (extraW ? lv * 4 : 0)) * k, 0, T); c.fill(); }
      if ((d * 7 + 3) % 9 === 4) { const cxp = x + wd * 0.72, cyp = y - 3 * k; c.fillStyle = '#171a2c'; c.beginPath(); c.ellipse(cxp, cyp - 6 * k, 8 * k, 6 * k, 0, 0, T); c.arc(cxp - 6 * k, cyp - 13 * k, 4.6 * k, 0, T); c.fill(); shape([[cxp - 10.5 * k, cyp - 14 * k], [cxp - 9.5 * k, cyp - 21 * k], [cxp - 6 * k, cyp - 17 * k]]); c.fill(); shape([[cxp - 6 * k, cyp - 17 * k], [cxp - 2.5 * k, cyp - 21 * k], [cxp - 1.5 * k, cyp - 14 * k]]); c.fill(); c.strokeStyle = '#171a2c'; c.lineWidth = 2.6 * k; c.beginPath(); c.moveTo(cxp + 7 * k, cyp - 4 * k); c.quadraticCurveTo(cxp + 17 * k, cyp - 5 * k, cxp + 15 * k + Math.sin(t * 1.4) * 4 * k, cyp - 16 * k); c.stroke(); }
      c.textAlign = 'center'; c.textBaseline = 'middle'; c.font = '600 ' + fs + 'px Figtree, sans-serif'; c.__lab = 1;
      (this.labels || (this.labels = [])).push([d === 0 ? 'Today' : this.date(d, { weekday: 'short', day: 'numeric' }), x + wd / 2]);
      if (d % 4 === 3) this.lamps.push(x - 17 * k);
    });
    // snowy street
    const sg = c.createLinearGradient(0, ground, 0, h); sg.addColorStop(0, sn); sg.addColorStop(1, this.mix(sn, '#4a5890', 0.45)); c.fillStyle = sg; c.fillRect(0, ground, w, h - ground);
    this.lamps.forEach((x) => { const y = ground - 66 * k; if (night > 0.05) { const a = c.createRadialGradient(x, y, 0, x, y, 52 * k); a.addColorStop(0, 'rgba(255,214,130,' + night * 0.55 + ')'); a.addColorStop(1, 'rgba(255,214,130,0)'); c.fillStyle = a; c.fillRect(x - 52 * k, y - 52 * k, 104 * k, 104 * k); c.fillStyle = 'rgba(255,214,130,' + night * 0.35 + ')'; c.beginPath(); c.ellipse(x, ground + 4 * k, 34 * k, 6 * k, 0, 0, T); c.fill(); } c.strokeStyle = '#1a1f38'; c.lineWidth = 3.4 * k; c.beginPath(); c.moveTo(x, ground + 2); c.lineTo(x, y + 6 * k); c.stroke(); c.fillStyle = night > 0.2 ? '#ffe2a0' : '#7286b4'; c.beginPath(); c.roundRect(x - 6 * k, y - 7 * k, 12 * k, 14 * k, 3 * k); c.fill(); c.fillStyle = '#1a1f38'; c.fillRect(x - 8 * k, y - 11 * k, 16 * k, 4 * k); });
    this.lamps = [];
    // someone out walking with a lantern
    { const x = w + 40 - ((t * 11) % (w + 90)), y = ground + 9 * k, step = Math.sin(t * 6) * 3 * k; c.strokeStyle = '#1c2038'; c.lineWidth = 3 * k; c.lineCap = 'round'; c.beginPath(); c.moveTo(x, y - 9 * k); c.lineTo(x - step, y); c.moveTo(x, y - 9 * k); c.lineTo(x + step, y); c.stroke(); c.fillStyle = '#c0473c'; c.beginPath(); c.roundRect(x - 5 * k, y - 23 * k, 10 * k, 16 * k, 4 * k); c.fill(); c.fillStyle = '#f0c8a4'; c.beginPath(); c.arc(x, y - 27 * k, 4.4 * k, 0, T); c.fill(); c.fillStyle = '#1c2038'; c.beginPath(); c.arc(x, y - 29 * k, 4.6 * k, 3.14, T); c.fill(); const lx = x - 9 * k, ly = y - 11 * k; const a = c.createRadialGradient(lx, ly, 0, lx, ly, 18 * k); a.addColorStop(0, 'rgba(255,214,130,' + (0.25 + night * 0.5) + ')'); a.addColorStop(1, 'rgba(255,214,130,0)'); c.fillStyle = a; c.fillRect(lx - 18 * k, ly - 18 * k, 36 * k, 36 * k); c.fillStyle = '#ffdf8e'; c.fillRect(lx - 2.5 * k, ly - 3 * k, 5 * k, 6 * k); }
    c.font = '600 ' + fs + 'px Figtree, sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillStyle = night > 0.4 ? '#f6f2ff' : '#26305a'; (this.labels || []).forEach(([tx, x]) => c.fillText(tx, x, h - 12 * k)); this.labels = [];
    for (let i = 0; i < 70; i++) { const sp = 9 + this.rnd(i, 91) * 16, y = (this.rnd(i, 92) * h + (this.mq.matches ? 0 : t * sp)) % h, x = (this.rnd(i, 93) * w + Math.sin(t * 0.6 + i) * 12 + this.pan * 0.6) % w; c.globalAlpha = 0.35 + this.rnd(i, 94) * 0.45; c.fillStyle = '#fff'; c.beginPath(); c.arc(x, y, (0.8 + this.rnd(i, 95) * 1.5) * Math.max(0.7, k), 0, T); c.fill(); }
    c.globalAlpha = 1; this.hit2 = hit; this.over = far > 0 ? 'grab' : null;
  }
  lamps = [];''',hour=True)

# ---------------- Tape deck ----------------
SW='''<div role="group" aria-label="Deck colour" class="deck-sw" style="position: absolute; top: 2px; display: flex"><sc-for list="{{ sw }}" as="x" hint-placeholder-count="5"><button onClick="{{ x.pick }}" aria-label="{{ x.name }}" aria-pressed="{{ x.on }}" style="width: 30px; height: 44px; padding: 0; border: 0; background: transparent; display: grid; place-items: center; cursor: pointer"><span style="display: block; width: 18px; height: 18px; border-radius: 50%; background: {{ x.g }}; box-shadow: 0 0 0 1px #00000055, 0 0 0 3px {{ x.ring }}"></span></button></sc-for></div>'''
sketch('Reels.dc.html','Tape deck',"'Familjen Grotesk', sans-serif",'family=Familjen+Grotesk:wght@500;700','{{ ground }}','{{ ink }}',r'''
  PAL = [
    { name: 'Silver', g: '#d7d9dc', i: '#17181b', plate: '#c9ccd1', reel: '#f4f5f6', hub: '#c3c6cb', tape: '#4a3528', acc: '#f0531c' },
    { name: 'Field orange', g: '#f26a21', i: '#1c0d04', plate: '#e05a14', reel: '#f6efe6', hub: '#d9cfc2', tape: '#3a241a', acc: '#17181b' },
    { name: 'Graphite', g: '#1d1f24', i: '#eef0f4', plate: '#292c33', reel: '#b9bec8', hub: '#868c98', tape: '#6b4a36', acc: '#ff6a3d' },
    { name: 'Sage', g: '#b9c9b4', i: '#16241a', plate: '#a9bba4', reel: '#f2f4ea', hub: '#cdd5c4', tape: '#47372a', acc: '#d8432b' },
    { name: 'Cream', g: '#efe6d2', i: '#241c12', plate: '#e3d8bf', reel: '#8d3b2e', hub: '#6f2d23', tape: '#2b2018', acc: '#1f6f8b' }];
  extra() {
    const s = this.state, p = this.PAL[s.pal], e = this.shown(), n = s.entries.filter((x) => x.d === 0).length, len = e ? e.text.length : 0;
    const o = { ground: p.g, ink: p.i, fs: len > 140 ? '14px' : len > 60 ? '16px' : '20px', sw: this.PAL.map((x, i) => ({ name: x.name, g: x.g, on: i === s.pal, ring: i === s.pal ? p.i : 'transparent', pick: () => this.setState({ pal: i }) })) };
    if (!e) { o.reading = true; o.capText = s.rec ? 'Listening' : n + ' entries today'; }
    return o;
  }
  wheel(d) { this.pos += d; this.seen = this.state.pin; this.aim = undefined; }
  draw(c, w, h, t, lv) {
    const s = this.state, P = this.PAL[s.pal], T = 6.2832, col = (m) => s.pal === 1 ? (m < 300 || m >= 1290 ? '#8fb4ff' : m < 720 ? '#ffd23c' : m < 1050 ? '#ffffff' : '#7ff0c0') : (m < 300 || m >= 1290 ? '#5c7cff' : m < 720 ? '#f2b200' : m < 1050 ? '#f0531c' : '#1fa87e');
    c.fillStyle = P.g; c.fillRect(0, 0, w, h);
    const list = this.sorted().slice().reverse(), px = Math.max(5, Math.min(9, w / 80)), L = []; let x = 0;
    list.forEach((e) => { const n = Math.max(14, (e.secs || 6) * px); L.push([x, n, e]); x += n + 10; });
    const end = x;
    if (this.pos === undefined) this.pos = end - 90;
    if (s.pin === null || this.held || s.rec) this.aim = undefined;
    else if (this.seen !== s.pin) { const q = L.find((a) => a[2].id === s.pin); if (q) this.aim = q[0] + q[1] / 2; }
    this.seen = s.pin;
    if (this.aim !== undefined) this.pos += (this.aim - this.pos) * (this.mq.matches ? 1 : 0.12);
    const before = this.pos;
    if (this.held && this.px !== undefined && this.dn.sum > 8) { if (this.lx !== undefined) this.vel = -(this.px - this.lx) * 1.4; this.lx = this.px; } else this.lx = undefined;
    this.vel = (this.vel || 0) * (this.held ? 0.5 : 0.95); this.pos += this.vel;
    if (s.rec) this.pos += (end + this.live * px - this.pos) * 0.12; else if (this.aim === undefined && !this.held && Math.abs(this.vel) < 0.3 && this.pos > end - 60) this.pos += (end - 60 - this.pos) * 0.05;
    this.pos = Math.max(0, Math.min(this.pos, end + (s.rec ? this.live * px : 0)));
    const th = Math.max(30, Math.min(54, h * 0.13)), R = Math.max(22, Math.min(w * 0.215, (h - th - 92) / 2, 190)), block = R * 2 + th + 56, top = Math.max(26, (h - block) / 2), ry = top + R, ty = ry + R + 26, head = w / 2;
    const lx = Math.max(R + 12, w * 0.27), rx = Math.min(w - R - 12, w * 0.73), f = this.pos / Math.max(1, end), ang = this.pos / (R * 0.5);
    // face plate
    const pl = c.createLinearGradient(0, 0, 0, h); pl.addColorStop(0, 'rgba(255,255,255,.14)'); pl.addColorStop(0.5, 'rgba(255,255,255,0)'); pl.addColorStop(1, 'rgba(0,0,0,.08)'); c.fillStyle = pl; c.fillRect(0, 0, w, h);
    c.fillStyle = P.plate; c.beginPath(); c.roundRect(10, ty - 16, w - 20, th + 40, 12); c.fill();
    for (const [sx, sy] of [[22, ty + th + 12], [w - 22, ty + th + 12]]) { c.fillStyle = P.hub; c.beginPath(); c.arc(sx, sy, 5, 0, T); c.fill(); c.strokeStyle = 'rgba(0,0,0,.5)'; c.lineWidth = 1.4; c.beginPath(); c.moveTo(sx - 3, sy - 1.5); c.lineTo(sx + 3, sy + 1.5); c.stroke(); }
    const reel = (cx, fill) => {
      c.fillStyle = 'rgba(0,0,0,.18)'; c.beginPath(); c.arc(cx + R * 0.03, ry + R * 0.06, R, 0, T); c.fill();
      const rg = c.createRadialGradient(cx - R * 0.4, ry - R * 0.5, R * 0.1, cx, ry, R * 1.1); rg.addColorStop(0, this.mix(P.reel, '#ffffff', 0.45)); rg.addColorStop(1, P.reel); c.fillStyle = rg; c.beginPath(); c.arc(cx, ry, R, 0, T); c.fill();
      const pack = R * (0.4 + 0.52 * Math.min(1, fill)); c.fillStyle = P.tape; c.beginPath(); c.arc(cx, ry, pack, 0, T); c.fill();
      c.strokeStyle = 'rgba(255,255,255,.07)'; c.lineWidth = 1; for (let r = R * 0.42; r < pack; r += 4) { c.beginPath(); c.arc(cx, ry, r, 0, T); c.stroke(); }
      c.fillStyle = rg; c.beginPath(); c.arc(cx, ry, R * 0.37, 0, T); c.fill();
      for (let i = 0; i < 3; i++) { const a = ang + i * T / 3; c.fillStyle = P.g; c.beginPath(); c.arc(cx, ry, R * 0.92, a - 0.34, a + 0.34); c.arc(cx, ry, R * 0.5, a + 0.3, a - 0.3, true); c.closePath(); c.globalAlpha = pack > R * 0.55 ? 0 : 0.9; c.fill(); c.globalAlpha = 1; c.fillStyle = P.hub; c.beginPath(); c.arc(cx + Math.cos(a) * R * 0.22, ry + Math.sin(a) * R * 0.22, R * 0.07, 0, T); c.fill(); }
      c.strokeStyle = P.hub; c.lineWidth = Math.max(1.5, R * 0.025); c.beginPath(); c.arc(cx, ry, R * 0.97, 0, T); c.stroke(); c.beginPath(); c.arc(cx, ry, R * 0.37, 0, T); c.stroke();
      c.fillStyle = P.i; c.beginPath(); c.arc(cx, ry, R * 0.065, 0, T); c.fill(); c.fillStyle = P.acc; c.beginPath(); c.arc(cx + Math.cos(ang) * R * 0.8, ry + Math.sin(ang) * R * 0.8, R * 0.035, 0, T); c.fill();
    };
    reel(lx, 1 - f * 0.85); reel(rx, 0.15 + f * 0.85);
    c.strokeStyle = P.tape; c.lineWidth = 3; c.beginPath(); c.moveTo(lx - R * 0.72, ry + R * 0.66); c.lineTo(17, ty + th / 2); c.moveTo(rx + R * 0.72, ry + R * 0.66); c.lineTo(w - 17, ty + th / 2); c.stroke();
    for (const rxx of [17, w - 17]) { c.fillStyle = P.reel; c.beginPath(); c.arc(rxx, ty + th / 2, 9, 0, T); c.fill(); c.fillStyle = P.i; c.beginPath(); c.arc(rxx, ty + th / 2, 3, 0, T); c.fill(); }
    // counter and level meter between the reels
    const gapw = rx - lx - R * 2, mw = R > 46 ? Math.min(150, Math.max(gapw - 12, 0), R * 1.25) : 0;
    if (mw > 54) {
      const my = ry - R * 0.2, mh = mw * 0.56; c.fillStyle = '#f7ecd0'; c.beginPath(); c.roundRect(head - mw / 2, my - mh, mw, mh, 8); c.fill(); c.strokeStyle = P.hub; c.lineWidth = 3; c.stroke();
      c.save(); c.beginPath(); c.roundRect(head - mw / 2, my - mh, mw, mh, 8); c.clip();
      const nx = head, ny = my + mh * 0.12, nr = mh * 0.9; for (let i = 0; i <= 10; i++) { const a = -T / 4 - 0.8 + i * 0.16; c.strokeStyle = i > 7 ? '#d8321c' : '#2a2620'; c.lineWidth = i % 5 ? 1 : 2; c.beginPath(); c.moveTo(nx + Math.cos(a) * nr * 0.82, ny + Math.sin(a) * nr * 0.82); c.lineTo(nx + Math.cos(a) * nr * 0.94, ny + Math.sin(a) * nr * 0.94); c.stroke(); }
      const play = !s.rec && Math.abs(this.pos - before) > 0.5 ? Math.min(0.8, Math.abs(this.pos - before) / 18) : 0, want = s.rec ? 0.2 + lv * 0.75 : play; this.needle = this.to(this.needle || 0, want, 0.22);
      const a = -T / 4 - 0.8 + this.needle * 1.6; c.strokeStyle = '#17181b'; c.lineWidth = 2; c.beginPath(); c.moveTo(nx, ny); c.lineTo(nx + Math.cos(a) * nr * 0.9, ny + Math.sin(a) * nr * 0.9); c.stroke(); c.restore();
      const secs = Math.floor(s.rec ? this.live : this.pos / px), digits = String(Math.floor(secs / 60)).padStart(2, '0') + String(secs % 60).padStart(2, '0'), dw = Math.min(22, mw / 5.2);
      [...digits].forEach((ch, i) => { const X = head - dw * 2.15 + i * dw + (i > 1 ? dw * 0.3 : 0), Y = my + 12; c.fillStyle = '#111215'; c.beginPath(); c.roundRect(X, Y, dw - 2, dw * 1.35, 3); c.fill(); c.fillStyle = '#f4f5f6'; c.font = '700 ' + dw * 0.9 + 'px "Familjen Grotesk", sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(ch, X + (dw - 2) / 2, Y + dw * 0.72); });
    }
    const dy2 = mw > 54 ? ry - R * 0.2 + 12 + Math.min(22, mw / 5.2) * 1.35 + 14 : Math.max(12, top - 6); c.fillStyle = s.rec ? '#e8321c' : 'rgba(0,0,0,.22)'; c.beginPath(); c.arc(head, dy2, 5 + lv * 4, 0, T); c.fill();
    // the tape itself
    c.fillStyle = P.tape; c.fillRect(17, ty, w - 34, th);
    let hit = null, lastDay = null, labEnd = -1e9;
    c.save(); c.beginPath(); c.rect(17, ty - 24, w - 34, th + 48); c.clip();
    L.forEach(([a, n, e]) => { const X = head + a - this.pos; if (X > w || X + n < 0) return; const under = head >= X && head < X + n, on = s.pin === e.id || (s.hot === e.id && !s.rec); c.fillStyle = col(e.m); c.globalAlpha = on ? 0.55 : 0.28; c.fillRect(X, ty, n, th); c.globalAlpha = 1; for (let i = 3; i < n - 2; i += 4) { const a2 = (0.15 + 0.85 * this.rnd(e.id, i)) * th * 0.42 * (under && Math.abs(X + i - head) < 14 && Math.abs(this.pos - before) > 0.5 ? 1.15 : 1); c.fillRect(X + i, ty + th / 2 - a2, 2.4, a2 * 2); }
      if (on) { c.strokeStyle = '#ffffff'; c.lineWidth = 2; c.strokeRect(X + 1, ty + 1, n - 2, th - 2); }
      const over = this.px !== undefined && !this.held && this.px >= X && this.px < X + n && this.py > ty - 16 && this.py < ty + th + 14; if (over || (under && this.held && this.dn.sum > 8)) hit = e.id;
      if (e.d !== lastDay) { lastDay = e.d; if (X >= labEnd) { c.fillStyle = P.i; c.font = '600 11px "Familjen Grotesk", sans-serif'; c.textAlign = 'left'; c.textBaseline = 'alphabetic'; const nm = this.dayName(e.d); c.fillText(nm, X, ty - 4); labEnd = X + c.measureText(nm).width + 8; } } });
    if (s.rec) for (let i = 0; i < this.live * px; i += 4) { const X = head - i, a2 = (0.1 + 0.9 * this.voice(t - i / px)) * th * 0.46; c.fillStyle = '#ffffff'; c.fillRect(X, ty + th / 2 - a2, 2.4, a2 * 2); }
    c.restore();
    c.fillStyle = P.i; c.fillRect(head - 1.5, ty - 10, 3, th + 18); c.fillStyle = P.acc; c.beginPath(); c.roundRect(head - 18, ty + th + 6, 36, 15, 4); c.fill();
    this.hit2 = hit; this.over = 'grab';
  }''',extra=SW)
