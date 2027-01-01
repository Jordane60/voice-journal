import json
src=open('build2.py').read()
exec(src[:src.index("ambient('Meadow.dc.html'")])

def sketch(name,title,face,fonts,bg,fg,js,drag=False):
    out(name,title,fonts+'&family=Figtree:wght@500;600',f'body{{margin:0;background:{bg}}}a{{color:{fg}}}a:hover{{color:{fg}}}\nbutton:focus-visible{{outline:3px solid {fg};outline-offset:2px}}',
f'''<div style="height: 100vh; min-height: 420px; display: flex; flex-direction: column; background: {bg}; color: {fg}; font-family: Figtree, sans-serif">
<div style="position: relative; flex: 1 1 0; min-height: 0"><canvas ref="{{{{ cv }}}}" onPointerMove="{{{{ move }}}}" onPointerDown="{{{{ down }}}}" onPointerUp="{{{{ up }}}}" onPointerLeave="{{{{ out }}}}" role="img" aria-label="{title}: a sketch of the journal" style="position: absolute; inset: 0; width: 100%; height: 100%; display: block; touch-action: none"></canvas></div>
<div style="flex: none; display: flex; align-items: center; gap: 16px; min-height: 108px; padding: 10px 20px; box-sizing: border-box">
<div aria-live="polite" style="flex: 1 1 0; min-width: 0"><p style="margin: 0; font-size: 13px; font-weight: 500">{{{{ capTop }}}}</p><p style="margin: 3px 0 0; font-family: {face}; font-size: {{{{ fs }}}}; line-height: 1.25; text-wrap: pretty">{{{{ capText }}}}</p></div>
<button onClick="{{{{ record }}}}" style="flex: none; min-width: 84px; height: 48px; padding: 0 18px; border: 2px solid {fg}; border-radius: 99px; background: {{{{ btnBg }}}}; color: {{{{ btnInk }}}}; font: 600 15px Figtree, sans-serif; cursor: pointer">{{{{ talk }}}}</button>
</div>
</div>''',AMB+f'''
  down = (ev) => {{ this.move(ev); this.held = {{ x: this.px, y: this.py }}; this.press && this.press(); }};
  up = (ev) => {{ this.held = null; }};
  out = (ev) => {{ if (ev.pointerType === 'mouse') {{ this.px = undefined; this.py = undefined; }} this.held = null; }};
  move = (ev) => {{ const b = ev.currentTarget.getBoundingClientRect(), s = b.width / ev.currentTarget.clientWidth || 1; this.px = (ev.clientX - b.left) / s; this.py = (ev.clientY - b.top) / s; }};
  tone(m) {{ return m < 300 || m >= 1290 ? this.T[0] : m < 720 ? this.T[1] : m < 1050 ? this.T[2] : this.T[3]; }}
  near(x, y, r) {{ return this.px !== undefined && Math.hypot(this.px - x, this.py - y) < r; }}
  renderVals() {{
    const s = this.state, b = this.base(), e = s.entries.find((x) => x.id === s.hot) || s.entries.find((x) => x.id === s.flash), today = s.entries.filter((x) => x.d === 0);
    const text = s.rec ? 'Listening' : e ? e.text : today.length + ' entries today';
    return {{ ...b, cv: this.cv, move: this.move, down: this.down, up: this.up, out: this.out, talk: s.rec ? 'Stop' : 'Talk', btnBg: s.rec ? '{fg}' : 'transparent', btnInk: s.rec ? '{bg}' : '{fg}',
      capTop: s.rec ? b.recTime : e ? this.dayName(e.d) + ', ' + this.time(e.m) : this.date(0, {{ weekday: 'long', month: 'long', day: 'numeric' }}), capText: text, fs: text.length > 150 ? '14px' : text.length > 80 ? '16px' : '20px' }};
  }}'''+js,720,540)

