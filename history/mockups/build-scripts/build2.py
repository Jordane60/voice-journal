import json,re,sys
src=open('build.py').read()
ns={}
exec(src[:src.index("data=json.dumps")],ns)
data=json.dumps([list(e) for e in ns['E']],ensure_ascii=False)
CORE='''
  state = { entries: this.seed(), q: '', editId: null, draft: '', rec: false, recS: 0, hot: null, lay: 'half', open: true, leaving: false, flash: null, sel: null, f: 3.5 };
  seed() {
    return DATA.map((r, i) => ({ id: i, d: r[0], m: r[1], kind: r[2], text: r[3], secs: r[2] === 'typed' ? 0 : Math.max(3, Math.round(r[3].split(' ').length / 2.4)) }));
  }
  date(d, o) { const n = new Date(2026, 11, 26 - d); return n.toLocaleDateString('en-US', o); }
  dayName(d) { return d === 0 ? 'Today' : d === 1 ? 'Yesterday' : this.date(d, { weekday: 'short', month: 'short', day: 'numeric' }); }
  time(m) { const h = Math.floor(m / 60); return (h % 12 || 12) + ':' + String(m % 60).padStart(2, '0') + (h < 12 ? ' AM' : ' PM'); }
  meta(e) { return this.time(e.m) + ' · ' + e.kind + (e.secs ? ' · ' + e.secs + 's' : ''); }
  hit(e) { const q = this.state.q.trim().toLowerCase(); return !q || e.text.toLowerCase().includes(q); }
  still() { return window.matchMedia('(prefers-reduced-motion: reduce)').matches; }
  now() { const n = new Date(); return n.getHours() * 60 + n.getMinutes(); }
  rnd(a, b) { const x = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return x - Math.floor(x); }
  sorted() { return [...this.state.entries].sort((a, b) => a.d - b.d || b.m - a.m); }
  row(e) {
    const editing = this.state.editId === e.id;
    return { ...e, meta: this.meta(e), day: this.dayName(e.d), editing, reading: !editing,
      edit: () => this.setState({ editId: e.id, draft: e.text }),
      save: () => this.setState((s) => ({ editId: null, entries: s.entries.map((x) => x.id === e.id ? { ...x, text: s.draft } : x) })) };
  }
  record() {
    if (!this.state.rec) {
      this.t0 = performance.now() / 1000;
      this.setState({ rec: true, recS: 0, hot: null, flash: null, editId: null });
      this.timer = setInterval(() => this.setState((s) => ({ recS: s.recS + 1 })), 1000);
      return;
    }
    clearInterval(this.timer);
    this.setState((s) => {
      const e = { id: s.entries.length, d: 0, m: this.now(), kind: 'quick note', secs: Math.max(1, s.recS), text: 'Your words would land here a moment after you stop talking.' };
      this.born = { id: e.id, t: performance.now() / 1000 };
      return { rec: false, q: '', entries: [e, ...s.entries], flash: e.id };
    });
    clearTimeout(this.t3);
    this.t3 = setTimeout(() => this.setState({ flash: null }), 6000);
  }
  base() {
    const s = this.state;
    return { q: s.q, draft: s.draft, rec: s.rec, quiet: !s.rec, recTime: Math.floor(s.recS / 60) + ':' + String(s.recS % 60).padStart(2, '0'), recLabel: s.rec ? 'Stop' : 'Dictate',
      setQ: (ev) => this.setState({ q: ev.target.value }), setDraft: (ev) => this.setState({ draft: ev.target.value }), record: () => this.record() };
  }
'''.replace('DATA',data)
AMB='''
  cv = (n) => { this.el = n; };
  componentDidMount() {
    this.mq = window.matchMedia('(prefers-reduced-motion: reduce)');
    this.loop = () => { this.frame(performance.now() / 1000); this.raf = requestAnimationFrame(this.loop); };
    this.motion = () => { cancelAnimationFrame(this.raf); clearInterval(this.slow); if (this.mq.matches) { this.frame(0); this.slow = setInterval(() => this.frame(0), 1000); } else this.loop(); };
    this.mq.addEventListener('change', this.motion);
    this.motion();
  }
  componentWillUnmount() { cancelAnimationFrame(this.raf); clearInterval(this.slow); clearInterval(this.timer); clearTimeout(this.t3); this.mq.removeEventListener('change', this.motion); }
  voice(t) { return Math.sin(t * 1.3) < -0.75 ? 0.05 : 0.25 + 0.75 * Math.abs(Math.sin(t * 7.3) * Math.sin(t * 3.1 + 1)); }
  frame(t) {
    const el = this.el;
    if (!el) return;
    const w = el.clientWidth, h = el.clientHeight, k = Math.min(2, window.devicePixelRatio || 1);
    if (!w || !h) return;
    if (el.width !== Math.round(w * k) || el.height !== Math.round(h * k)) { el.width = Math.round(w * k); el.height = Math.round(h * k); }
    this.lv = (this.lv || 0) + ((this.state.rec && !this.mq.matches ? this.voice(t) : 0) - (this.lv || 0)) * 0.22;
    const c = el.getContext('2d');
    c.setTransform(k, 0, 0, k, 0, 0);
    this.hit2 = null;
    this.draw(c, w, h, t, this.lv);
    if (this.hit2 !== this.state.hot && !this.state.rec) this.setState({ hot: this.hit2 });
  }
  move = (ev) => { const b = ev.currentTarget.getBoundingClientRect(), s = b.width / ev.currentTarget.clientWidth || 1; this.px = (ev.clientX - b.left) / s; this.py = (ev.clientY - b.top) / s; };
  out = () => { this.px = undefined; this.py = undefined; };
  shell() {
    const s = this.state, L = {
      half: ['Half', [50, 0, 50, 100], [0, 0, 50, 100], [50, 0, 0, 0]],
      corner: ['Corner', [62, 52, 38, 48], [0, 0, 62, 100], [62, 0, 38, 52]],
      strip: ['Strip', [0, 76, 100, 24], [0, 0, 50, 76], [50, 0, 50, 76]],
      column: ['Column', [79, 0, 21, 100], [0, 0, 45, 100], [45, 0, 34, 100]],
      full: ['Full', [0, 0, 100, 100], [0, 0, 0, 100], [100, 0, 0, 100]] };
    const box = (b) => ({ l: b[0] + '%', t: b[1] + '%', w: b[2] + '%', h: b[3] + '%', o: b[2] && b[3] ? 1 : 0 });
    const c = L[s.lay], e = s.entries.find((x) => x.id === s.hot) || s.entries.find((x) => x.id === s.flash), today = s.entries.filter((x) => x.d === 0), said = today.reduce((n, x) => n + x.secs, 0);
    return { ...this.base(), cv: this.cv, move: this.move, out: this.out, tile: box(c[1]), n1: box(c[2]), n2: box(c[3]),
      lays: Object.keys(L).map((k) => ({ name: L[k][0], on: s.lay === k, bg: s.lay === k ? '#f2f3f5' : 'transparent', ink: s.lay === k ? '#15171b' : '#c3c8d1', pick: () => this.setState({ lay: k }) })),
      capTop: s.rec ? 'Listening ' + this.base().recTime : e ? this.dayName(e.d) + ', ' + this.meta(e) : 'Today',
      capK: e && !s.rec ? Math.max(0.5, Math.min(1, Math.sqrt(60 / e.text.length))) : 1,
      capText: s.rec ? '' : e ? e.text : today.length + ' entries, ' + said + ' seconds said' };
  }
'''
def out(name,title,fonts,css,body,js,w=1280,h=800):
    open(f'root/project/{name}','w').write(f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{fonts}&display=swap">
<style>
{css}
@keyframes bar{{0%,100%{{transform:scaleY(.35)}}50%{{transform:scaleY(1)}}}}
.bar{{animation:bar .9s ease-in-out infinite}}
@media (prefers-reduced-motion: reduce){{*{{transition:none!important;animation:none!important}}}}
</style>
</helmet>
{body}
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":{w},"height":{h}}}}}'>
class Component extends DCLogic {{{CORE}{js}
}}
</script>
</body>
</html>
''')
lines=lambda ws:''.join(f'<i style="display: block; width: {w}%; height: 8px; border-radius: 4px; background: #3a3f49"></i>' for w in ws)
WIN='position: absolute; box-sizing: border-box; padding: 5px; transition: left .5s cubic-bezier(.3,.9,.3,1), top .5s cubic-bezier(.3,.9,.3,1), width .5s cubic-bezier(.3,.9,.3,1), height .5s cubic-bezier(.3,.9,.3,1); '
def ambient(name,title,font,fonts,ground,ink,capcss,js):
    nb=lambda n,ws:f'<div aria-hidden="true" style="{WIN}left: {{{{ {n}.l }}}}; top: {{{{ {n}.t }}}}; width: {{{{ {n}.w }}}}; height: {{{{ {n}.h }}}}; opacity: {{{{ {n}.o }}}}"><div style="height: 100%; box-sizing: border-box; overflow: hidden; border-radius: 6px; background: #24272e; padding: 24px; display: flex; flex-direction: column; gap: 14px">{lines(ws)}</div></div>'
    out(name,title,fonts+'&family=Figtree:wght@500;600','''body{margin:0;background:#121419}a{color:#c3c8d1}a:hover{color:#fff}
button:focus-visible{outline:3px solid #8fb4ff;outline-offset:2px}'''+('@container (max-aspect-ratio: 7/5){.cap{right:0;max-width:none!important}}' if name=='Groove.dc.html' else ''),
f'''<div style="height: 100vh; min-height: 520px; box-sizing: border-box; background: #121419; font-family: Figtree, sans-serif; display: flex; flex-direction: column">
<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 4px 12px; padding: 8px 10px 4px; color: #c3c8d1; font-size: 14px; font-weight: 500">
<div role="group" aria-label="Tile shape" style="display: flex; flex-wrap: wrap; margin-right: auto"><sc-for list="{{{{ lays }}}}" as="l" hint-placeholder-count="5"><button onClick="{{{{ l.pick }}}}" aria-pressed="{{{{ l.on }}}}" style="height: 44px; padding: 0 14px; border: 0; border-radius: 6px; background: {{{{ l.bg }}}}; color: {{{{ l.ink }}}}; font: 500 14px Figtree, sans-serif; cursor: pointer">{{{{ l.name }}}}</button></sc-for></div>
<button onClick="{{{{ record }}}}" style="height: 44px; padding: 0 18px; border: 0; border-radius: 6px; background: #f2f3f5; color: #15171b; font: 600 14px Figtree, sans-serif; cursor: pointer">{{{{ recLabel }}}}</button>
</div>
<div style="position: relative; overflow: hidden; flex: 1 1 0; min-height: 0; margin: 0 5px 5px">
{nb('n1',[34,62,48,0,70,56,66,30,0,44,58,72,40,64,22])}
{nb('n2',[42,70,55,28,0,60,48,66])}
<div style="{WIN}left: {{{{ tile.l }}}}; top: {{{{ tile.t }}}}; width: {{{{ tile.w }}}}; height: {{{{ tile.h }}}}"><section aria-label="{title}" onPointerMove="{{{{ move }}}}" onPointerDown="{{{{ move }}}}" onPointerLeave="{{{{ out }}}}" style="position: relative; height: 100%; overflow: hidden; border-radius: 6px; background: {ground}; container-type: size">
<canvas ref="{{{{ cv }}}}" aria-hidden="true" style="position: absolute; inset: 0; width: 100%; height: 100%; display: block"></canvas>
<div class="cap" aria-live="polite" style="position: absolute; pointer-events: none; color: {ink}; {capcss}"><p style="margin: 0; font-size: clamp(13px, 1.7cqmax, 16px); font-weight: 500">{{{{ capTop }}}}</p><p style="margin: 2px 0 0; font-family: {font}; font-size: max(13px, calc(clamp(17px, min(5cqw, 9cqh), 38px) * {{{{ capK }}}})); line-height: 1.12; text-wrap: balance">{{{{ capText }}}}</p></div>
</section></div>
</div>
</div>''',AMB+js+'''
  renderVals() { return { ...this.shell(), ...this.extra() }; }''')

ambient('Meadow.dc.html','Meadow','Gloock, serif','family=Gloock','#8fd0ef','{{ ink }}','left: clamp(14px, 4cqw, 36px); top: clamp(12px, 4cqh, 32px); width: min(78cqw, 560px)','''
  phase() {
    const m = this.now();
    return m < 330 || m >= 1290 ? { sky: '#151d4b', sun: '#f3efd9', stem: '#3d9b7a', near: '#0d5a49', ink: '#ffffff' } : m < 660 ? { sky: '#ffc4ad', sun: '#fff1a8', stem: '#1d7a55', near: '#0c4f3c', ink: '#3a1420' }
      : m < 1020 ? { sky: '#8fd0ef', sun: '#fff8c9', stem: '#1d7a55', near: '#0c4f3c', ink: '#0d2740' } : { sky: '#5442b0', sun: '#ff8d63', stem: '#3fa37b', near: '#0b4a45', ink: '#ffffff' };
  }
  extra() { return { ink: this.phase().ink }; }
  bloom(c, x, y, r, m, typed, a, hot) {
    c.save(); c.translate(x, y); c.rotate(a);
    if (hot) c.scale(1.25, 1.25);
    const petals = (n, len, wid, col) => { c.fillStyle = col; for (let i = 0; i < n; i++) { c.save(); c.rotate(i / n * Math.PI * 2); c.beginPath(); c.ellipse(0, -len * 0.62, wid, len * 0.62, 0, 0, 7); c.fill(); c.restore(); } };
    const dot = (q, col) => { c.fillStyle = col; c.beginPath(); c.arc(0, 0, q, 0, 7); c.fill(); };
    if (typed) { c.fillStyle = '#f0d9a0'; for (let i = 0; i < 5; i++) for (const s of [-1, 1]) { c.beginPath(); c.ellipse(s * r * 0.2, -r * 0.7 + i * r * 0.42, r * 0.13, r * 0.3, s * 0.5, 0, 7); c.fill(); } }
    else if (m < 300 || m >= 1290) { petals(6, r, r * 0.22, '#ffffff'); dot(r * 0.24, '#ffd02e'); }
    else if (m < 720) { petals(11, r, r * 0.17, '#ffcf24'); dot(r * 0.36, '#c23a1c'); }
    else if (m < 1050) { petals(5, r * 0.85, r * 0.5, '#ff4a2b'); dot(r * 0.26, '#3a0f18'); }
    else { petals(8, r * 0.95, r * 0.26, '#ff8cc6'); dot(r * 0.3, '#fff3c4'); }
    c.restore();
  }
  draw(c, w, h, t, lv) {
    const p = this.phase(), s = this.state, z = Math.max(0.62, Math.min(1.7, Math.min(h / 420, w / 330)));
    c.fillStyle = p.sky; c.fillRect(0, 0, w, h);
    const dn = ((this.now() - 330 + 1440) % 1440) / 960, sr = Math.min(w, h) * 0.24, sx = w * (0.3 + 0.55 * Math.min(1, dn > 1 ? (dn - 1) * 2 : dn));
    c.fillStyle = p.sun; c.beginPath(); c.arc(sx, h * 0.46 - Math.sin(Math.min(1, dn) * Math.PI) * h * 0.08, sr * (1 + lv * 0.12), 0, 7); c.fill();
    const step = 27 * z, list = this.sorted().slice(0, Math.max(3, Math.floor((w - 40 * z) / step) - (s.rec ? 1 : 0))).reverse();
    if (s.rec) list.push({ id: -1, m: this.now(), secs: Math.max(0.6, this.mq.matches ? s.recS : t - this.t0), kind: 'quick note', live: true });
    const gap = (w - 48 * z) / Math.max(1, list.length), wind = 0.05 + lv * 0.22, tall = h * (h < 260 ? 0.44 : 0.6);
    let best = null, bd = gap * 0.75 + 8;
    list.forEach((e, i) => { const x = 24 * z + gap * (i + 0.5); if (this.px !== undefined && Math.abs(this.px - x) < bd) { bd = Math.abs(this.px - x); best = i; } });
    list.forEach((e, i) => {
      const x = 24 * z + gap * (i + 0.5), n = e.secs || 7, hgt = tall * Math.min(1, 0.26 + 0.74 * Math.pow(n / 19, 0.85)) * (0.94 + this.rnd(e.id, 3) * 0.12);
      const born = this.born && this.born.id === e.id ? Math.min(1, (t - this.born.t) / 0.9) : 1, hot = best === i && !e.live;
      const near = this.px === undefined ? 0 : Math.max(0, 1 - Math.abs(this.px - x) / (90 * z)) * Math.sign(x - this.px || 1) * 0.12;
      const sw = (Math.sin(t * 0.9 + i * 0.7) * wind + Math.sin(t * 2.3 + i * 1.9) * wind * 0.35 + (hot ? 0 : near)) * hgt, y0 = h + 4, y1 = h - hgt - 14 * z, x1 = x + sw;
      c.strokeStyle = p.stem; c.lineCap = 'round'; c.lineWidth = (hot ? 4.5 : 3) * z; c.beginPath(); c.moveTo(x, y0); c.quadraticCurveTo(x, h - hgt * 0.5, x1, y1); c.stroke();
      const ly = h - hgt * 0.42, sd = i % 2 ? 1 : -1; c.fillStyle = p.stem; c.save(); c.translate(x + sw * 0.18, ly); c.rotate(sd * (0.9 + sw / hgt)); c.beginPath(); c.ellipse(0, -11 * z, 4 * z, 12 * z, 0, 0, 7); c.fill(); c.restore();
      const r = (9 + Math.min(20, n) * 0.95) * z, el = born < 1 ? 1 - Math.pow(1 - born, 3) * Math.cos(born * 9) : 1;
      if (e.live) { c.fillStyle = p.stem; c.beginPath(); c.ellipse(x1, y1, 6 * z * (1 + lv * 0.5), 10 * z * (1 + lv * 0.5), sw / hgt, 0, 7); c.fill(); c.fillStyle = p.ink; c.beginPath(); c.ellipse(x1, y1 - 7 * z, 3 * z, 5 * z, sw / hgt, 0, 7); c.fill(); }
      else this.bloom(c, x1, y1, r * el, e.m, !e.secs, sw / hgt * 1.3, hot);
      if (hot) this.hit2 = e.id;
    });
    if (s.rec && !this.mq.matches) { c.fillStyle = '#fff6c9'; for (let i = 0; i < 26; i++) { const q = (t * (0.12 + this.rnd(i, 1) * 0.12) + this.rnd(i, 2)) % 1; c.globalAlpha = Math.sin(q * Math.PI) * (0.35 + lv * 0.65); c.beginPath(); c.arc(w - 24 * z - q * w * (0.3 + this.rnd(i, 4) * 0.6), h * (0.75 - q * 0.6) + Math.sin(t * 2 + i) * 10, (1.6 + this.rnd(i, 5) * 2.2) * z, 0, 7); c.fill(); } c.globalAlpha = 1; }
    c.fillStyle = p.near;
    for (let x = -6; x < w + 8; x += 7 * z) { const k = this.rnd(Math.round(x), 9), gh = h * 0.05 + (12 + k * 26) * z, b = Math.sin(t * 1.1 + x * 0.03) * (3 + lv * 18) * z + (k - 0.5) * 14 * z; c.beginPath(); c.moveTo(x - 4 * z, h + 2); c.quadraticCurveTo(x, h - gh * 0.6, x + b, h - gh); c.quadraticCurveTo(x + 4 * z, h - gh * 0.5, x + 6 * z, h + 2); c.fill(); }
  }''')

ambient('Groove.dc.html','Groove','Familjen Grotesk, sans-serif','family=Familjen+Grotesk:wght@500;700','#ff5a36','#1b0d08','left: 0; top: 0; max-width: min(66cqw, 400px); box-sizing: border-box; padding: clamp(10px, 3cqh, 24px) clamp(12px, 3cqw, 28px); background: #ff5a36','''
  extra() { return {}; }
  draw(c, w, h, t, lv) {
    const s = this.state, ink = '#1b0d08', wide = w > h * 2.2, slim = h > w * 1.8, nook = !wide && !slim && h < 420;
    const R = wide ? Math.min(w * 0.42, h * 2.1) : slim ? w * 0.86 : nook ? h * 0.74 : Math.min(w, h) * 0.455, cx = wide ? w * 0.56 : slim ? w * 0.98 : w * 0.5, cy = wide ? R + h * 0.12 : slim ? h * 0.56 : nook ? h * 1.0 : h * 0.53;
    c.fillStyle = '#ff5a36'; c.fillRect(0, 0, w, h);
    const live = s.rec ? (this.mq.matches ? s.recS : t - this.t0) : 0, needle = slim ? Math.PI : -Math.PI / 2, tick = 0.021;
    this.spin = (this.spin || 0) + ((s.rec ? live * tick : 0) - (this.spin || 0)) * (s.rec ? 1 : 0.06);
    const nowM = this.now() + (new Date().getSeconds()) / 60, rot = needle - nowM / 1440 * Math.PI * 2 - this.spin + (this.mq.matches ? 0 : Math.sin(t * 0.35) * 0.012);
    c.fillStyle = ink; c.beginPath(); c.arc(cx, cy, R, 0, 7); c.fill();
    const label = R * 0.33, rings = 16, band = (R * 0.95 - label * 1.08) / (rings + 3.2);
    c.strokeStyle = '#3c241b'; c.lineWidth = 1;
    for (let i = 0; i <= rings; i++) { c.beginPath(); c.arc(cx, cy, R * 0.95 - (i + 2.7) * band, 0, 7); c.stroke(); }
    let bd = 16, bi = null;
    const pr = this.px === undefined ? 0 : Math.hypot(this.px - cx, this.py - cy), pa = Math.atan2((this.py || 0) - cy, (this.px || 0) - cx);
    const place = (e) => ({ rr: e.d === 0 ? R * 0.95 - 1.4 * band : R * 0.95 - (e.d + 2.7) * band, n: Math.ceil(e.secs || 6), a0: rot + e.m / 1440 * Math.PI * 2 });
    const shown = s.entries.filter((e) => e.d <= rings);
    if (pr > label && pr < R) shown.forEach((e) => { const p = place(e); let da = pa - (p.a0 - p.n * tick / 2); da = Math.atan2(Math.sin(da), Math.cos(da)); const dist = Math.hypot(Math.max(0, Math.abs(da) - p.n * tick / 2) * p.rr, Math.max(0, Math.abs(pr - p.rr) - band * (e.d ? 0.4 : 1.2))); if (dist < bd) { bd = dist; bi = e.id; } });
    const col = (m) => m < 300 || m >= 1290 ? '#ffffff' : m < 720 ? '#ffd02e' : m < 1050 ? '#ff8a5c' : '#ff9ccb';
    const cut = (e, a, rr, amp, hot) => { c.lineCap = 'butt'; c.lineWidth = Math.max(1.5, rr * tick * 0.6); c.strokeStyle = hot ? '#ffffff' : col(e.m); c.beginPath(); c.moveTo(cx + Math.cos(a) * (rr - amp), cy + Math.sin(a) * (rr - amp)); c.lineTo(cx + Math.cos(a) * (rr + amp), cy + Math.sin(a) * (rr + amp)); c.stroke(); };
    shown.forEach((e) => { const p = place(e), hot = e.id === bi, g = e.d === 0 ? 1.25 : hot ? 0.95 : 0.42; c.globalAlpha = hot || e.d === 0 ? 1 : 0.95 - e.d * 0.03; for (let i = 0; i < p.n; i++) cut(e, p.a0 - i * tick, p.rr, band * g * (0.35 + 0.65 * this.rnd(e.id * 31 + i, 2)), hot); });
    c.globalAlpha = 1; this.hit2 = bi;
    if (s.rec) for (let i = 0; i < live; i += 0.25) cut({ m: 0 }, needle - (live - i) * tick * 1, R * 0.95 - 1.4 * band, band * 1.25 * (0.2 + 0.8 * this.voice(this.t0 + i)), false);
    c.fillStyle = '#ffb3d6'; c.beginPath(); c.arc(cx, cy, label * (1 + lv * 0.07), 0, 7); c.fill();
    const lx = slim ? Math.max(0, cx - label) : 0;
    c.fillStyle = ink; c.textAlign = 'center'; c.textBaseline = 'middle';
    if (!wide && !slim) { c.font = '700 ' + label * 0.5 + 'px "Familjen Grotesk", sans-serif'; c.fillText(this.time(Math.floor(nowM)).replace(/ .M/, ''), cx, cy - label * 0.36); }
    c.beginPath(); c.arc(cx, cy, label * 0.09, 0, 7); c.fillStyle = '#ff5a36'; c.fill();
    const nx = cx + Math.cos(needle) * R, ny = cy + Math.sin(needle) * R, nl = R * 0.13;
    c.strokeStyle = '#ffffff'; c.lineCap = 'round'; c.lineWidth = Math.max(4, R * 0.016); c.beginPath(); c.moveTo(cx + Math.cos(needle) * (R * 1.03), cy + Math.sin(needle) * (R * 1.03)); c.lineTo(nx - Math.cos(needle) * nl * (1 + lv * 0.25), ny - Math.sin(needle) * nl * (1 + lv * 0.25)); c.stroke();
  }''')

ambient('LoudClock.dc.html','Loud clock','Figtree, sans-serif','family=Figtree:wght@500;600','{{ ground }}','{{ ink }}','left: 0; right: 0; bottom: 0; padding: 6px clamp(14px, 4cqmin, 32px) clamp(8px, 2.6cqmin, 22px); display: flex; flex-wrap: wrap; gap: 0 14px; align-items: baseline; background: {{ ground }}','''
  extra() { const r = this.state.rec, e = this.state.hot; return { ground: r ? '#ff9ad5' : '#2a0d3d', ink: r ? '#2a0d3d' : '#ff9ad5' }; }
  draw(c, w, h, t, lv) {
    const F = ['111101101101111', '110010010010111', '111001111100111', '111001111001111', '101101111001001', '111100111001111', '111100111101111', '111001001001001', '111101111101111', '111101111001111'];
    const s = this.state, d = new Date(), a = s.rec ? Math.floor(s.recS / 60) : (d.getHours() % 12 || 12), b = s.rec ? s.recS % 60 : d.getMinutes();
    const dig = [Math.floor(a / 10), a % 10, Math.floor(b / 10), b % 10];
    this.mix = (this.mix || 0) + ((s.rec ? 1 : 0) - (this.mix || 0)) * 0.2;
    const bg = s.rec ? '#ff9ad5' : '#2a0d3d', fg = s.rec ? '#2a0d3d' : '#ff9ad5';
    c.fillStyle = bg; c.fillRect(0, 0, w, h);
    const pad = Math.max(14, Math.min(w, h) * 0.04), foot = Math.min(76, Math.max(38, h * 0.12)), W = w - pad * 2, H = h - pad - foot, stack = H > W * 0.95, cols = stack ? 2 : 4, rows = stack ? 2 : 1, g = Math.max(8, Math.min(w, h) * 0.028), mid = stack ? 0 : g * 1.6;
    const N = cols * 3, M = rows * 5, amp = lv * 3.4;
    const near = (p, i, n) => p === undefined ? 0 : 2.2 * Math.exp(-Math.pow((p - (i + 0.5) / n) * 5, 2));
    const mk = (n, k, p) => { const v = Array.from({ length: n }, (_, i) => 1 + 0.1 * Math.sin(t * 0.6 + i * k) + (s.rec ? 0 : near(p, i, n)) + amp * Math.pow(0.5 + 0.5 * Math.sin(t * (3 + k) + i * (1.7 + k)), 3)); return v; };
    const cw = mk(N, 0.9, this.px === undefined ? undefined : (this.px - pad) / W), rh = mk(M, 1.4, this.py === undefined ? undefined : (this.py - pad) / H);
    const sum = (x) => x.reduce((q, y) => q + y, 0), ux = (W - g * (cols - 1) - mid) / sum(cw), uy = (H - g * (rows - 1)) / sum(rh);
    const X = [pad], Y = [pad];
    for (let i = 0; i < N; i++) X.push(X[i] + cw[i] * ux + ((i + 1) % 3 === 0 ? g + (i === 5 ? mid : 0) : 0));
    for (let i = 0; i < M; i++) Y.push(Y[i] + rh[i] * uy + ((i + 1) % 5 === 0 ? g : 0));
    c.fillStyle = fg;
    dig.forEach((n, k) => { const ox = (k % cols) * 3, oy = Math.floor(k / cols) * 5; for (let y = 0; y < 5; y++) for (let x = 0; x < 3; x++) if (F[n][y * 3 + x] === '1') c.fillRect(X[ox + x] - 0.4, Y[oy + y] - 0.4, cw[ox + x] * ux + 0.8, rh[oy + y] * uy + 0.8); });
    if (!stack) { const q = g * 0.9, x = X[6] - g - mid / 2 + g / 2 - q / 2; c.fillRect(x, pad + H * 0.3, q, q + lv * H * 0.12); c.fillRect(x, pad + H * 0.66, q, q + lv * H * 0.12); }
  }''')

# ---------------- summoned
def desk(ground,inner,openkey): return f'''<div style="position: relative; height: 100vh; min-height: 560px; overflow: hidden; background: {ground}; font-family: Figtree, sans-serif">
<sc-if value="{{{{ shut }}}}" hint-placeholder-val="{{{{ false }}}}"><div style="position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 18px; padding: 24px; box-sizing: border-box; text-align: center">
<p style="margin: 0; font-size: 17px; color: {openkey}">The journal is closed. This is your desktop.</p>
<div style="display: flex; flex-wrap: wrap; justify-content: center; gap: 12px"><button onClick="{{{{ show }}}}" style="min-height: 48px; padding: 0 20px; border: 0; border-radius: 8px; background: #ffffff; color: #15171b; font: 600 16px Figtree, sans-serif; cursor: pointer">Open with Ctrl + Alt + O</button><button onClick="{{{{ record }}}}" style="min-height: 48px; padding: 0 20px; border: 2px solid {openkey}; border-radius: 8px; background: transparent; color: {openkey}; font: 600 16px Figtree, sans-serif; cursor: pointer">{{{{ talkLabel }}}}</button></div></div></sc-if>
{inner}
<sc-if value="{{{{ rec }}}}" hint-placeholder-val="{{{{ false }}}}"><div role="status" style="position: absolute; left: 50%; bottom: 24px; transform: translateX(-50%); display: flex; align-items: center; gap: 12px; padding: 12px 20px; border-radius: 99px; background: #15171b; color: #ffffff; font-size: 15px; white-space: nowrap; z-index: 9"><span aria-hidden="true" style="display: flex; align-items: center; gap: 3px; height: 20px">'''+''.join(f'<i class="bar" style="width: 3px; height: {h}px; border-radius: 2px; background: #ffffff; animation-delay: -{d}s"></i>' for h,d in [(8,.1),(14,.5),(20,.3),(11,.7),(17,.2),(9,.6)])+'''</span><span>Listening</span><span style="font-variant-numeric: tabular-nums">{{ recTime }}</span></div></sc-if>
</div>'''
SUM='''
  componentWillUnmount() { clearInterval(this.timer); clearTimeout(this.t3); clearTimeout(this.t4); }
  hide(ms) { this.setState({ leaving: true, sel: null, editId: null }); clearTimeout(this.t4); this.t4 = setTimeout(() => this.setState({ open: false, leaving: false, q: '' }), this.still() ? 0 : ms); }
  shared(ms) {
    const s = this.state, fl = s.entries.find((e) => e.id === s.flash);
    return { ...this.base(), up: s.open, shut: !s.open, talkLabel: s.rec ? 'Let go' : 'Hold to talk, Ctrl + Alt + K', show: () => this.setState({ open: true, leaving: false, flash: null }), hide: () => this.hide(ms),
      peek: !s.open && !!fl, peekText: fl ? fl.text : '', peekMeta: fl ? this.meta(fl) : '' };
  }'''
# Posters
out('Posters.dc.html','Poster wall','family=Anton&family=Bowlby+One&family=Caprasimo&family=Figtree:wght@400;500;600&family=Unbounded:wght@700&family=Young+Serif','''body{margin:0;background:#3d434e}a{color:#111}a:hover{color:#444}
input::placeholder{color:#55585f;opacity:1}
button:focus-visible,input:focus-visible,textarea:focus-visible{outline:4px solid #1f3bff;outline-offset:2px}
.p{transition:transform .35s cubic-bezier(.2,1.5,.4,1)}
.p:hover{transform:rotate(-1.6deg) scale(1.035);z-index:3}
@keyframes slap{from{transform:translate(var(--x),var(--y)) rotate(24deg) scale(.15)}70%{transform:rotate(-2.5deg) scale(1.04)}to{transform:none}}
@keyframes unslap{from{transform:none}to{transform:translate(var(--x),var(--y)) rotate(-20deg) scale(.1)}}
@keyframes grow{from{transform:scale(.3) rotate(-7deg)}to{transform:none}}
@keyframes sheet{from{transform:translateY(100%)}to{transform:none}}''',
desk('#3d434e','''<sc-if value="{{ peek }}" hint-placeholder-val="{{ false }}"><div role="status" style="position: absolute; right: 24px; bottom: 24px; width: 230px; min-height: 270px; box-sizing: border-box; padding: 18px; background: #ffd02e; color: #1c1206; display: flex; flex-direction: column; justify-content: space-between; gap: 20px; --x: 120%; --y: 120%; animation: slap .55s cubic-bezier(.2,.8,.2,1)"><p style="margin: 0; font-family: Caprasimo, serif; font-size: 27px; line-height: 1.02">{{ peekText }}</p><p style="margin: 0; font-size: 13px">{{ peekMeta }}</p></div></sc-if>
<sc-if value="{{ up }}" hint-placeholder-val="{{ true }}"><div style="position: absolute; inset: 0; overflow-y: auto; padding: 84px 16px 32px; box-sizing: border-box; scrollbar-width: none" ref="{{ wall }}">
<div style="display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); grid-auto-rows: 74px; grid-auto-flow: dense; gap: 12px; max-width: 1500px; margin: 0 auto">
<sc-for list="{{ posters }}" as="p" hint-placeholder-count="12"><button class="p" onClick="{{ p.pick }}" style="position: relative; overflow: hidden; grid-column: span {{ p.cs }}; grid-row: span {{ p.rs }}; min-width: 0; border: 0; border-radius: 0; padding: 14px; background: {{ p.bg }}; color: {{ p.ink }}; text-align: left; display: flex; flex-direction: column; justify-content: space-between; gap: 8px; cursor: pointer; --x: {{ p.x }}; --y: {{ p.y }}; animation: {{ p.anim }}">
<span style="position: relative; font-family: {{ p.font }}; font-size: {{ p.size }}; line-height: {{ p.lh }}; letter-spacing: {{ p.ls }}; overflow-wrap: break-word; hyphens: manual; min-width: 0; max-width: 100%">{{ p.text }}</span>
<span style="position: relative; font: 500 13px Figtree, sans-serif">{{ p.when }}</span>
</button></sc-for>
</div>
<sc-if value="{{ none }}" hint-placeholder-val="{{ false }}"><p style="margin: 60px 0; text-align: center; font-size: 22px; color: #ffffff">No poster has those words.</p></sc-if>
</div>
<div style="position: absolute; top: 0; left: 0; right: 0; display: flex; gap: 8px; padding: 16px; z-index: 4; pointer-events: none"><input aria-label="Search entries" placeholder="Search" value="{{ q }}" onChange="{{ setQ }}" style="pointer-events: auto; flex: 1 1 0; min-width: 0; max-width: 360px; height: 52px; box-sizing: border-box; border: 0; border-radius: 0; background: #ffffff; padding: 0 16px; font: 500 17px Figtree, sans-serif; color: #15171b; margin-right: auto"><button onClick="{{ record }}" style="pointer-events: auto; height: 52px; padding: 0 20px; border: 0; background: #ff4a2b; color: #1a0502; font: 600 17px Figtree, sans-serif; cursor: pointer">{{ recLabel }}</button><button onClick="{{ hide }}" style="pointer-events: auto; height: 52px; padding: 0 20px; border: 0; background: #15171b; color: #ffffff; font: 600 17px Figtree, sans-serif; cursor: pointer">Close</button></div>
<sc-if value="{{ big }}" hint-placeholder-val="{{ false }}"><div style="position: absolute; inset: 0; z-index: 6; background: {{ one.bg }}; color: {{ one.ink }}; transform-origin: {{ origin }}; animation: grow .42s cubic-bezier(.2,1.1,.3,1); display: flex; flex-direction: column; gap: 20px; padding: clamp(20px, 4vw, 56px); box-sizing: border-box; overflow-y: auto">
<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 8px 12px; font-size: 16px; font-weight: 500"><span style="margin-right: auto">{{ one.day }}, {{ one.meta }}</span>
<sc-if value="{{ one.reading }}" hint-placeholder-val="{{ true }}"><button onClick="{{ one.edit }}" style="height: 48px; padding: 0 20px; border: 2px solid {{ one.ink }}; background: transparent; color: {{ one.ink }}; font: 600 16px Figtree, sans-serif; cursor: pointer">Edit</button></sc-if><sc-if value="{{ one.editing }}" hint-placeholder-val="{{ false }}"><button onClick="{{ one.save }}" style="height: 48px; padding: 0 20px; border: 2px solid {{ one.ink }}; background: {{ one.ink }}; color: {{ one.bgc }}; font: 600 16px Figtree, sans-serif; cursor: pointer">Save</button></sc-if><button onClick="{{ back }}" style="height: 48px; padding: 0 20px; border: 2px solid {{ one.ink }}; background: transparent; color: {{ one.ink }}; font: 600 16px Figtree, sans-serif; cursor: pointer">Back to the wall</button></div>
<sc-if value="{{ one.reading }}" hint-placeholder-val="{{ true }}"><p style="margin: auto 0; font-family: {{ one.font }}; font-size: {{ one.huge }}; line-height: {{ one.lh }}; letter-spacing: {{ one.ls }}; overflow-wrap: break-word; text-wrap: balance">{{ one.text }}</p></sc-if>
<sc-if value="{{ one.editing }}" hint-placeholder-val="{{ false }}"><textarea aria-label="Entry text" value="{{ draft }}" onChange="{{ setDraft }}" style="flex: 1 1 240px; width: 100%; box-sizing: border-box; padding: 16px; border: 2px solid {{ one.ink }}; border-radius: 0; background: #ffffff; color: #15171b; font: 500 clamp(22px, 3vw, 36px)/1.3 Figtree, sans-serif"></textarea></sc-if>
</div></sc-if>
</sc-if>''','#ffffff'),SUM+'''
  wall = (n) => { this.box = n; if (n && !this.ro) { this.ro = new ResizeObserver(() => this.forceUpdate()); this.ro.observe(n); this.fc = {}; if (document.fonts) { const again = () => { this.fc = {}; this.forceUpdate(); }; document.fonts.ready.then(again); document.fonts.addEventListener('loadingdone', again); } } };
  fit(text, font, w, h, lh) {
    const key = text + font + Math.round(w) + h;
    this.fc = this.fc || {};
    if (this.fc[key]) return this.fc[key];
    const c = this.mc || (this.mc = document.createElement('canvas').getContext('2d'));
    c.font = '100px ' + font;
    const ws = text.split(' ').map((x) => c.measureText(x).width / 100), sp = c.measureText(' ').width / 100;
    let f = 13;
    for (let z = 13; z <= 76; z++) {
      let lines = 1, x = 0, ok = true;
      for (const v of ws) { const k = v * z * 1.03; if (k > w) { ok = false; break; } if (x && x + sp * z + k > w) { lines++; x = k; } else x += (x ? sp * z : 0) + k; }
      if (!ok || lines * z * lh > h) break;
      f = z;
    }
    return (this.fc[key] = f);
  }
  look(e) {
    const C = [['#ff8fc4', '#5a0a1e'], ['#1b2a8f', '#ffd02e'], ['#ffd02e', '#1c1206'], ['#0c6b4f', '#ffc9e0'], ['#ff4a2b', '#1f0503'], ['#dfe3ff', '#1f2fc4'], ['#5b1230', '#ffb08a'], ['#8fd6ff', '#0c2a52'], ['#f4f4f6', '#e0301a']];
    const F = [['Caprasimo, serif', 1, '-0.02em', 1], ['Anton, sans-serif', 1.06, '0', 1.2], ['"Bowlby One", sans-serif', 1.02, '-0.02em', 0.76], ['"Young Serif", serif', 1.04, '-0.03em', 0.98], ['Unbounded, sans-serif', 1.08, '-0.05em', 0.7]];
    const c = C[(e.id * 4 + 2) % 9], f = F[(e.id * 3 + 1) % 5], n = e.text.length, G = ['', 'radial-gradient(circle at 100% 100%, SH 0 34%, transparent 34.4%)', '', 'linear-gradient(115deg, transparent 0 62%, SH 62.3%)', 'radial-gradient(circle at 88% 6%, SH 0 26%, transparent 26.4%)'];
    const g = G[(e.id * 2 + 1) % 5], sh = 'color-mix(in srgb, ' + c[0] + ' 84%, ' + c[1] + ')';
    return { bgc: c[0], bg: (g ? g.replace('SH', sh) + ', ' : '') + c[0], ink: c[1], font: f[0], lh: f[1], ls: f[2], k: f[3], cs: n > 58 ? 2 : 1, rs: n > 130 ? 6 : 3 };
  }
  renderVals() {
    const s = this.state, b = this.shared(620), list = this.sorted().filter((e) => this.hit(e));
    const W = Math.min(1500, (this.box ? this.box.clientWidth : window.innerWidth) - 32), N = Math.max(1, Math.floor((W + 12) / 162)), cw = (W - 12 * (N - 1)) / N;
    const posters = list.map((e, i) => { const l = this.look(e), cs = Math.min(N, l.cs);
      return { ...l, cs, text: e.text, when: this.dayName(e.d) + ', ' + this.time(e.m), size: this.fit(e.text, l.font, cs * cw + (cs - 1) * 12 - 30, l.rs * 86 - 12 - 60, l.lh) + 'px', x: (60 - i % 6 * 9) + 'vw', y: '90vh',
        anim: s.leaving ? 'unslap .38s cubic-bezier(.6,0,.9,.4) ' + Math.min(i, 16) * 14 + 'ms both' : 'slap .6s cubic-bezier(.2,.8,.2,1) ' + Math.min(i, 18) * 32 + 'ms backwards',
        pick: (ev) => this.setState({ sel: e.id, origin: ev.clientX + 'px ' + ev.clientY + 'px' }) }; });
    const o = s.entries.find((e) => e.id === s.sel), l = o ? this.look(o) : {};
    return { ...b, wall: this.wall, posters, none: !posters.length, big: !!o, origin: s.origin || '50% 50%', back: () => this.setState({ sel: null, editId: null }),
      one: o ? { ...this.row(o), ...l, huge: 'clamp(30px, ' + Math.min(13, 92 / Math.sqrt(o.text.length) * l.k) + 'vmax, 190px)' } : {} };
  }''')

# Receipt
out('Receipt.dc.html','Receipt','family=Figtree:wght@400;500;600&family=Martian+Mono:wdth,wght@75..112.5,400;75..112.5,600','''body{margin:0;background:#2f6bff}a{color:#111}a:hover{color:#444}
input::placeholder{color:#5e6068;opacity:1}
button:focus-visible,input:focus-visible,textarea:focus-visible{outline:3px solid #2f6bff;outline-offset:1px}
.zig{-webkit-mask:conic-gradient(from -45deg at bottom,#0000,#000 1deg 89deg,#0000 90deg) 50%/14px 100%;mask:conic-gradient(from -45deg at bottom,#0000,#000 1deg 89deg,#0000 90deg) 50%/14px 100%}
.ln{transition:background-size .3s cubic-bezier(.2,.8,.2,1);background:linear-gradient(#ffe14d,#ffe14d) 0 50%/0 100% no-repeat}
.it:hover .ln,.it:focus-within .ln{background-size:100% 100%}
.it button{opacity:0}.it:hover button,.it:focus-within button{opacity:1}
@media(hover:none){.it button{opacity:1}}
@keyframes print{from{transform:translateY(-100%)}}
@keyframes tear{0%{transform:none}18%{transform:rotate(-2.5deg) translateY(6px)}100%{transform:rotate(16deg) translate(18vw,120vh)}}''',
desk('#2f6bff','''<sc-if value="{{ peek }}" hint-placeholder-val="{{ false }}"><div role="status" style="position: absolute; top: 0; right: clamp(12px, 8vw, 120px); width: min(330px, 88vw); overflow: hidden; padding-bottom: 10px"><div style="background: #fbfbfd; color: #17181c; padding: 26px 22px 20px; font-family: 'Martian Mono', monospace; font-size: 13px; line-height: 1.6; animation: print .9s steps(14)"><p style="margin: 0 0 8px">{{ peekMeta }}</p><p style="margin: 0">{{ peekText }}</p></div></div></sc-if>
<sc-if value="{{ up }}" hint-placeholder-val="{{ true }}"><div style="position: absolute; top: 0; bottom: 0; left: 50%; width: min(440px, 94vw); transform: translateX(-50%)">
<div style="height: 100%; display: flex; flex-direction: column; transform-origin: 0 0; animation: {{ paper }}">
<div style="flex: 0 1 auto; min-height: 0; overflow-y: auto; background: #fbfbfd; color: #17181c; font-family: 'Martian Mono', monospace; font-size: 13px; line-height: 1.6; padding: 30px 26px 0; scrollbar-width: none">
<h1 style="margin: 0 0 4px; font-size: 27px; line-height: 1.15; font-weight: 600; letter-spacing: -0.06em">Things you said</h1>
<p style="margin: 0 0 18px; color: #555860">{{ range }}</p>
<div style="display: flex; gap: 8px; margin-bottom: 8px"><input aria-label="Search entries" placeholder="Search" value="{{ q }}" onChange="{{ setQ }}" style="flex: 1 1 0; min-width: 0; height: 46px; box-sizing: border-box; border: 0; border-bottom: 2px dashed #17181c; border-radius: 0; background: transparent; padding: 0; font: 400 14px 'Martian Mono', monospace; color: #17181c"><button onClick="{{ record }}" style="height: 46px; padding: 0 14px; border: 0; background: #17181c; color: #ffffff; font: 600 13px 'Martian Mono', monospace; cursor: pointer">{{ recLabel }}</button></div>
<sc-for list="{{ days }}" as="d" hint-placeholder-count="3"><section style="padding: 18px 0 16px; border-bottom: 2px dashed #17181c">
<h2 style="margin: 0 0 12px; font-size: 15px; font-weight: 600; display: flex; justify-content: space-between"><span>{{ d.name }}</span><span>{{ d.num }}</span></h2>
<div style="display: flex; flex-direction: column; gap: 14px"><sc-for list="{{ d.rows }}" as="r" hint-placeholder-count="3"><article class="it">
<div style="display: flex; align-items: center; gap: 10px; color: #555860; font-size: 12px; min-height: 28px"><span style="margin-right: auto">{{ r.left }}</span>
<sc-if value="{{ r.reading }}" hint-placeholder-val="{{ true }}"><button onClick="{{ r.edit }}" style="min-height: 44px; margin: -8px 0; padding: 0 8px; border: 0; background: transparent; color: #1d4fd8; font: 600 12px 'Martian Mono', monospace; cursor: pointer">Edit</button></sc-if><sc-if value="{{ r.editing }}" hint-placeholder-val="{{ false }}"><button onClick="{{ r.save }}" style="min-height: 44px; margin: -8px 0; padding: 0 8px; border: 0; background: transparent; color: #1d4fd8; font: 600 12px 'Martian Mono', monospace; cursor: pointer">Save</button></sc-if><span style="font-variant-numeric: tabular-nums">{{ r.right }}</span></div>
<sc-if value="{{ r.reading }}" hint-placeholder-val="{{ true }}"><p style="margin: 0"><span class="ln">{{ r.text }}</span></p></sc-if><sc-if value="{{ r.editing }}" hint-placeholder-val="{{ false }}"><textarea aria-label="Entry text" value="{{ draft }}" onChange="{{ setDraft }}" rows="5" style="width: 100%; box-sizing: border-box; padding: 8px; border: 2px solid #17181c; border-radius: 0; background: #ffffff; color: #17181c; font: 400 13px/1.6 'Martian Mono', monospace"></textarea></sc-if>
</article></sc-for></div>
<div style="margin-top: 16px; display: flex; justify-content: space-between; font-weight: 600"><span>Said</span><span>{{ d.total }}</span></div>
<div aria-hidden="true" style="margin-top: 12px; height: 38px; display: flex; gap: 2px; overflow: hidden"><sc-for list="{{ d.code }}" as="b" hint-placeholder-count="20"><i style="flex: none; width: {{ b.w }}; background: #17181c"></i></sc-for></div>
</section></sc-for>
<sc-if value="{{ none }}" hint-placeholder-val="{{ false }}"><p style="margin: 28px 0">Nothing on this receipt has those words.</p></sc-if>
<button onClick="{{ hide }}" style="position: sticky; bottom: 0; width: 100%; min-height: 50px; margin-top: 14px; border: 0; background: #fbfbfd; color: #17181c; font: 600 14px 'Martian Mono', monospace; cursor: pointer">Tear off to close</button>
</div>
<div class="zig" aria-hidden="true" style="flex: none; height: 9px; background: #fbfbfd; transform: scaleY(-1)"></div>
</div></div></sc-if>''','#ffffff'),SUM+'''
  renderVals() {
    const s = this.state, b = this.shared(640), days = [];
    this.sorted().filter((e) => this.hit(e)).forEach((e) => {
      let g = days[days.length - 1];
      if (!g || g.d !== e.d) { g = { d: e.d, name: e.d === 0 ? 'Today' : this.date(e.d, { weekday: 'long' }), num: this.date(e.d, { month: 'short', day: 'numeric' }), rows: [], sum: 0, code: [] }; days.push(g); }
      g.rows.push({ ...this.row(e), left: this.time(e.m) + ' ' + e.kind, right: e.secs ? e.secs + 's' : '-' }); g.sum += e.secs;
      for (let i = 0; i < Math.max(4, e.secs * 2); i++) g.code.push({ w: 1 + Math.floor(this.rnd(e.id * 9 + i, 1) * 4) + 'px' });
    });
    days.forEach((g) => { g.total = g.sum + 's'; });
    return { ...b, days, none: !days.length, range: this.date(34, { month: 'short', day: 'numeric' }) + ' to ' + this.date(0, { month: 'short', day: 'numeric' }) + ', newest first', paper: s.leaving ? 'tear .62s cubic-bezier(.5,0,.9,.5) both' : 'print 1.1s steps(26)' };
  }''')

# Lens
out('Lens.dc.html','Lens','family=Figtree:wght@400;500;600&family=Schibsted+Grotesk:wght@400;500;600','''body{margin:0;background:#b9c4bd}a{color:#d9ffe6}a:hover{color:#fff}
input::placeholder{color:#a5d6bb;opacity:1}
button:focus-visible,input:focus-visible,textarea:focus-visible{outline:3px solid #ffffff;outline-offset:-3px}
.r{transition:height .16s ease-out,font-size .16s ease-out,color .16s,opacity .2s}
@keyframes part{0%{clip-path:inset(50% 50%)}35%{clip-path:inset(49.8% 0)}100%{clip-path:inset(0)}}
@keyframes shutx{0%{clip-path:inset(0)}65%{clip-path:inset(49.8% 0)}100%{clip-path:inset(50% 50%)}}
@keyframes peekx{0%{clip-path:inset(0 50%)}100%{clip-path:inset(0)}}''',
desk('#b9c4bd','''<sc-if value="{{ peek }}" hint-placeholder-val="{{ false }}"><div role="status" style="position: absolute; left: 0; right: 0; bottom: 12%; background: #043a2d; color: #ffffff; padding: 16px 24px; font-family: 'Schibsted Grotesk', sans-serif; font-size: clamp(20px, 3vw, 38px); line-height: 1.15; letter-spacing: -0.02em; text-align: center; animation: peekx .45s cubic-bezier(.2,.8,.2,1)">{{ peekText }}</div></sc-if>
<sc-if value="{{ up }}" hint-placeholder-val="{{ true }}"><div style="position: absolute; inset: 0; background: #043a2d; color: #9ce0bb; font-family: 'Schibsted Grotesk', sans-serif; display: flex; flex-direction: column; animation: {{ blind }}">
<div style="display: flex; align-items: center; padding: 0 clamp(12px, 2vw, 28px); font-family: Figtree, sans-serif"><input aria-label="Search entries" placeholder="Search" value="{{ q }}" onChange="{{ setQ }}" style="flex: 1 1 0; min-width: 0; height: 56px; border: 0; background: transparent; padding: 0; font: 500 18px 'Schibsted Grotesk', sans-serif; color: #ffffff"><button onClick="{{ record }}" style="height: 56px; padding: 0 16px; border: 0; background: transparent; color: #ffffff; font: 600 16px 'Schibsted Grotesk', sans-serif; cursor: pointer">{{ recLabel }}</button><button onClick="{{ hide }}" style="height: 56px; padding: 0 0 0 16px; border: 0; background: transparent; color: #ffffff; font: 600 16px 'Schibsted Grotesk', sans-serif; cursor: pointer">Close</button></div>
<div ref="{{ list }}" onPointerMove="{{ track }}" onPointerDown="{{ track }}" style="flex: 1 1 0; min-height: 0; overflow: hidden; touch-action: none; padding-bottom: 10px; cursor: default">
<sc-for list="{{ rows }}" as="r" hint-placeholder-count="20"><article class="r" style="height: {{ r.h }}; font-size: {{ r.fs }}; color: {{ r.ink }}; opacity: {{ r.o }}; background: {{ r.bg }}; display: flex; align-items: {{ r.al }}; gap: clamp(10px, 1.6vw, 24px); padding: 0 clamp(12px, 2vw, 28px); box-sizing: border-box; overflow: hidden; line-height: 1.12; letter-spacing: -0.02em">
<sc-if value="{{ r.far }}" hint-placeholder-val="{{ true }}"><button onClick="{{ r.go }}" onFocus="{{ r.go }}" style="flex: 1 1 0; min-width: 0; display: flex; align-items: baseline; gap: inherit; border: 0; padding: 0; background: transparent; color: inherit; font: inherit; letter-spacing: inherit; text-align: left; cursor: pointer; white-space: nowrap; overflow: hidden"><span style="flex: 0 0 6.4em; overflow: hidden">{{ r.when }}</span><span>{{ r.text }}</span></button></sc-if>
<sc-if value="{{ r.near }}" hint-placeholder-val="{{ false }}"><div style="flex: 1 1 0; min-width: 0; padding: 14px 0; display: flex; flex-direction: column; gap: 8px"><div style="display: flex; align-items: center; gap: 16px; font: 500 15px Figtree, sans-serif; letter-spacing: 0; min-height: 30px"><span>{{ r.day }}, {{ r.meta }}</span>
<sc-if value="{{ r.reading }}" hint-placeholder-val="{{ true }}"><button onClick="{{ r.edit }}" style="min-height: 44px; margin: -7px 0; padding: 0 10px; border: 0; background: transparent; color: #043a2d; font: 600 15px Figtree, sans-serif; text-decoration: underline; cursor: pointer">Edit</button></sc-if><sc-if value="{{ r.editing }}" hint-placeholder-val="{{ false }}"><button onClick="{{ r.save }}" style="min-height: 44px; margin: -7px 0; padding: 0 10px; border: 0; background: transparent; color: #043a2d; font: 600 15px Figtree, sans-serif; text-decoration: underline; cursor: pointer">Save</button></sc-if></div>
<sc-if value="{{ r.reading }}" hint-placeholder-val="{{ true }}"><p style="margin: 0; font-size: {{ r.bigfs }}; line-height: 1.1; font-weight: 500; letter-spacing: -0.03em; text-wrap: pretty">{{ r.text }}</p></sc-if><sc-if value="{{ r.editing }}" hint-placeholder-val="{{ false }}"><textarea aria-label="Entry text" value="{{ draft }}" onChange="{{ setDraft }}" rows="3" style="width: 100%; box-sizing: border-box; padding: 8px; border: 2px solid #043a2d; border-radius: 0; background: #ffffff; color: #043a2d; font: 500 20px/1.25 'Schibsted Grotesk', sans-serif; touch-action: auto"></textarea></sc-if></div></sc-if>
</article></sc-for>
<sc-if value="{{ none }}" hint-placeholder-val="{{ false }}"><p style="margin: 0; padding: 40px 28px; font-size: 32px; color: #ffffff">You haven’t said that yet.</p></sc-if>
</div>
</div></sc-if>''','#0b2a20'),SUM+'''
  list = (n) => { this.box = n; if (n && !this.H) { this.H = n.clientHeight - 10; this.W = n.clientWidth; this.ro = new ResizeObserver(() => { if (!this.box) return; this.H = this.box.clientHeight - 10; this.W = this.box.clientWidth; this.forceUpdate(); }); this.ro.observe(n); } };
  track = (ev) => {
    if (this.state.editId !== null || !this.box) return;
    const b = this.box.getBoundingClientRect(), hs = this.hs || [];
    let y = (ev.clientY - b.top) * (this.box.clientHeight / b.height || 1), i = 0;
    while (i < hs.length - 1 && y > hs[i]) { y -= hs[i]; i++; }
    if (i !== Math.floor(this.state.f)) this.setState({ f: i + 0.5 });
  };
  renderVals() {
    const s = this.state, b = this.shared(420), all = this.sorted().filter((e) => this.hit(e)), n = all.length, H = this.H || 720, W = this.W || 1280, f = Math.min(s.f, Math.max(0, n - 0.01)), cur = Math.floor(f);
    const len = n ? all[cur].text.length : 0, bigfs = Math.max(20, Math.min(76, Math.sqrt((W - 60) * H * 0.3 / Math.max(24, len) * 1.7))), per = Math.max(8, (W - 60) / (bigfs * 0.5));
    const focus = s.editId !== null ? 190 : Math.min(H * 0.6, 66 + Math.ceil(len / per + 0.25) * bigfs * 1.1), wt = all.map((_, i) => i === cur ? 0 : 1 + 2.6 * Math.exp(-Math.pow((i + 0.5 - f) / 2.4, 2))), sum = wt.reduce((a, x) => a + x, 0) || 1, cap = 58;
    const rows = all.map((e, i) => { const near = i === cur, h = near ? focus : Math.min(cap, wt[i] / sum * (H - focus));
      return { ...this.row(e), near, far: !near, h: h + 'px', fs: h * 0.74 + 'px', bigfs: bigfs + 'px', al: near ? 'flex-start' : 'center', ink: near ? '#043a2d' : '#9ce0bb', bg: near ? '#b9f5d0' : 'transparent', o: 1, when: this.dayName(e.d), go: () => this.setState({ f: i + 0.5, editId: null }) }; });
    this.hs = rows.map((r) => parseFloat(r.h));
    return { ...b, list: this.list, track: this.track, rows, none: !n, blind: s.leaving ? 'shutx .4s cubic-bezier(.6,0,.4,1) both' : 'part .6s cubic-bezier(.6,0,.2,1)' };
  }''')