# 1 Loom
sketch('Loom.dc.html','Loom',"'Young Serif', serif",'family=Young+Serif','#e9e5f2','#22163f','''
  T = ['#2b2f86', '#f2a71b', '#e4432f', '#b0479b'];
  draw(c, w, h, t, lv) {
    c.fillStyle = '#e9e5f2'; c.fillRect(0, 0, w, h);
    const s = this.state, days = 35, bw = Math.min(w - 48, 620), x0 = (w - bw) / 2, rh = Math.max(5, Math.min(13, (h - 56) / days)), y1 = h - 20, top = y1 - rh * days;
    const warp = 7, sway = (x, y) => this.px === undefined ? 0 : Math.exp(-Math.pow((x - this.px) / 60, 2) - Math.pow((y - this.py) / 40, 2)) * 5;
    let hit = null;
    for (let d = 0; d < days; d++) {
      const es = s.entries.filter((e) => e.d === d).sort((a, b) => a.m - b.m), y = top + d * rh, base = d % 2 ? '#d3cbe4' : '#dcd5ea';
      const segs = []; let used = 0; es.forEach((e) => { const u = Math.max(0.06, (e.secs || 6) / 45); segs.push([used, Math.min(1, used + u), e]); used += u; });
      const scale = used ? 1 / used : 1;
      for (let x = 0; x < bw; x += warp) {
        const f = x / bw, seg = segs.find((q) => f >= q[0] * scale && f < q[1] * scale), e = seg && seg[2], on = e && s.hot === e.id;
        const over = (Math.round(x / warp) + d) % 2, off = sway(x0 + x, y) * (d % 2 ? 1 : -1);
        c.fillStyle = e ? this.tone(e.m) : base; c.globalAlpha = on ? 1 : s.hot !== null && e ? 0.5 : 1;
        c.beginPath(); c.roundRect(x0 + x, y + off + (over ? 0.4 : 1.4), warp + 0.6, rh - (over ? 1 : 3), rh * 0.3); c.fill();
        if (over) { c.fillStyle = 'rgba(255,255,255,.22)'; c.fillRect(x0 + x + 1, y + off + 1.5, warp - 2, Math.max(1, rh * 0.18)); }
        if (e && this.px >= x0 + x && this.px < x0 + x + warp && this.py >= y && this.py < y + rh) hit = e.id;
      }
      c.globalAlpha = 1;
    }
    if (s.rec) {
      const n = this.mq.matches ? s.recS : t - this.t0, len = Math.min(1, n / 20) * bw, y = top - rh * 1.6 - lv * 4, col = this.tone(this.now());
      for (let x = 0; x < len; x += warp) { c.fillStyle = col; c.beginPath(); c.roundRect(x0 + x, y + Math.sin(x * 0.07 + t * 6) * lv * 5 + ((x / warp) % 2), warp + 0.6, rh - 1, rh * 0.3); c.fill(); }
      c.fillStyle = '#22163f'; c.beginPath(); c.ellipse(x0 + len + 16, y + rh / 2, 18, 5 + lv * 3, 0, 0, 7); c.fill();
    }
    c.strokeStyle = '#22163f'; c.lineWidth = 1; c.globalAlpha = 0.35;
    for (let x = 3; x < bw; x += warp) { c.beginPath(); c.moveTo(x0 + x, y1); c.lineTo(x0 + x + Math.sin(t + x) * 1.5, y1 + 14); c.stroke(); c.beginPath(); c.moveTo(x0 + x, top); c.lineTo(x0 + x, top - 10); c.stroke(); }
    c.globalAlpha = 1; this.hit2 = hit;
  }''')

# 2 Stained glass rose window
sketch('Glass.dc.html','Rose window',"'Young Serif', serif",'family=Young+Serif','#15131c','#f4efe6','''
  T = ['#2746c9', '#f5b32a', '#d8382f', '#8b3fb5'];
  draw(c, w, h, t, lv) {
    c.fillStyle = '#15131c'; c.fillRect(0, 0, w, h);
    const s = this.state, cx = w / 2, cy = h / 2 + 4, R = Math.min(w, h) * 0.46, list = this.sorted();
    const rings = [[0.17, 0.32, 6], [0.32, 0.5, 12], [0.5, 0.68, 16], [0.68, 0.84, 20], [0.84, 1, 28]];
    const sun = (this.now() / 1440) * 6.283 - 1.57 + Math.sin(t * 0.2) * 0.3;
    let i = 0, hit = null;
    const pr = Math.hypot(this.px - cx, this.py - cy), pa = (Math.atan2(this.py - cy, this.px - cx) + 1.5708 + 12.566) % 6.283;
    rings.forEach(([a, b, n], k) => {
      for (let j = 0; j < n; j++, i++) {
        const e = list[i], a0 = j / n * 6.283 - 1.5708 + k * 0.11, a1 = a0 + 6.283 / n, mid = (a0 + a1) / 2;
        const path = () => { c.beginPath(); c.arc(cx, cy, R * a, a0, a1); c.arc(cx, cy, R * b, a1, a0, true); c.closePath(); };
        const light = 0.62 + 0.38 * Math.max(0, Math.cos(mid - sun)) + lv * 0.25 * Math.max(0, Math.sin(t * 5 - k * 1.3));
        path(); c.fillStyle = e ? this.tone(e.m) : '#2a2736'; c.globalAlpha = e ? Math.min(1, light) * (s.hot !== null && s.hot !== e.id ? 0.55 : 1) : 1; c.fill();
        if (e) { const g = c.createRadialGradient(cx + Math.cos(mid) * R * (a + b) / 2 - 5, cy + Math.sin(mid) * R * (a + b) / 2 - 6, 1, cx + Math.cos(mid) * R * (a + b) / 2, cy + Math.sin(mid) * R * (a + b) / 2, R * (b - a)); g.addColorStop(0, 'rgba(255,255,255,' + (0.45 * light + (s.hot === e.id ? 0.35 : 0)) + ')'); g.addColorStop(1, 'rgba(255,255,255,0)'); path(); c.fillStyle = g; c.fill(); }
        c.globalAlpha = 1; path(); c.strokeStyle = '#0b0a10'; c.lineWidth = Math.max(3, R * 0.018); c.stroke();
        const rel = (pa - (a0 + 1.5708) + 12.566) % 6.283;
        if (e && pr >= R * a && pr < R * b && rel < 6.283 / n) hit = e.id;
      }
    });
    const n = s.rec ? (this.mq.matches ? s.recS : t - this.t0) : 0, col = s.rec ? this.tone(this.now()) : '#f4efe6';
    c.fillStyle = col; c.beginPath(); c.arc(cx, cy, R * (0.14 + lv * 0.025), 0, 7); c.fill();
    for (let p = 0; p < 8; p++) { const q = p / 8 * 6.283 + t * 0.05 + n * 0.3; c.fillStyle = s.rec ? 'rgba(255,255,255,' + (0.25 + lv * 0.5) + ')' : '#e8dcc0'; c.beginPath(); c.ellipse(cx + Math.cos(q) * R * 0.07, cy + Math.sin(q) * R * 0.07, R * 0.06, R * 0.026, q, 0, 7); c.fill(); }
    c.strokeStyle = '#0b0a10'; c.lineWidth = 4; c.beginPath(); c.arc(cx, cy, R * 0.14, 0, 7); c.stroke();
    this.hit2 = hit;
  }''')

# 3 Marble jar
sketch('Jar.dc.html','Marble jar',"'Young Serif', serif",'family=Young+Serif','#f2c4b4','#3b140e','''
  T = ['#2b3a8f', '#ffb31f', '#e2432b', '#2f8f78'];
  seed3(w, h) {
    const J = this.J(w, h); this.b = this.state.entries.map((e) => ({ id: e.id, e, r: J.u * (0.7 + Math.min(20, e.secs || 6) / 24), x: J.l + this.rnd(e.id, 1) * J.w, y: J.bot - this.rnd(e.id, 2) * J.h * 0.8, vx: 0, vy: 0 }));
    for (let i = 0; i < 260; i++) this.step(J);
  }
  J(w, h) { const jw = Math.min(w * 0.7, h * 0.82, 420), jh = h - 46; return { l: (w - jw) / 2, w: jw, h: jh, bot: h - 16, top: 30, u: jw / 20 }; }
  step(J) {
    const b = this.b;
    b.forEach((m) => { m.vy += 0.32; if (this.px !== undefined) { const dx = m.x - this.px, dy = m.y - this.py, d = Math.hypot(dx, dy); if (this.held && d < 60 && d > 1) { m.vx += dx / d * 0.9; m.vy += dy / d * 0.9; } } m.vx *= 0.97; m.vy *= 0.97; m.x += m.vx; m.y += m.vy; });
    for (let k = 0; k < 3; k++) {
      for (let i = 0; i < b.length; i++) for (let j = i + 1; j < b.length; j++) { const p = b[i], q = b[j], dx = q.x - p.x, dy = q.y - p.y, min = p.r + q.r; if (Math.abs(dx) > min || Math.abs(dy) > min) continue; const d = Math.hypot(dx, dy) || 0.01; if (d < min) { const o = (min - d) / 2, nx = dx / d, ny = dy / d; p.x -= nx * o; p.y -= ny * o; q.x += nx * o; q.y += ny * o; const rv = (q.vx - p.vx) * nx + (q.vy - p.vy) * ny; if (rv < 0) { p.vx += nx * rv * 0.5; p.vy += ny * rv * 0.5; q.vx -= nx * rv * 0.5; q.vy -= ny * rv * 0.5; } } }
      b.forEach((m) => { const corner = Math.max(0, m.y - (J.bot - 34)) * 0.5; if (m.x < J.l + m.r + corner) { m.x = J.l + m.r + corner; m.vx *= -0.3; } if (m.x > J.l + J.w - m.r - corner) { m.x = J.l + J.w - m.r - corner; m.vx *= -0.3; } if (m.y > J.bot - m.r) { m.y = J.bot - m.r; m.vy *= -0.25; m.vx *= 0.9; } });
    }
  }
  marble(c, x, y, r, col, lit) {
    c.fillStyle = col; c.beginPath(); c.arc(x, y, r, 0, 7); c.fill();
    c.strokeStyle = 'rgba(255,255,255,.5)'; c.lineWidth = r * 0.22; c.lineCap = 'round'; c.beginPath(); c.arc(x, y, r * 0.55, 0.3 + x * 0.02, 1.8 + x * 0.02); c.stroke();
    c.fillStyle = 'rgba(255,255,255,.8)'; c.beginPath(); c.arc(x - r * 0.35, y - r * 0.4, r * 0.18, 0, 7); c.fill();
    if (lit) { c.strokeStyle = '#3b140e'; c.lineWidth = 2.5; c.beginPath(); c.arc(x, y, r + 3, 0, 7); c.stroke(); }
  }
  draw(c, w, h, t, lv) {
    const s = this.state, J = this.J(w, h);
    if (!this.b || this.sz !== w + 'x' + h) { this.sz = w + 'x' + h; this.seed3(w, h); }
    s.entries.forEach((e) => { if (!this.b.some((m) => m.id === e.id)) this.b.push({ id: e.id, e, r: J.u * (0.7 + Math.min(20, e.secs || 6) / 24), x: w / 2, y: 24, vx: 1.5, vy: 0 }); });
    if (!this.mq.matches) this.step(J);
    c.fillStyle = '#f2c4b4'; c.fillRect(0, 0, w, h);
    c.fillStyle = 'rgba(59,20,14,.14)'; c.beginPath(); c.ellipse(w / 2, J.bot + 5, J.w * 0.56, 9, 0, 0, 7); c.fill();
    c.fillStyle = 'rgba(255,255,255,.3)'; c.beginPath(); c.roundRect(J.l - 8, J.top, J.w + 16, J.bot - J.top + 8, [22, 22, 44, 44]); c.fill();
    let hit = null;
    this.b.forEach((m) => { if (this.near(m.x, m.y, m.r)) hit = m.id; });
    this.b.forEach((m) => this.marble(c, m.x, m.y, m.r, m.e.secs ? this.tone(m.e.m) : '#f7efe9', hit === m.id || (s.flash === m.id)));
    if (s.rec) { const n = this.mq.matches ? s.recS : t - this.t0; this.marble(c, w / 2 + Math.sin(t * 3) * lv * 8, J.top + 6, J.u * (0.5 + Math.min(20, n) / 14) * (1 + lv * 0.18), this.tone(this.now())); }
    c.strokeStyle = 'rgba(255,255,255,.85)'; c.lineWidth = 3; c.beginPath(); c.roundRect(J.l - 8, J.top, J.w + 16, J.bot - J.top + 8, [22, 22, 44, 44]); c.stroke();
    c.lineWidth = 9; c.strokeStyle = 'rgba(255,255,255,.45)'; c.lineCap = 'round'; c.beginPath(); c.moveTo(J.l + 8, J.top + 40); c.lineTo(J.l + 8, J.bot - 60); c.stroke();
    c.fillStyle = '#3b140e'; c.beginPath(); c.roundRect(J.l - 2, J.top - 18, J.w + 4, 16, 6); c.globalAlpha = s.rec ? 0 : 1; c.fill(); c.globalAlpha = 1;
    this.hit2 = hit;
  }''')

# 4 Little street
sketch('Street.dc.html','Little street',"'Young Serif', serif",'family=Young+Serif','#17223f','#fff3df','''
  T = ['#cfd8ff', '#ffe27a', '#ffb35c', '#ff9fc4'];
  draw(c, w, h, t, lv) {
    const s = this.state, m = this.now(), night = m < 390 || m > 1140, dusk = !night && (m < 480 || m > 1020);
    c.fillStyle = night ? '#17223f' : dusk ? '#f08f6b' : '#8ec9e8'; c.fillRect(0, 0, w, h);
    c.fillStyle = night ? '#f4f0da' : '#fff2b0'; c.beginPath(); c.arc(w * 0.8, h * 0.18, 26, 0, 7); c.fill();
    if (night) for (let i = 0; i < 40; i++) { c.globalAlpha = 0.3 + 0.5 * Math.abs(Math.sin(t * 0.6 + i)); c.fillStyle = '#fff'; c.fillRect(this.rnd(i, 1) * w, this.rnd(i, 2) * h * 0.45, 2, 2); } c.globalAlpha = 1;
    const k = Math.max(0.8, Math.min(1.4, h / 340)), hw = 66 * k, ground = h - 30, pan = this.px === undefined ? 0 : Math.max(0, 1 - this.px / w * 1.25) * Math.max(0, hw * 35 - w);
    this.pan = (this.pan || 0) + (pan - (this.pan || 0)) * 0.035;
    const walls = ['#c4574a', '#3f7d74', '#d99a3d', '#5b6aa8', '#a6607f', '#4d8a54'];
    let hit = null;
    for (let d = 0; d < 35; d++) {
      const x = w - 24 - (d + 1) * (hw + 6) + this.pan; if (x > w || x < -hw) continue;
      const es = s.entries.filter((e) => e.d === d), said = es.reduce((a, e) => a + (e.secs || 6), 0), rows = Math.max(1, Math.ceil((es.length + (s.rec && d === 0 ? 1 : 0)) / 2)), ht = (48 + rows * 34 + Math.min(40, said)) * k, col = walls[(d * 5 + 1) % 6];
      c.fillStyle = col; c.fillRect(x, ground - ht, hw, ht);
      c.fillStyle = 'rgba(0,0,0,.22)'; c.beginPath(); if (d % 3 === 0) { c.moveTo(x - 4, ground - ht); c.lineTo(x + hw / 2, ground - ht - 30 * k); c.lineTo(x + hw + 4, ground - ht); } else if (d % 3 === 1) c.rect(x - 3, ground - ht - 8 * k, hw + 6, 8 * k); else c.arc(x + hw / 2, ground - ht, hw / 2, 3.1416, 0); c.fill();
      const win = (i, fill, glow) => { const wx = x + 11 * k + (i % 2) * 28 * k, wy = ground - ht + 14 * k + Math.floor(i / 2) * 34 * k; if (glow) { c.fillStyle = fill; c.globalAlpha = 0.25 + glow * 0.3; c.beginPath(); c.arc(wx + 8 * k, wy + 11 * k, 20 * k, 0, 7); c.fill(); c.globalAlpha = 1; } c.fillStyle = fill; c.beginPath(); c.roundRect(wx, wy, 16 * k, 22 * k, [8 * k, 8 * k, 1, 1]); c.fill(); return [wx, wy]; };
      es.sort((a, b) => a.m - b.m).forEach((e, i) => { const [wx, wy] = win(i, this.tone(e.m), s.hot === e.id ? 1 : 0); if (this.px >= wx - 5 && this.px < wx + 16 * k + 5 && this.py >= wy - 5 && this.py < wy + 22 * k + 5) hit = e.id; });
      if (s.rec && d === 0) win(es.length, this.tone(m), 0.2 + lv);
      c.fillStyle = 'rgba(0,0,0,.35)'; c.beginPath(); c.roundRect(x + hw / 2 - 8 * k, ground - 24 * k, 16 * k, 24 * k, [8 * k, 8 * k, 0, 0]); c.fill();
      if (d === 0) for (let p = 0; p < (s.rec ? 6 : 3); p++) { const q = (t * (s.rec ? 0.5 : 0.16) + p / (s.rec ? 6 : 3)) % 1; c.fillStyle = 'rgba(255,255,255,' + (1 - q) * 0.55 + ')'; c.beginPath(); c.arc(x + hw * 0.7 + Math.sin(q * 6 + p) * 6 - q * 22, ground - ht - 14 * k - q * 70 * k, (4 + q * 9 + lv * 4) * k, 0, 7); c.fill(); }
      c.fillStyle = 'rgba(255,255,255,.85)'; c.font = '600 11px Figtree, sans-serif'; c.textAlign = 'center'; c.fillText(d === 0 ? 'Today' : this.date(d, { weekday: 'short', day: 'numeric' }), x + hw / 2, h - 11);
    }
    c.fillStyle = 'rgba(0,0,0,.28)'; c.fillRect(0, ground, w, 3); this.hit2 = hit;
  }''')

# 5 Constellations
sketch('Stars.dc.html','Constellations',"'Young Serif', serif",'family=Young+Serif','#0d1230','#e9ecff','''
  T = ['#a9b8ff', '#ffe08a', '#ff9d7d', '#e7a6ff'];
  draw(c, w, h, t, lv) {
    c.fillStyle = '#0d1230'; c.fillRect(0, 0, w, h); for (const [ax, ay, col] of [[0.3, 0.35, '70,60,170'], [0.72, 0.68, '130,50,140']]) { const g = c.createRadialGradient(w * ax, h * ay, 0, w * ax, h * ay, w * 0.45); g.addColorStop(0, 'rgba(' + col + ',.32)'); g.addColorStop(1, 'rgba(' + col + ',0)'); c.fillStyle = g; c.fillRect(0, 0, w, h); }
    const s = this.state, cx = w / 2, cy = h / 2, sx = (w / 2 - 34), sy = (h / 2 - 30), spin = t * 0.008;
    for (let i = 0; i < 170; i++) { c.globalAlpha = 0.12 + 0.3 * this.rnd(i, 3) * (0.6 + 0.4 * Math.sin(t + i)); c.fillStyle = '#fff'; c.fillRect(this.rnd(i, 1) * w, this.rnd(i, 2) * h, 1.4, 1.4); }
    c.globalAlpha = 1;
    let hit = null, hd = null;
    const P = s.entries.map((e) => { const a = e.d * 2.39996 + spin, r = e.d === 0 ? 0 : 0.2 + 0.8 * Math.sqrt(e.d / 35), ox = (this.rnd(e.id, 4) - 0.5) * (e.d ? 56 : 130), oy = (this.rnd(e.id, 5) - 0.5) * (e.d ? 46 : 90); const x = cx + Math.cos(a) * r * sx + ox, y = cy + Math.sin(a) * r * sy + oy; if (this.near(x, y, 18)) { hit = e.id; hd = e.d; } return { e, x, y }; });
    if (hd === null && s.hot !== null) { const q = s.entries.find((e) => e.id === s.hot); hd = q ? q.d : null; }
    const by = {}; P.forEach((p) => (by[p.e.d] || (by[p.e.d] = [])).push(p));
    Object.keys(by).forEach((d) => { const l = by[d].sort((a, b) => a.e.m - b.e.m), on = +d === hd || (+d === 0 && hd === null); c.strokeStyle = '#8f9bea'; c.globalAlpha = on ? 0.9 : 0.42; c.lineWidth = on ? 1.4 : 1; c.beginPath(); l.forEach((p, i) => i ? c.lineTo(p.x, p.y) : c.moveTo(p.x, p.y)); c.stroke(); if (on && +d === hd) { c.globalAlpha = 1; c.fillStyle = '#e9ecff'; c.font = '600 12px Figtree, sans-serif'; c.textAlign = 'center'; c.fillText(this.dayName(+d), l[0].x, l[0].y - 16); } });
    P.forEach((p) => { const r = 2.6 + Math.min(20, p.e.secs || 5) * 0.24 + (s.hot === p.e.id ? 3 : 0), tw = 1 + 0.12 * Math.sin(t * 2 + p.e.id), col = this.tone(p.e.m); c.fillStyle = col; c.globalAlpha = 0.16; c.beginPath(); c.arc(p.x, p.y, r * 3 * tw, 0, 7); c.fill(); c.globalAlpha = 1; c.beginPath(); c.arc(p.x, p.y, r * tw, 0, 7); c.fill(); if (p.e.d === 0) { c.strokeStyle = col; c.lineWidth = 1; c.beginPath(); c.moveTo(p.x - r * 3, p.y); c.lineTo(p.x + r * 3, p.y); c.moveTo(p.x, p.y - r * 3); c.lineTo(p.x, p.y + r * 3); c.stroke(); } });
    if (s.rec) { const n = this.mq.matches ? s.recS : t - this.t0, col = this.tone(this.now()), r = 3 + Math.min(12, n * 0.5) + lv * 8; for (let i = 3; i >= 1; i--) { c.globalAlpha = 0.14; c.fillStyle = col; c.beginPath(); c.arc(cx, cy, r * (1 + i * 1.1), 0, 7); c.fill(); } c.globalAlpha = 1; c.beginPath(); c.arc(cx, cy, r, 0, 7); c.fill(); c.strokeStyle = col; c.lineWidth = 1.5; for (let i = 0; i < 12; i++) { const a = i / 12 * 6.283 + t * 0.3, l = r * (2.2 + lv * 3 * Math.abs(Math.sin(t * 7 + i * 2))); c.beginPath(); c.moveTo(cx + Math.cos(a) * r * 1.5, cy + Math.sin(a) * r * 1.5); c.lineTo(cx + Math.cos(a) * l, cy + Math.sin(a) * l); c.stroke(); } }
    this.hit2 = hit;
  }''')

# 6 Tape deck
sketch('Reels.dc.html','Tape deck',"'Familjen Grotesk', sans-serif",'family=Familjen+Grotesk:wght@500;700','#d7d9dc','#17181b','''
  T = ['#3553d8', '#f2b200', '#f0531c', '#1f9d77'];
  draw(c, w, h, t, lv) {
    c.fillStyle = '#d7d9dc'; c.fillRect(0, 0, w, h);
    const s = this.state, list = this.sorted().slice().reverse(), px = 7, L = []; let x = 0;
    list.forEach((e) => { const n = Math.max(14, (e.secs || 6) * px); L.push([x, n, e]); x += n + 10; });
    const end = x;
    if (this.pos === undefined) this.pos = end - 90;
    if (this.held && this.px !== undefined) { if (this.lx !== undefined) this.vel = -(this.px - this.lx) * 1.4; this.lx = this.px; } else this.lx = undefined;
    this.vel = (this.vel || 0) * (this.held ? 0.5 : 0.94); this.pos += this.vel;
    if (s.rec) this.pos += (end + (t - this.t0) * px - this.pos) * 0.12; else if (!this.held && Math.abs(this.vel) < 0.3 && this.pos > end - 60) this.pos += (end - 60 - this.pos) * 0.05;
    this.pos = Math.max(0, Math.min(this.pos, end + (s.rec ? (t - this.t0) * px : 0)));
    const R = Math.min(w * 0.22, h * 0.3), ry = R + Math.max(18, (h - R * 2 - 130) / 2), lx = w * 0.27, rx = w * 0.73, total = Math.max(1, end), f = this.pos / total, ang = this.pos / 40;
    const reel = (cx, fill) => { c.fillStyle = '#c3c6cb'; c.beginPath(); c.arc(cx + 3, ry + 5, R, 0, 7); c.fill(); c.fillStyle = '#f4f5f6'; c.beginPath(); c.arc(cx, ry, R, 0, 7); c.fill(); c.fillStyle = '#4a3528'; c.beginPath(); c.arc(cx, ry, R * (0.38 + 0.55 * Math.min(1, fill)), 0, 7); c.fill(); c.fillStyle = '#f4f5f6'; c.beginPath(); c.arc(cx, ry, R * 0.34, 0, 7); c.fill(); for (let i = 0; i < 3; i++) { const a = ang + i * 2.094; c.fillStyle = '#c3c6cb'; c.beginPath(); c.arc(cx + Math.cos(a) * R * 0.2, ry + Math.sin(a) * R * 0.2, R * 0.075, 0, 7); c.fill(); } c.fillStyle = '#17181b'; c.beginPath(); c.arc(cx, ry, R * 0.055, 0, 7); c.fill(); };
    reel(lx, 1 - f * 0.85); reel(rx, 0.15 + f * 0.85);
    const ty = Math.min(h - 46, ry + R + 40 + Math.max(0, h - w) * 0.08), th = 46, head = w / 2;
    c.strokeStyle = '#4a3528'; c.lineWidth = 3; c.beginPath(); c.moveTo(lx - R * 0.7, ry + R * 0.6); c.lineTo(20, ty + th / 2); c.lineTo(w - 20, ty + th / 2); c.lineTo(rx + R * 0.7, ry + R * 0.6); c.stroke();
    c.fillStyle = '#4a3528'; c.fillRect(20, ty, w - 40, th);
    let hit = null;
    c.save(); c.beginPath(); c.rect(20, ty - 24, w - 40, th + 48); c.clip();
    L.forEach(([a, n, e]) => { const X = head + a - this.pos; if (X > w || X + n < 0) return; const under = head >= X && head < X + n; c.fillStyle = this.tone(e.m); c.globalAlpha = 0.35; c.fillRect(X, ty, n, th); c.globalAlpha = 1; for (let i = 3; i < n - 2; i += 4) { const a2 = (0.15 + 0.85 * this.rnd(e.id, i)) * th * 0.42; c.fillRect(X + i, ty + th / 2 - a2, 2.4, a2 * 2); } const over = this.px !== undefined && !this.held && this.px >= X && this.px < X + n && this.py > ty - 10 && this.py < ty + th + 10; if (over || (under && hit === null && this.py === undefined) || (under && this.held)) hit = e.id; if (n > 44) { c.fillStyle = '#17181b'; c.font = '600 11px "Familjen Grotesk", sans-serif'; c.textAlign = 'left'; c.fillText(this.dayName(e.d), X, ty - 8); } });
    if (s.rec) for (let i = 0; i < (t - this.t0) * px; i += 4) { const X = head - i, a2 = (0.1 + 0.9 * this.voice(t - i / px)) * th * 0.46; c.fillStyle = '#ffffff'; c.fillRect(X, ty + th / 2 - a2, 2.4, a2 * 2); }
    c.restore();
    c.fillStyle = '#17181b'; c.fillRect(head - 1.5, ty - 14, 3, th + 28); c.beginPath(); c.roundRect(head - 17, ty + th + 8, 34, 16, 4); c.fill();
    c.fillStyle = s.rec ? '#e8321c' : '#9a9ea6'; c.beginPath(); c.arc(head, ry - R * 0.6, 6 + lv * 5, 0, 7); c.fill();
    this.hit2 = hit;
  }''')

# 7 Shoreline
sketch('Shore.dc.html','Shoreline',"'Young Serif', serif",'family=Young+Serif&family=Caveat:wght@500;700','#e8d3ae','#2c2418','''
  T = ['#2c2418', '#2c2418', '#2c2418', '#2c2418'];
  draw(c, w, h, t, lv) {
    const s = this.state, list = this.sorted();
    c.fillStyle = '#e8d3ae'; c.fillRect(0, 0, w, h);
    for (let i = 0; i < 500; i++) { c.fillStyle = i % 2 ? 'rgba(255,255,255,.45)' : 'rgba(120,88,40,.22)'; c.fillRect(this.rnd(i, 1) * w, this.rnd(i, 2) * h, 2, 2); }
    const sweep = Math.pow((Math.sin(t * 0.55) + 1) / 2, 2), edge = h * (0.14 + 0.1 * sweep) + lv * 16;
    const n = s.rec ? (this.mq.matches ? s.recS : t - this.t0) : 0;
    const count = Math.max(4, Math.min(7, Math.floor((h - h * 0.36 - 26) / 34) + 1)), rows = list.slice(0, s.rec ? count - 1 : count);
    if (s.rec) rows.unshift({ id: -1, live: true, text: 'your words appear here as you say them', d: 0, m: this.now() });
    let hit = null;
    c.textAlign = 'left'; c.textBaseline = 'middle';
    const gap = Math.max(32, (h - h * 0.36 - 26) / (count - 1));
    rows.forEach((e, i) => {
      const y = h - 26 - i * gap, fs = Math.min(30, Math.max(20, gap * 0.72));
      c.font = '700 ' + fs + 'px Caveat, cursive';
      let tx = e.text; const max = w - 70; if (c.measureText(tx).width > max) { while (c.measureText(tx + '…').width > max && tx.includes(' ')) tx = tx.slice(0, tx.lastIndexOf(' ')); tx += '…'; }
      if (e.live) tx = tx.slice(0, Math.max(1, Math.floor(n * 9)));
      const x = 30 + this.rnd(e.id, 9) * Math.max(0, w - 60 - c.measureText(tx).width), fade = Math.max(0.28, 1 - i * 0.11), on = s.hot === e.id;
      c.globalAlpha = on ? 1 : fade;
      c.fillStyle = '#fff6e2'; c.fillText(tx, x + 1, y + 1.6); c.fillStyle = on ? '#1c130a' : '#7a5c34'; c.fillText(tx, x, y);
      c.globalAlpha = 1;
      if (!e.live && this.py > y - gap / 2 && this.py <= y + gap / 2) hit = e.id;
    });
    const wave = (off, col, amp) => { c.fillStyle = col; c.beginPath(); c.moveTo(0, 0); c.lineTo(w, 0); for (let x = w; x >= -8; x -= 8) c.lineTo(x, edge + off + Math.sin(x * 0.018 + t * 1.3) * amp + Math.sin(x * 0.047 - t * 0.8) * amp * 0.5 - (this.px === undefined ? 0 : Math.exp(-Math.pow((x - this.px) / 50, 2)) * (this.py < h * 0.4 ? 14 : 0))); c.closePath(); c.fill(); };
    c.fillStyle = 'rgba(120,88,40,.18)'; c.fillRect(0, 0, w, h * 0.25);
    wave(9, 'rgba(255,255,255,.95)', 7 + lv * 8); wave(0, '#56c1bd', 7 + lv * 8); wave(-26, '#2e9ea6', 9); wave(-58, '#1d7b92', 8);
    this.hit2 = hit;
  }''')

# 8 Shelf
sketch('Shelf.dc.html','Shelf',"'Young Serif', serif",'family=Young+Serif','#cdd9c8','#1d2b22','''
  T = ['#33467f', '#e6a51e', '#d6553a', '#7d4f8f'];
  thing(c, e, x, y, z, col) {
    const k = !e.secs ? 0 : Math.floor(this.rnd(e.id, 12) * 5) + 1, tall = (0.7 + Math.min(20, e.secs || 8) / 22) * z;
    c.fillStyle = col; c.save(); c.translate(x, y);
    const R = (a, b, cw, ch, r) => { c.beginPath(); c.roundRect(a, b, cw, ch, r); c.fill(); };
    if (k === 0) { R(-12 * z, -34 * z, 7 * z, 34 * z, 1); R(-4 * z, -30 * z, 8 * z, 30 * z, 1); c.rotate(0.22); R(8 * z, -32 * z, 7 * z, 31 * z, 1); }
    else if (k === 1) { R(-12 * z, -24 * tall, 22 * z, 24 * tall, [3, 3, 9 * z, 9 * z]); c.strokeStyle = col; c.lineWidth = 4 * z; c.beginPath(); c.arc(11 * z, -13 * tall, 6 * z, -1.4, 1.4); c.stroke(); }
    else if (k === 2) { c.beginPath(); c.ellipse(0, -15 * tall, 13 * z, 15 * tall, 0, 0, 7); c.fill(); R(-5 * z, -38 * tall, 10 * z, 12 * tall, 2); c.strokeStyle = '#3d7a4c'; c.lineWidth = 2 * z; c.beginPath(); c.moveTo(0, -36 * tall); c.quadraticCurveTo(-4 * z, -50 * tall, -12 * z, -52 * tall); c.stroke(); }
    else if (k === 3) { R(-11 * z, -18 * z, 22 * z, 18 * z, [2, 2, 8 * z, 8 * z]); c.fillStyle = '#3d7a4c'; for (let i = 0; i < 5; i++) { const a = -1.57 + (i - 2) * 0.45; c.beginPath(); c.ellipse(Math.cos(a) * 12 * tall, -20 * z + Math.sin(a) * 14 * tall, 5 * z, 12 * tall, a + 1.57, 0, 7); c.fill(); } }
    else if (k === 4) { c.beginPath(); c.arc(0, -15 * tall, 15 * tall, 0, 7); c.fill(); c.strokeStyle = 'rgba(255,255,255,.55)'; c.lineWidth = 3 * z; c.beginPath(); c.arc(0, -15 * tall, 9 * tall, 3.4, 4.6); c.stroke(); }
    else { R(-9 * z, -42 * tall, 18 * z, 42 * tall, [9 * z, 9 * z, 2, 2]); c.fillStyle = 'rgba(255,255,255,.7)'; R(-5 * z, -30 * tall, 10 * z, 10 * z, 2); }
    c.restore();
  }
  draw(c, w, h, t, lv) {
    c.fillStyle = '#cdd9c8'; c.fillRect(0, 0, w, h);
    const s = this.state, rows = 3, z = Math.max(0.8, Math.min(1.5, h / 330)), gap = 44 * z;
    const per = Math.max(3, Math.floor((w - 50) / gap)), list = this.sorted().slice(0, per * rows);
    let hit = null;
    const light = (this.now() / 1440) * 6.283;
    for (let r = 0; r < rows; r++) {
      const y = (r + 1) * (h - 16) / rows;
      c.fillStyle = 'rgba(29,43,34,.14)'; c.fillRect(18, y + 9, w - 36, 9);
      c.fillStyle = '#8a5a3b'; c.fillRect(14, y, w - 28, 9);
      list.slice(r * per, (r + 1) * per).forEach((e, i) => {
        const slot = i + (r === 0 && s.rec ? 1 : 0), x = 26 + gap * 0.5 + slot * ((w - 52) / per), on = s.hot === e.id;
        if (slot >= per) return;
        const hov = this.near(x, y - 22 * z, gap * 0.5), lift = this.lift || (this.lift = {}); lift[e.id] = (lift[e.id] || 0) + ((hov || on ? 1 : 0) - (lift[e.id] || 0)) * 0.2;
        if (hov) hit = e.id;
        c.save(); c.globalAlpha = 0.18; this.thing(c, e, x + 7 + Math.cos(light) * 4, y, z, '#1d2b22'); c.restore();
        this.thing(c, e, x, y - lift[e.id] * 10 * z, z, this.tone(e.m));
      });
    }
    if (s.rec) { const n = this.mq.matches ? s.recS : t - this.t0, y = (h - 16) / rows, x = 26 + gap * 0.5, r = (8 + Math.min(18, n)) * z; c.fillStyle = this.tone(this.now()); c.beginPath(); for (let i = 0; i <= 24; i++) { const a = i / 24 * 6.283, q = r * (1 + Math.sin(a * 3 + t * 5) * 0.22 * lv); const X = x + Math.cos(a) * q * 0.8, Y = y - r + Math.sin(a) * q; i ? c.lineTo(X, Y) : c.moveTo(X, Y); } c.fill(); }
    this.hit2 = hit;
  }''')
