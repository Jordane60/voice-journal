import json
src=open('build2.py').read()
exec(src[:src.index("ambient('Meadow.dc.html'")])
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
A3='''
  cv = (n) => {
    this.el = n;
    if (!n) return;
    const pt = (ev) => { const b = n.getBoundingClientRect(), s = b.width / n.clientWidth || 1; return { x: (ev.clientX - b.left) / s, y: (ev.clientY - b.top) / s }; };
    const on = (k, f) => n.addEventListener(k, f, { passive: false });
    on('pointerdown', (ev) => { const p = pt(ev); this.px = p.x; this.py = p.y; this.last = performance.now() / 1000; this.dn = { ...p, sum: 0, at: this.last }; try { n.setPointerCapture(ev.pointerId); } catch (e) {} this.grab(p); });
    on('pointermove', (ev) => { const p = pt(ev), now = performance.now() / 1000; this.last = now; if (this.dn) { const dx = p.x - this.dn.x, dy = p.y - this.dn.y; this.dn.sum += Math.abs(dx) + Math.abs(dy); this.drag(p, dx, dy, Math.max(0.004, now - this.dn.at)); this.dn.x = p.x; this.dn.y = p.y; this.dn.at = now; } this.px = p.x; this.py = p.y; });
    const up = (ev) => { if (!this.dn) return; const p = pt(ev), d = this.dn; this.dn = null; this.last = performance.now() / 1000; if (d.sum < 8) this.tap(p); else this.drop(p); if (ev.pointerType === 'touch') this.px = undefined; };
    on('pointerup', up); on('pointercancel', up);
    on('pointerleave', () => { if (!this.dn) this.px = undefined; });
    on('wheel', (ev) => { ev.preventDefault(); this.last = performance.now() / 1000; this.wheel(Math.abs(ev.deltaX) > Math.abs(ev.deltaY) ? ev.deltaX : ev.deltaY); });
  };
  cap = (n) => { this.capEl = n; };
  grab() {} drag() {} drop() {} wheel(d) { this.acc = (this.acc || 0) + d; if (Math.abs(this.acc) > 60) { this.step(this.acc > 0 ? 1 : -1); this.acc = 0; } }
  tap() { this.frame(performance.now() / 1000); this.setState({ pin: this.hit2 ?? null, editId: null }); }
  step(k) { const l = this.sorted(), i = l.findIndex((e) => e.id === this.state.pin); const j = i + k; this.last = performance.now() / 1000; this.setState({ editId: null, pin: j < 0 ? null : l[Math.min(l.length - 1, j)].id }); }
  componentDidMount() {
    this.mq = window.matchMedia('(prefers-reduced-motion: reduce)');
    this.loop = () => { this.raf = requestAnimationFrame(this.loop); this.fr = (this.fr || 0) + 1; const now = performance.now() / 1000; if (this.px === undefined && !this.state.rec && now - (this.last || now) > 4 && this.fr % 2) return; this.frame(now); };
    this.last = performance.now() / 1000;
    this.loop();
  }
  componentWillUnmount() { cancelAnimationFrame(this.raf); clearInterval(this.timer); clearTimeout(this.t3); }
  to(a, b, k) { return this.mq.matches ? b : a + (b - a) * (1 - Math.pow(1 - k, this.dt * 60)); }
  voice(t) { return Math.sin(t * 1.3) < -0.75 ? 0.04 : 0.2 + 0.8 * Math.abs(Math.sin(t * 7.3) * Math.sin(t * 3.1 + 1)); }
  mix(a, b, t) { const p = (h, i) => parseInt(h.slice(i, i + 2), 16), q = (i) => Math.round(p(a, i) + (p(b, i) - p(a, i)) * t).toString(16).padStart(2, '0'); return '#' + q(1) + q(3) + q(5); }
  lum(h) { const p = (i) => Math.pow(parseInt(h.slice(i, i + 2), 16) / 255, 2.2); return p(1) * 0.2126 + p(3) * 0.7152 + p(5) * 0.0722; }
  clock() { return this.state.hour === null ? this.now() : this.state.hour; }
  frame(now) {
    const el = this.el;
    if (!el) return;
    const w = el.clientWidth, h = el.clientHeight, k = Math.min(2, window.devicePixelRatio || 1);
    if (!w || !h) return;
    if (el.width !== Math.round(w * k) || el.height !== Math.round(h * k)) { el.width = Math.round(w * k); el.height = Math.round(h * k); }
    const t = this.mq.matches ? 0 : now;
    this.dt = Math.min(0.05, now - (this.pt0 || now)); this.pt0 = now;
    if (this.state.pin !== null && this.state.editId === null && this.px === undefined && now - this.last > 40) this.setState({ pin: null });
    this.lv = this.to(this.lv || 0, this.state.rec && !this.mq.matches ? this.voice(t) : 0, 0.16);
    this.live = this.state.rec ? now - this.t0 : 0;
    const c = el.getContext('2d');
    c.setTransform(k, 0, 0, k, 0, 0);
    this.hit2 = null; this.say = null;
    this.draw(c, w, h, t, this.lv);
    const hot = this.state.rec ? null : this.hit2;
    if (hot !== this.state.hot || this.say !== this.state.scrub) this.setState({ hot, scrub: this.say });
    el.style.cursor = this.dn && this.dn.sum > 8 ? 'grabbing' : hot !== null ? 'pointer' : this.over || 'default';
  }
  shown() { const s = this.state, by = (id) => id === null || id === undefined ? null : s.entries.find((x) => x.id === id); return s.rec ? null : (this.dn && this.dn.sum > 8 ? by(s.hot) : by(s.pin) || by(s.hot) || (s.scrub ? null : by(s.flash))); }
  place(box, max) {
    const n = this.capEl, e = this.shown(), len = e ? e.text.length : 24;
    if (!n) return;
    const S = n.style, W = Math.round(box.w);
    let f = max;
    while (f > 15 && Math.ceil(len * f * 0.5 / W + 0.35) * f * 1.22 > box.h - 40) f -= 1;
    const set = (k, v) => { if (S[k] !== v) S[k] = v; };
    set('left', Math.round(box.l) + 'px'); set('width', W + 'px');
    if (box.b !== undefined) { set('bottom', Math.round(box.b) + 'px'); set('top', 'auto'); } else { set('top', Math.round(box.t) + 'px'); set('bottom', 'auto'); }
    if (n.dataset.f !== String(f)) { n.dataset.f = String(f); S.setProperty('--fs', f + 'px'); }
  }
  shell() {
    const s = this.state, L = {
      half: ['Half', [50, 0, 50, 100], [0, 0, 50, 100], [50, 0, 0, 0]],
      corner: ['Corner', [62, 52, 38, 48], [0, 0, 62, 100], [62, 0, 38, 52]],
      strip: ['Strip', [0, 75, 100, 25], [0, 0, 50, 75], [50, 0, 50, 75]],
      column: ['Column', [79, 0, 21, 100], [0, 0, 45, 100], [45, 0, 34, 100]],
      full: ['Full', [0, 0, 100, 100], [0, 0, 0, 100], [100, 0, 0, 100]] };
    if (window.innerWidth < 700) { L.half.splice(1, 3, [0, 42, 100, 58], [0, 0, 100, 42], [0, 0, 0, 0]); L.corner.splice(1, 3, [30, 52, 70, 48], [0, 0, 100, 52], [0, 52, 30, 48]); L.strip.splice(1, 3, [0, 68, 100, 32], [0, 0, 100, 68], [0, 0, 0, 0]); L.column.splice(1, 3, [38, 0, 62, 100], [0, 0, 38, 100], [0, 0, 0, 0]); L.full.splice(1, 3, [0, 0, 100, 100], [0, 0, 0, 0], [0, 0, 0, 0]); }
    const box = (b) => ({ l: b[0] + '%', t: b[1] + '%', w: b[2] + '%', h: b[3] + '%', o: b[2] && b[3] ? 1 : 0 }), c = L[s.lay], e = this.shown(), b = this.base();
    if (this.capId !== (e ? e.id : null)) { this.capId = e ? e.id : null; this.flip = !this.flip; }
    const editing = !!e && s.editId === e.id;
    return { ...b, cv: this.cv, cap: this.cap, tile: box(c[1]), n1: box(c[2]), n2: box(c[3]),
      lays: Object.keys(L).map((k) => ({ name: L[k][0], on: s.lay === k, bg: s.lay === k ? '#f2f3f5' : 'transparent', ink: s.lay === k ? '#15171b' : '#c3c8d1', pick: () => this.setState({ lay: k }) })),
      capTop: s.rec ? b.recTime : e ? this.dayName(e.d) + ', ' + this.time(e.m) : s.scrub || this.date(0, { weekday: 'long', month: 'long', day: 'numeric' }),
      capText: e ? e.text : '', reading: !!e && !editing, editing, canEdit: !!e && e.id === s.pin && !editing, capAnim: (this.flip ? 'rise' : 'risen') + ' .45s cubic-bezier(.2,.8,.2,1)',
      navs: s.rec ? [] : [{ name: 'Earlier entry', d: 'M14.5 5.5 8 12l6.5 6.5', go: () => this.step(1) }, { name: 'Later entry', d: 'M9.5 5.5 16 12l-6.5 6.5', go: () => this.step(-1) }],
      edit: () => this.setState({ editId: e.id, draft: e.text }), save: () => this.setState((q) => ({ editId: null, entries: q.entries.map((x) => x.id === q.editId ? { ...x, text: q.draft } : x) })),
      hour: this.clock(), hourName: this.time(this.clock()), setHour: (ev) => this.setState({ hour: +ev.target.value }) };
  }
'''
CORE=CORE.replace("f: 3.5 }","f: 0, pin: null, hour: null, scrub: null, pal: 0 }").replace("hot: null, flash: null, editId: null }","hot: null, pin: null, flash: null, editId: null }")
def ambient3(name,title,face,fonts,ground,ink,js,hour=False,extra=''):
    nb=lambda n,ws:f'<div aria-hidden="true" style="{WIN}left: {{{{ {n}.l }}}}; top: {{{{ {n}.t }}}}; width: {{{{ {n}.w }}}}; height: {{{{ {n}.h }}}}; opacity: {{{{ {n}.o }}}}"><div style="height: 100%; box-sizing: border-box; overflow: hidden; border-radius: 8px; background: #1d2026; padding: 24px; display: flex; flex-direction: column; gap: 14px">{lines(ws).replace("#3a3f49","#2d313a")}</div></div>'
    tod='<label style="display: flex; align-items: center; gap: 10px; height: 44px">Time of day<input type="range" min="0" max="1439" value="{{ hour }}" onChange="{{ setHour }}" style="width: 130px; accent-color: #f2f3f5"><span style="width: 66px; font-variant-numeric: tabular-nums">{{ hourName }}</span></label>' if hour else ''
    out(name,title,fonts+'&family=Figtree:wght@500;600','''body{margin:0;background:#101216}a{color:#c3c8d1}a:hover{color:#fff}
@media (max-width:480px){[aria-label="Tile shape"] button{padding:0 8px!important}[aria-label="Tile shape"]~button{padding:0 12px!important}}
button:focus-visible,input:focus-visible,textarea:focus-visible{outline:3px solid #8fb4ff;outline-offset:-2px;border-radius:6px}
.q{opacity:0;transition:opacity .25s}.tile:hover .q,.tile:focus-within .q{opacity:1}
@media(hover:none){.q{opacity:1}}
.cap *{pointer-events:none}.tile:hover .cap button,.cap:focus-within button,.cap textarea{pointer-events:auto}
@media(hover:none){.cap button{pointer-events:auto}}
@keyframes rise{from{opacity:0;transform:translateY(7px)}to{opacity:1;transform:none}}
@keyframes risen{from{opacity:0;transform:translateY(7px)}to{opacity:1;transform:none}}''',
f'''<div style="height: 100vh; min-height: 520px; box-sizing: border-box; background: #101216; font-family: Figtree, sans-serif; display: flex; flex-direction: column">
<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 0 14px; padding: 6px 10px 2px; color: #c3c8d1; font-size: 14px; font-weight: 500">
<div role="group" aria-label="Tile shape" style="display: flex; margin-right: auto"><sc-for list="{{{{ lays }}}}" as="l" hint-placeholder-count="5"><button onClick="{{{{ l.pick }}}}" aria-pressed="{{{{ l.on }}}}" style="height: 44px; padding: 0 13px; border: 0; border-radius: 6px; background: {{{{ l.bg }}}}; color: {{{{ l.ink }}}}; font: 500 14px Figtree, sans-serif; cursor: pointer">{{{{ l.name }}}}</button></sc-for></div>
{tod}
<button onClick="{{{{ record }}}}" style="height: 44px; padding: 0 18px; border: 0; border-radius: 6px; background: #f2f3f5; color: #15171b; font: 600 14px Figtree, sans-serif; cursor: pointer">{{{{ recLabel }}}}</button>
</div>
<div style="position: relative; overflow: hidden; flex: 1 1 0; min-height: 0; margin: 0 5px 5px">
{nb('n1',[34,62,48,0,70,56,66,30,0,44,58,72,40,64,22])}
{nb('n2',[42,70,55,28,0,60,48,66])}
<div style="{WIN}left: {{{{ tile.l }}}}; top: {{{{ tile.t }}}}; width: {{{{ tile.w }}}}; height: {{{{ tile.h }}}}"><section class="tile" aria-label="{title}" style="position: relative; height: 100%; overflow: hidden; border-radius: 8px; background: {ground}">
<canvas ref="{{{{ cv }}}}" aria-hidden="true" style="position: absolute; inset: 0; width: 100%; height: 100%; display: block; touch-action: none"></canvas>
<div class="cap" ref="{{{{ cap }}}}" style="position: absolute; pointer-events: none; color: {ink}; transition: color .5s">
<div style="display: flex; align-items: center; min-height: 32px; white-space: nowrap; font-size: 14px; font-weight: 500; font-variant-numeric: tabular-nums"><span aria-live="polite" style="margin-right: 6px">{{{{ capTop }}}}</span><sc-for list="{{{{ navs }}}}" as="n" hint-placeholder-count="2"><button class="q" onClick="{{{{ n.go }}}}" aria-label="{{{{ n.name }}}}" style="flex: none; width: 29px; height: 44px; margin: -6px 0; padding: 0; border: 0; background: transparent; color: inherit; cursor: pointer; display: grid; place-items: center"><svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="{{{{ n.d }}}}"></path></svg></button></sc-for><sc-if value="{{{{ canEdit }}}}" hint-placeholder-val="{{{{ false }}}}"><button class="q" onClick="{{{{ edit }}}}" style="height: 44px; margin: -6px 0; padding: 0 5px; border: 0; background: transparent; color: inherit; font: 600 14px Figtree, sans-serif; cursor: pointer">Edit</button></sc-if><sc-if value="{{{{ editing }}}}" hint-placeholder-val="{{{{ false }}}}"><button onClick="{{{{ save }}}}" style="height: 44px; margin: -6px 0; padding: 0 8px; border: 0; background: transparent; color: inherit; font: 600 14px Figtree, sans-serif; text-decoration: underline; cursor: pointer">Save</button></sc-if></div>
<sc-if value="{{{{ reading }}}}" hint-placeholder-val="{{{{ false }}}}"><p style="margin: 2px 0 0; font-family: {face}; font-size: var(--fs, 20px); line-height: 1.22; text-wrap: pretty; animation: {{{{ capAnim }}}}">{{{{ capText }}}}</p></sc-if>
<sc-if value="{{{{ editing }}}}" hint-placeholder-val="{{{{ false }}}}"><textarea aria-label="Entry text" value="{{{{ draft }}}}" onChange="{{{{ setDraft }}}}" rows="4" style="width: 100%; box-sizing: border-box; padding: 8px 10px; border: 0; border-radius: 6px; background: #ffffff; color: #15171b; font: 500 16px/1.35 Figtree, sans-serif"></textarea></sc-if>
</div>
{extra}
</section></div>
</div>
</div>''',A3+js+'''
  renderVals() { return { ...this.shell(), ...this.extra() }; }''')

GSW='''<div class="q" role="group" aria-label="Record colour" style="position: absolute; left: 8px; top: 4px; display: flex"><sc-for list="{{ sw }}" as="x" hint-placeholder-count="5"><button onClick="{{ x.pick }}" aria-label="{{ x.name }}" aria-pressed="{{ x.on }}" style="width: 32px; height: 44px; padding: 0; border: 0; background: transparent; display: grid; place-items: center; cursor: pointer"><span style="display: grid; place-items: center; width: 20px; height: 20px; border-radius: 50%; background: {{ x.g }}; box-shadow: 0 0 0 1px #ffffff66, 0 0 0 3px {{ x.ring }}"><i style="width: 9px; height: 9px; border-radius: 50%; background: {{ x.v }}"></i></span></button></sc-for></div>'''
ambient3('Groove2.dc.html','Groove','Familjen Grotesk, sans-serif','family=Familjen+Grotesk:wght@500;700','{{ ground }}','{{ ink }}','''
  PAL = [
    { name: 'Tangerine', g: '#ff5a36', i: '#1b0d08', v: '#1b0d08', l: '#ffb3d6', n: '#ffffff', t: ['#ffffff', '#ffd02e', '#ff9a70', '#ff9ccb'] },
    { name: 'Fog', g: '#d5dbe1', i: '#16181c', v: '#1a1c21', l: '#ff5a36', n: '#f4f5f7', t: ['#ffffff', '#ffc83d', '#ff8a68', '#a5b9ff'] },
    { name: 'Cobalt', g: '#2747ea', i: '#ffffff', v: '#0b1033', l: '#ffd84d', n: '#ffffff', t: ['#ffffff', '#ffd84d', '#ff9d7d', '#93b2ff'] },
    { name: 'Moss', g: '#1f4a39', i: '#eaf6e6', v: '#091711', l: '#c9f26b', n: '#ffffff', t: ['#ffffff', '#ffe27a', '#ffab86', '#8fe0c0'] },
    { name: 'Cherry', g: '#17181c', i: '#f3f3f5', v: '#a5142f', l: '#ffd9e2', n: '#ffffff', t: ['#ffffff', '#ffdf9a', '#ffb39c', '#ffc2da'] }];
  extra() { const p = this.PAL[this.state.pal]; return { ground: p.g, ink: p.i, sw: this.PAL.map((x, i) => ({ name: x.name, g: x.g, v: x.v, on: i === this.state.pal, ring: i === this.state.pal ? p.i : 'transparent', pick: () => this.setState({ pal: i }) })) }; }
  N = 28; tk = 0.032;
  geo(w, h) {
    const pad = Math.max(16, Math.min(32, Math.min(w, h) * 0.045));
    if (w > h * 1.05 && h < 430 && w < h * 2.2) { const R = Math.min(h * 0.43, w * 0.3); return { R, cx: w - R * 1.36, cy: h * 0.47, P: [1.06, -0.86], s: 0.24, cap: { l: pad, w: w - pad * 2, b: pad * 0.6, h: h * 0.3 }, mf: 20, soft: 1 }; }
    if (w > h * 1.25) { const R = h * 0.455, cx = w - R * 1.36; return { R, cx, cy: h * 0.5, P: [1.06, -0.86], s: 0.24, cap: { l: pad * 1.2, w: cx - R - pad * 2.6, b: pad, h: h * 0.7 }, mf: 38 }; }
    if (w < 330) { const R = w * 0.4; return { R, cx: w * 0.46, cy: R + 56, P: [1.06, -0.86], s: 0.24, cap: { l: pad, w: w - pad * 2, b: pad * 0.8, h: h - R * 2 - 40 }, mf: 23, soft: 1 }; }
    const R = Math.max(Math.min(w, h) * 0.3, Math.min(w * 0.43, (h - 176) / 2)), m = Math.min(34, h * 0.05);
    return { R, cx: w * 0.47, cy: R + m, P: [1.04, -0.86], s: 0.24, cap: { l: pad, w: w - pad * 2, b: pad * 0.8, h: h - R * 1.5 - m }, mf: 28, soft: 1 };
  }
  T(e) { return Math.max(0, e.d + (Math.max(760, this.now()) - e.m) / 1440); }
  len(e) { return Math.ceil(e.secs || 6); }
  T0(e) { return this.T(e) + this.len(e) * this.tk / 6.2832; }
  rad(p) { return this.G.Ro - this.G.band * (1.3 + Math.max(-0.5, p)); }
  stylus(r) { const G = this.G, a = Math.acos(Math.max(-1, Math.min(1, (G.D * G.D + r * r - G.L * G.L) / (2 * G.D * r)))), x = G.base + a, y = G.base - a, d = (q) => Math.abs(Math.atan2(Math.sin(q - G.s), Math.cos(q - G.s))); return d(x) < d(y) ? x : y; }
  wrap(a) { return Math.atan2(Math.sin(a), Math.cos(a)); }
  near(p) { return this.sorted().filter((e) => e.d < this.N).reduce((b, e) => !b || Math.abs(this.T(e) - p) < Math.abs(this.T(b) - p) ? e : b, null); }
  grab(p) { const G = this.G; this.vel = 0; this.mode = null; if (!G || this.state.rec) return; if (Math.hypot(p.x - this.sx, p.y - this.sy) < 34) this.mode = 'arm'; else if (Math.hypot(p.x - G.cx, p.y - G.cy) < G.R) this.mode = 'disc'; }
  drag(p, dx, dy, dt) {
    const G = this.G;
    if (!this.mode || !this.dn || this.dn.sum < 8) return;
    this.free = true;
    if (this.state.pin !== null) this.setState({ pin: null, editId: null });
    if (this.mode === 'arm') { this.p = Math.max(0, Math.min(this.N - 0.5, (G.Ro - Math.hypot(p.x - G.cx, p.y - G.cy)) / G.band - 1.3)); return; }
    const a = this.wrap(Math.atan2(p.y - G.cy, p.x - G.cx) - Math.atan2(p.y - dy - G.cy, p.x - dx - G.cx));
    this.turn(a); this.vel = (this.vel || 0) * 0.6 + a / dt * 0.4;
  }
  turn(a) { const q = this.p - a / 6.2832; if (q < 0 || q > this.N - 0.5) a *= 0.2; this.phi += a; this.p = Math.max(-0.08, Math.min(this.N - 0.4, this.p - a / 6.2832)); }
  drop() { if (this.mode === 'arm') this.settle(); else if (this.mode === 'disc') { this.coast = true; if (performance.now() / 1000 - this.last > 0.1) this.vel = 0; } this.mode = null; }
  settle() { this.free = false; this.coast = false; const e = this.near(this.p); this.play = 0; this.setState({ pin: this.p < 0.04 || !e ? null : e.id }); }
  draw(c, w, h, t, lv) {
    const s = this.state, tau = 6.2832, P = this.PAL[s.pal], G = this.G = this.geo(w, h), q = this.cur || (this.cur = { ...P });
    ['g', 'i', 'v', 'l', 'n'].forEach((k) => { if (q[k] !== P[k]) { q['_' + k] = (q['_' + k] || 0) + 0.06; q[k] = q['_' + k] >= 1 || this.mq.matches ? P[k] : this.mix(q[k], P[k], 0.16); if (q[k] === P[k] || q['_' + k] >= 1) q['_' + k] = 0; } });
    const { R, cx, cy } = G;
    G.Ro = R * 0.965; G.lab = R * 0.33; G.band = (G.Ro - G.lab * 1.14) / (this.N + 1.8);
    const px = G.P[0] * R, py = G.P[1] * R; G.D = Math.hypot(px, py); G.base = Math.atan2(py, px); G.L = Math.hypot(px - Math.cos(G.s) * R * 0.9, py - Math.sin(G.s) * R * 0.9);
    if (this.p === undefined) { this.p = 0; this.ap = 0; this.phi = this.stylus(this.rad(0)); }
    const pin = s.pin === null ? null : s.entries.find((e) => e.id === s.pin);
    if (pin && this.was !== pin.id) this.play = 0;
    this.was = pin ? pin.id : null;
    if (s.rec) { this.free = this.coast = false; this.p = this.to(this.p, 0, 0.2); this.ap = this.to(this.ap, 0, 0.14); const aim = this.stylus(this.rad(0)) + this.live * this.tk; this.phi += this.wrap(aim - this.phi) * (this.live > 0.8 || this.mq.matches ? 1 : 0.2); }
    else if (this.free) { if (this.coast) { this.turn(this.vel * this.dt); this.vel *= Math.pow(0.965, this.dt * 60); if (Math.abs(this.vel) < 0.9 || this.mq.matches) this.settle(); } this.ap = this.to(this.ap, this.p, 0.35); }
    else {
      const e = pin && pin.d < this.N ? pin : null, want = e ? this.T0(e) : 0;
      const off = Math.abs(this.wrap(this.stylus(this.rad(want)) - tau * want + (e ? this.play * this.tk : 0) - this.phi));
      if (e && off < 0.03) this.play = this.mq.matches ? this.len(e) : Math.min(this.len(e), this.play + this.dt * 2.2);
      this.p = want; this.ap = this.to(this.ap, want, 0.1);
      this.phi += this.wrap(this.stylus(this.rad(want)) - tau * want + (e ? this.play * this.tk : 0) - this.phi) * (this.mq.matches ? 1 : 0.085);
    }
    const seek = Math.min(1, Math.abs(this.ap - this.p) * 1.5) || (this.mode === 'arm' ? 1 : 0); this.lift = this.to(this.lift || 0, this.mode === 'arm' ? 1 : seek, 0.2);
    c.fillStyle = q.g; c.fillRect(0, 0, w, h);
    const disc = (r) => { c.beginPath(); c.arc(cx, cy, r, 0, 7); };
    c.fillStyle = this.mix(q.g, '#000000', 0.16); c.beginPath(); c.arc(cx + R * 0.012, cy + R * 0.022, R * 1.004, 0, 7); c.fill();
    c.fillStyle = q.v; disc(R); c.fill();
    const lite = this.lum(q.v) > 0.05;
    c.lineWidth = 0.7;
    for (let r = G.Ro - G.band * 0.2, i = 0; r > G.lab * 1.1; r -= Math.max(1.7, G.band * 0.31), i++) { c.strokeStyle = i % 2 ? 'rgba(255,255,255,.045)' : 'rgba(0,0,0,.3)'; disc(r); c.stroke(); }
    const sh = c.createConicGradient(-0.95 + Math.sin(t * 0.25) * 0.02, cx, cy), al = lite ? 0.26 : 0.17;
    [[0, 0], [0.045, al], [0.075, al * 0.35], [0.1, al * 0.75], [0.17, 0], [0.5, 0], [0.545, al * 0.85], [0.58, al * 0.25], [0.61, al * 0.5], [0.68, 0], [1, 0]].forEach(([o, a]) => sh.addColorStop(o, 'rgba(255,255,255,' + a + ')'));
    c.fillStyle = sh; c.beginPath(); c.arc(cx, cy, G.Ro, 0, 7); c.arc(cx, cy, G.lab * 1.1, 0, 7, true); c.fill();
    c.strokeStyle = 'rgba(255,255,255,.16)'; c.lineWidth = 1; disc(R - 0.5); c.stroke();
    let bd = 13, bi = null;
    const over = this.px !== undefined && !this.dn, hr = over ? Math.hypot(this.px - cx, this.py - cy) : 0, ha = over ? Math.atan2(this.py - cy, this.px - cx) : 0, list = s.entries.filter((e) => e.d < this.N);
    if (hr > G.lab * 1.1 && hr < R && !s.rec) list.forEach((e) => { const T = this.T0(e), n = this.len(e) * this.tk, da = this.wrap(ha - (this.phi + tau * T - n / 2)), r = this.rad(T), g = Math.hypot(Math.max(0, Math.abs(da) - n / 2) * r, (hr - r) * 1.2); if (g < bd) { bd = g; bi = e.id; } });
    const tone = (m) => P.t[m < 300 || m >= 1290 ? 0 : m < 720 ? 1 : m < 1050 ? 2 : 3];
    c.lineCap = 'round';
    const bar = (a, r, amp, col, wd) => { c.strokeStyle = col; c.lineWidth = wd; const x = Math.cos(a), y = Math.sin(a); c.beginPath(); c.moveTo(cx + x * (r - amp), cy + y * (r - amp)); c.lineTo(cx + x * (r + amp), cy + y * (r + amp)); c.stroke(); };
    const sub = R > 190 ? 2 : 1;
    let under = null;
    list.forEach((e) => {
      const T = this.T0(e), n = this.len(e), on = pin && pin.id === e.id, hot = e.id === bi, r = this.rad(T), big = this.to((this.sz || (this.sz = {}))[e.id] ?? 0, on ? 1 : hot ? 0.6 : 0, 0.14);
      this.sz[e.id] = big;
      const amp = Math.max(G.band * (0.52 + big * 1.15), e.d === 0 ? G.band * 1.15 : 0), wd = Math.max(1.1, r * this.tk / sub * 0.5);
      if (this.free && this.p >= this.T(e) - 0.035 && this.p <= T + 0.035) under = e.id;
      for (let i = 0; i < n * sub; i++) { const k = i / sub, a = this.phi + tau * T - k * this.tk, lit = on ? (k <= this.play ? 1 : 0.5) : hot || under === e.id ? 1 : e.d === 0 ? 0.95 : 0.62; c.globalAlpha = lit; bar(a, r, amp * (0.2 + 0.8 * this.rnd(e.id * 31 + i, 2)) * (0.45 + 0.55 * Math.sin((k + 0.5) / n * Math.PI)), tone(e.m), wd); }
    });
    c.globalAlpha = 1;
    if (s.rec) { const r = this.rad(0), a0 = this.stylus(r); for (let k = 0; k < this.live; k += 1 / 3) bar(a0 + (this.live - k) * this.tk, r, G.band * 1.6 * (0.14 + 0.86 * this.voice(this.t0 + k)), P.t[0], Math.max(1.2, r * this.tk / 3 * 0.5)); }
    if (this.mode === 'arm' || this.free) { this.hit2 = under; const n = new Date(2026, 11, 26, 0, Math.max(760, this.now())); n.setMinutes(n.getMinutes() - Math.max(0, this.p) * 1440); this.say = n.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' }) + (this.mode === 'arm' ? '' : ', ' + n.toLocaleTimeString('en-US', { hour: 'numeric' })); }
    else this.hit2 = bi;
    c.fillStyle = q.l; disc(G.lab); c.fill();
    const li = this.lum(q.l) > 0.25 ? '#1b0d08' : '#ffffff';
    c.strokeStyle = li; c.globalAlpha = 0.18; c.lineWidth = 1; disc(G.lab * 0.94); c.stroke(); c.globalAlpha = 1;
    c.fillStyle = li; c.textAlign = 'center'; c.textBaseline = 'middle';
    if (G.lab > 46) {
      const txt = this.date(0, { weekday: 'long' }) + '  ' + this.date(0, { month: 'long', day: 'numeric' }), fs = Math.max(9.5, G.lab * 0.115); c.font = '500 ' + fs + 'px "Familjen Grotesk", sans-serif';
      const wide = [...txt].map((x) => c.measureText(x).width / (G.lab * 0.8)), all = wide.reduce((a, b) => a + b, 0); let a = this.phi - this.stylus(this.rad(0)) - 1.5708 - all / 2;
      [...txt].forEach((x, i) => { a += wide[i] / 2; c.save(); c.translate(cx + Math.cos(a) * G.lab * 0.8, cy + Math.sin(a) * G.lab * 0.8); c.rotate(a + 1.5708); c.fillText(x, 0, 0); c.restore(); a += wide[i] / 2; });
    }
    if (cx + G.lab < w + 4 && cy + G.lab * 0.2 < h) { c.font = '700 ' + G.lab * 0.4 + 'px "Familjen Grotesk", sans-serif'; c.fillText(this.time(this.now()).replace(/ .M/, ''), cx, cy - G.lab * 0.33); }
    c.fillStyle = q.g; disc(G.lab * 0.075); c.fill();
    const rr = this.rad(this.ap), sa = this.stylus(rr), X = cx + Math.cos(sa) * rr, Y = cy + Math.sin(sa) * rr, AX = cx + px, AY = cy + py; this.sx = X; this.sy = Y;
    const near = this.px !== undefined && Math.hypot(this.px - X, this.py - Y) < 34; this.over = near || (hr && hr < R) ? 'grab' : null; if (near && !this.dn) this.hit2 = null;
    const ang = Math.atan2(Y - AY, X - AX), aw = Math.max(3.5, R * 0.018), lf = 3 + this.lift * 9, arm = (ox, oy, col, col2) => {
      c.save(); c.translate(ox, oy); c.strokeStyle = col; c.fillStyle = col; c.lineCap = 'round'; c.lineWidth = aw;
      c.beginPath(); c.moveTo(AX - Math.cos(ang) * R * 0.16, AY - Math.sin(ang) * R * 0.16); c.lineTo(X - Math.cos(ang) * R * 0.09, Y - Math.sin(ang) * R * 0.09); c.stroke();
      c.lineWidth = aw * 3; c.lineCap = 'butt'; c.beginPath(); c.moveTo(AX - Math.cos(ang) * R * 0.2, AY - Math.sin(ang) * R * 0.2); c.lineTo(AX - Math.cos(ang) * R * 0.11, AY - Math.sin(ang) * R * 0.11); c.stroke();
      c.beginPath(); c.arc(AX, AY, R * 0.05, 0, 7); c.fill();
      c.translate(X, Y); c.rotate(ang + 0.3); c.fillStyle = col2; c.beginPath(); c.roundRect(-R * 0.125, -R * 0.03, R * 0.125, R * 0.06, R * 0.012); c.fill(); c.restore(); };
    c.globalAlpha = 0.28; arm(lf * 0.5, lf, '#000000', '#000000'); c.globalAlpha = 1; arm(0, -this.lift * 2, q.n, near || this.mode === 'arm' ? q.l : q.n);
    c.fillStyle = q.v; c.beginPath(); c.arc(AX, AY, R * 0.02, 0, 7); c.fill();
    this.place(G.cap, G.mf);
    if (G.soft && this.capEl) { const y = this.top = this.to(this.top ?? h, this.capEl.offsetTop, 0.18); if (y < cy + R + 14) { const f = Math.min(110, R * 0.42), gr = c.createLinearGradient(0, y - f, 0, y + 8), rgb = (a) => q.g + Math.round(a * 255).toString(16).padStart(2, '0'); for (let i = 0; i <= 8; i++) { const k = i / 8; gr.addColorStop(k, rgb(k * k * (3 - 2 * k))); } c.fillStyle = gr; c.fillRect(0, y - f, w, h - y + f); } }
  }''',extra=GSW)

SKY='''
  sky() {
    const K = [[0, '#141a45', '#1c2660', '#17405a', '#0b3b39', '#f3efd9'], [320, '#1d2259', '#2d3377', '#1e4a63', '#0d4640', '#f3efd9'], [400, '#ffc0a8', '#f0a2a0', '#86a986', '#1f6b4f', '#fff0a6'], [540, '#9ad6f0', '#a5dcd0', '#5db07c', '#13664a', '#fff6bf'], [1000, '#8fcff0', '#9cd6c9', '#54a874', '#125f46', '#fff6bf'], [1090, '#ffa37e', '#e8837f', '#6f8f78', '#17564a', '#ffe08a'], [1170, '#5a46b4', '#7651b0', '#3b6d79', '#0f4d4b', '#ff8d63'], [1290, '#1b1f55', '#262c6e', '#1b4560', '#0c403d', '#f3efd9'], [1440, '#141a45', '#1c2660', '#17405a', '#0b3b39', '#f3efd9']];
    this.hm = this.hm === undefined ? this.clock() : this.to(this.hm, this.clock(), 0.12);
    const m = this.hm, i = Math.max(1, K.findIndex((k) => k[0] >= m)), a = K[i - 1], b = K[i], q = (m - a[0]) / (b[0] - a[0] || 1);
    return [1, 2, 3, 4, 5].map((j) => this.mix(a[j], b[j], q));
  }
  inkFor(sky) { return this.lum(sky) > 0.3 ? '#0d2740' : '#ffffff'; }
'''
ambient3('Meadow2.dc.html','Meadow','Gloock, serif','family=Gloock','#8fd0ef','{{ ink }}',SKY+'''
  extra() { return { ink: this.inkC || '#0d2740' }; }
  drag(p, dx) { this.free = true; this.off = Math.max(-30, Math.min(this.maxOff + 30, this.off + dx)); this.vel = (this.vel || 0) * 0.5 + dx * 0.5; if (this.state.pin !== null && this.dn.sum > 8) this.setState({ pin: null, editId: null }); }
  drop() { }
  wheel(d) { this.free = true; this.off = Math.max(0, Math.min(this.maxOff, this.off + d)); }
  flower(c, r, e, open, hot) {
    const m = e.m, kind = !e.secs ? 4 : m < 300 || m >= 1290 ? 0 : m < 720 ? 1 : m < 1050 ? 2 : 3, tau = 6.2832;
    const ring = (n, len, wid, col, a0, tip) => { c.fillStyle = col; for (let i = 0; i < n; i++) { c.save(); c.rotate(a0 + i / n * tau); c.scale(1, open); c.beginPath(); c.moveTo(0, 0); c.bezierCurveTo(-wid * 1.25, -len * 0.35, -wid, -len * tip, 0, -len); c.bezierCurveTo(wid, -len * tip, wid * 1.25, -len * 0.35, 0, 0); c.fill(); c.restore(); } };
    const dot = (q, col) => { c.fillStyle = col; c.beginPath(); c.arc(0, 0, q, 0, 7); c.fill(); };
    const seeds = (n, q, z, col) => { c.fillStyle = col; for (let i = 0; i < n; i++) { const a = i * 2.39996, d = Math.sqrt((i + 0.5) / n) * q; c.beginPath(); c.arc(Math.cos(a) * d, Math.sin(a) * d, z, 0, 7); c.fill(); } };
    if (kind === 4) { for (let i = 5; i >= 0; i--) for (const s of [-1, 1]) { c.save(); c.translate(s * r * 0.13, -r * 0.95 + i * r * 0.32); c.rotate(s * 0.42); c.fillStyle = s < 0 ? '#e2bd6b' : '#f3dca0'; c.beginPath(); c.ellipse(s * r * 0.06, 0, r * 0.115, r * 0.27, 0, 0, 7); c.fill(); c.strokeStyle = '#f3dca0'; c.lineWidth = Math.max(0.8, r * 0.035); c.beginPath(); c.moveTo(s * r * 0.06, -r * 0.2); c.lineTo(s * r * 0.16, -r * 0.66); c.stroke(); c.restore(); } }
    else if (kind === 0) { ring(8, r, r * 0.2, '#c9d3f2', 0.39, 0.8); ring(8, r, r * 0.19, '#ffffff', 0, 0.8); dot(r * 0.2, '#ffd02e'); seeds(9, r * 0.14, r * 0.03, '#c98a00'); }
    else if (kind === 1) { ring(12, r, r * 0.17, '#f0a800', 0.26, 0.92); ring(12, r * 0.94, r * 0.16, '#ffd02e', 0, 0.92); dot(r * 0.34, '#7a2a12'); seeds(24, r * 0.27, r * 0.032, '#e0862e'); }
    else if (kind === 2) { for (let i = 0; i < 4; i++) { c.save(); c.rotate(i * 1.5708 + 0.5); c.scale(1, open); c.fillStyle = i % 2 ? '#ff4a2b' : '#e03417'; c.beginPath(); c.moveTo(0, 0); c.bezierCurveTo(-r * 0.95, -r * 0.2, -r * 0.8, -r * 1.02, -r * 0.2, -r * 0.94); c.quadraticCurveTo(0, -r * 0.86, r * 0.2, -r * 0.94); c.bezierCurveTo(r * 0.8, -r * 1.02, r * 0.95, -r * 0.2, 0, 0); c.fill(); c.fillStyle = '#4a0f18'; c.beginPath(); c.ellipse(0, -r * 0.27, r * 0.15, r * 0.2, 0, 0, 7); c.fill(); c.restore(); } dot(r * 0.17, '#a9c46c'); for (let i = 0; i < 12; i++) { const a = i / 12 * tau; c.fillStyle = '#2a0a10'; c.beginPath(); c.arc(Math.cos(a) * r * 0.27, Math.sin(a) * r * 0.27, r * 0.035, 0, 7); c.fill(); } }
    else { for (let i = 0; i < 8; i++) { c.save(); c.rotate(i / 8 * tau); c.scale(1, open); c.fillStyle = i % 2 ? '#ff9ccf' : '#f57ebb'; c.beginPath(); c.moveTo(0, 0); c.lineTo(-r * 0.3, -r * 0.82); c.quadraticCurveTo(-r * 0.2, -r * 1.02, -r * 0.09, -r * 0.92); c.quadraticCurveTo(0, -r * 1.05, r * 0.09, -r * 0.92); c.quadraticCurveTo(r * 0.2, -r * 1.02, r * 0.3, -r * 0.82); c.closePath(); c.fill(); c.strokeStyle = '#d95b9d'; c.lineWidth = Math.max(0.7, r * 0.03); c.beginPath(); c.moveTo(0, -r * 0.3); c.lineTo(0, -r * 0.68); c.stroke(); c.restore(); } dot(r * 0.21, '#ffd84d'); seeds(10, r * 0.15, r * 0.028, '#b8741a'); }
  }
  draw(c, w, h, t, lv) {
    const s = this.state, [sky, far, mid, near, sun] = this.sky(), z = Math.max(0.6, Math.min(1.45, Math.min(h / 450, w / 340))), ink = this.inkFor(sky), nightly = Math.max(0, 1 - this.lum(sky) * 9);
    if (ink !== this.inkC) { this.inkC = ink; this.setState({}); }
    if (this.off === undefined) this.off = 0;
    c.fillStyle = sky; c.fillRect(0, 0, w, h);
    if (nightly > 0) { c.fillStyle = '#ffffff'; for (let i = 0; i < 46; i++) { c.globalAlpha = nightly * (0.35 + 0.4 * Math.abs(Math.sin(t * 0.5 + i * 2.1))) * (0.4 + this.rnd(i, 7) * 0.6); c.beginPath(); c.arc(this.rnd(i, 3) * w, this.rnd(i, 4) * h * 0.62, 0.7 + this.rnd(i, 5) * 1.1, 0, 7); c.fill(); } c.globalAlpha = 1; }
    const m = this.hm, dn = m > 330 && m < 1230 ? (m - 330) / 900 : ((m + 1440 - 1230) % 1440) / 540, sr = Math.min(w * 0.23, h * 0.2), sx = w * (0.16 + 0.68 * dn), sy = h * 0.62 - Math.sin(dn * Math.PI) * h * 0.26 + sr * 0.2;
    const cb = this.shown() && this.capEl ? Math.min(h * 0.75, this.capEl.offsetTop + this.capEl.offsetHeight + 8) : 0; this.sunY = this.to(this.sunY ?? sy, Math.max(sy, cb + sr), 0.14);
    c.fillStyle = sun; c.beginPath(); c.arc(sx, this.sunY, sr, 0, 7); c.fill();
    const hill = (col, base, amp, par, k) => { c.fillStyle = col; c.beginPath(); c.moveTo(0, h); for (let x = 0; x <= w + 12; x += 12) { const u = (x - this.off * par) / (240 * z); c.lineTo(x, h * base - (Math.sin(u + k) * 0.6 + Math.sin(u * 0.43 + k * 2) * 0.4) * amp * h); } c.lineTo(w, h); c.fill(); };
    hill(far, 0.72, 0.05, 0.08, 1); hill(mid, 0.82, 0.045, 0.2, 4);
    const list = this.sorted(), gap = 47 * z, mar = Math.min(w * 0.13, 62 * z), live = this.make = this.to(this.make || 0, s.rec ? 1 : 0, 0.08);
    const xs = []; let run = 0; list.forEach((e, i) => { if (i) run += gap * (e.d !== list[i - 1].d ? 1.12 : 0.8); xs.push(run); });
    this.maxOff = Math.max(0, run - w + mar * 2);
    const pi = s.pin === null ? -1 : list.findIndex((e) => e.id === s.pin);
    if (s.rec) { this.off = this.to(this.off, 0, 0.1); this.free = false; }
    else if (pi >= 0) { const x = w - mar - xs[pi] + this.off; if (this.lastPin !== s.pin) this.free = false; if (!this.free && (x < w * 0.16 || x > w - mar * 0.8)) this.goal = Math.max(0, Math.min(this.maxOff, xs[pi] - w * 0.55 + mar)); if (!this.free && this.goal !== undefined) this.off = this.to(this.off, this.goal, 0.09); }
    else if (this.free && !this.dn) { this.vel = (this.vel || 0) * 0.94; this.off += this.vel; if (this.off < 0) this.off = this.to(this.off, 0, 0.2); if (this.off > this.maxOff) this.off = this.to(this.off, this.maxOff, 0.2); if (this.px === undefined && t - this.last > 25) this.free = false; }
    else if (!this.dn && !this.free) this.off = this.to(this.off, 0, 0.05);
    if (this.lastPin !== s.pin) this.goal = undefined;
    this.lastPin = s.pin;
    const pad = Math.max(16, Math.min(34, Math.min(w, h) * 0.05)), strip = h < 240;
    this.place({ l: pad, t: pad * 0.6, w: Math.min(w - pad * 2, strip ? w * 0.5 : 620), h: strip ? h * 0.55 : h * 0.42 }, strip ? 21 : Math.min(36, Math.max(20, w * 0.05)));
    const capB = this.capEl ? this.capEl.offsetTop + this.capEl.offsetHeight : 60, tall = this.tall = this.to(this.tall ?? h * 0.5, Math.max(h * 0.26, Math.min(h * 0.6, h - capB - 34 * z)), 0.09);
    const X = list.map((e, i) => w - mar - xs[i] + this.off - live * gap), H = (n) => tall * (0.3 + 0.7 * Math.pow(Math.min(1, n / 20), 0.8));
    let best = -1, bd = gap * 0.62; if (this.px !== undefined && !(this.dn && this.dn.sum > 8) && !s.rec && this.py > capB) X.forEach((x, i) => { const d = Math.abs(this.px - x); if (d < bd) { bd = d; best = i; } });
    const gust = (x) => (Math.sin(t * 0.75 - x * 0.006) * 0.6 + Math.sin(t * 1.7 - x * 0.013) * 0.25) * (0.05 + lv * 0.1) + 0.015;
    const stemC = this.mix(near, '#8fe08a', 0.34 - nightly * 0.1), leafC = this.mix(near, '#8fe08a', 0.2);
    const stem = (x, hg, sw, wd) => { const x1 = x + sw, y1 = h - hg, mx = x + sw * 0.15, my = h - hg * 0.5; c.fillStyle = stemC; c.beginPath(); c.moveTo(x - wd * 0.75, h + 2); c.quadraticCurveTo(mx - wd * 0.6, my, x1 - wd * 0.35, y1); c.lineTo(x1 + wd * 0.35, y1); c.quadraticCurveTo(mx + wd * 0.6, my, x + wd * 0.75, h + 2); c.fill(); return [x1, y1, Math.atan2(x1 - mx, my - y1)]; };
    const leaf = (x, y, a, l) => { c.save(); c.translate(x, y); c.rotate(a); c.fillStyle = leafC; c.beginPath(); c.moveTo(0, 0); c.bezierCurveTo(-l * 0.34, -l * 0.3, -l * 0.2, -l * 0.85, 0, -l); c.bezierCurveTo(l * 0.24, -l * 0.7, l * 0.22, -l * 0.25, 0, 0); c.fill(); c.restore(); };
    const order = list.map((_, i) => i).filter((i) => X[i] > -60 && X[i] < w + 60).sort((a, b) => list[b].secs - list[a].secs);
    order.forEach((i) => {
      const e = list[i], x = X[i], on = i === pi || i === best, g = (this.gr || (this.gr = {})), k = g[e.id] = this.to(g[e.id] ?? 0, on ? 1 : 0, 0.13), n = e.secs || 7;
      const born = this.born && this.born.id === e.id ? Math.min(1, Math.max(0.02, (performance.now() / 1000 - this.born.t) / 1.5)) : 1, op = born < 1 && !this.mq.matches ? 1 - Math.pow(1 - born, 3) * Math.cos(born * 7) : 1;
      const hg = H(n) * (0.93 + this.rnd(e.id, 3) * 0.14) + k * 12 * z, lean = this.px === undefined || on ? 0 : Math.max(0, 1 - Math.abs(this.px - x) / (110 * z)) * Math.sign(x - this.px) * 0.1, sw = (gust(x) + lean + (this.rnd(e.id, 8) - 0.5) * 0.07) * hg, r = (14.5 + Math.min(20, n) * 0.82) * z * (1 + k * 0.22);
      const [x1, y1, a] = stem(x, hg, sw, (3 + n * 0.05) * z), sd = i % 2 ? 1 : -1;
      if (e.secs) { leaf(x + sw * 0.1, h - hg * 0.4, sd * 0.95 + sw / hg, (17 + n * 0.5) * z); if (hg > 130 * z) leaf(x + sw * 0.2, h - hg * 0.56, -sd * 0.85 + sw / hg, 14 * z); }
      c.save(); c.translate(x1, y1); c.rotate(a * 1.2 + (this.rnd(e.id, 6) - 0.5) * 0.3); this.flower(c, r, e, Math.max(0.05, op)); c.restore();
    });
    if (best >= 0) this.hit2 = list[best].id;
    if (s.rec) { const x = w - mar, n = this.mq.matches ? s.recS : this.live, hg = H(n) * Math.min(1, 0.25 + n / 3), sw = gust(x) * hg, [x1, y1, a] = stem(x, hg, sw, 3.4 * z); if (n > 2) leaf(x, h - hg * 0.45, -0.9, Math.min(1, (n - 2) / 3) * 20 * z); c.save(); c.translate(x1, y1); c.rotate(a); const b = z * (1 + lv * 0.35 + Math.min(20, n) * 0.02), col = this.flowerTip(); c.fillStyle = col; c.beginPath(); c.ellipse(0, -9 * b, 5.2 * b, 10 * b, 0, 0, 7); c.fill(); c.fillStyle = stemC; c.beginPath(); c.moveTo(-6.5 * b, -8 * b); c.quadraticCurveTo(-5 * b, 3 * b, 0, 3 * b); c.quadraticCurveTo(5 * b, 3 * b, 6.5 * b, -8 * b); c.quadraticCurveTo(3 * b, -4 * b, 0, -9 * b); c.quadraticCurveTo(-3 * b, -4 * b, -6.5 * b, -8 * b); c.fill(); c.restore(); }
    if (nightly > 0.4 && !this.mq.matches) { c.fillStyle = '#ffe98a'; for (let i = 0; i < 9; i++) { c.globalAlpha = nightly * Math.pow(Math.max(0, Math.sin(t * 0.8 + i * 1.7)), 2); c.beginPath(); c.arc(w * this.rnd(i, 11) + Math.sin(t * 0.3 + i) * 26, h * (0.6 + 0.3 * this.rnd(i, 12)) + Math.cos(t * 0.4 + i * 2) * 14, 2 * z, 0, 7); c.fill(); } c.globalAlpha = 1; }
    const blades = (col, gap2, hi, ph, par) => { c.fillStyle = col; const o = (this.off * par) % gap2, b0 = Math.floor(this.off * par / gap2); for (let i = -2; i * gap2 < w + 20; i++) { const x = i * gap2 + o, q = this.rnd(i - b0, ph), gh = (hi * (0.45 + q * 0.75)) * z, b = (gust(x) * 0.9 + (this.rnd(i - b0, ph + 1) - 0.5) * 0.5) * gh, wd = (2.2 + q * 1.4) * z; c.beginPath(); c.moveTo(x - wd, h + 2); c.quadraticCurveTo(x - wd * 0.4 + b * 0.2, h - gh * 0.6, x + b, h - gh); c.quadraticCurveTo(x + wd * 0.9 + b * 0.2, h - gh * 0.5, x + wd, h + 2); c.fill(); } };
    const gl = strip ? 0.55 : 1; blades(this.mix(near, mid, 0.3), 6.5 * z, 62 * gl, 20, 1); blades(near, 5.5 * z, 42 * gl, 30, 1.06);
    if (this.free && (this.dn || Math.abs(this.vel || 0) > 0.6 || this.off > gap)) { const mid2 = X.reduce((b, x, i) => Math.abs(x - w / 2) < Math.abs(X[b] - w / 2) ? i : b, 0); this.say = this.dayName(list[mid2].d); }
    this.over = this.maxOff > 0 ? 'grab' : null;
  }
  flowerTip() { const m = this.now(); return m < 300 || m >= 1290 ? '#ffffff' : m < 720 ? '#ffd02e' : m < 1050 ? '#ff4a2b' : '#ff9ccf'; }''',hour=True)

ambient3('Tidewater.dc.html','Voice tide','Hanken Grotesk, sans-serif','family=Hanken+Grotesk:wght@500;600','#e4ebf8','{{ ink }}','''
  extra() {
    const s = this.state, e = this.shown(), n = s.entries.filter((x) => x.d === 0).length;
    const o = { ink: this.inkC || '#1b2150', sw: ['Squares', 'Water'].map((name, i) => ({ name, on: s.pal === i, bg: s.pal === i ? (this.inkC || '#1b2150') : 'transparent', fg: s.pal === i ? (this.inkC === '#ffffff' ? '#141b4d' : '#ffffff') : (this.inkC || '#1b2150'), pick: () => this.setState({ pal: i }) })) };
    if (!e) { o.reading = true; o.capText = s.rec ? 'Listening' : n + (n === 1 ? ' entry today' : ' entries today'); }
    return o;
  }
  drag(p, dx) { this.free = true; this.off = Math.max(-20, Math.min(this.maxOff + 20, (this.off || 0) + dx)); this.vel = (this.vel || 0) * 0.5 + dx * 0.5; if (this.state.pin !== null && this.dn.sum > 8) this.setState({ pin: null, editId: null }); }
  draw(c, w, h, t, lv) {
    const s = this.state, K = [[0, '#10163f', '#0a0f30'], [330, '#151c4c', '#0c1238'], [420, '#ffd9cc', '#3a4aa8'], [600, '#e4ebf8', '#1f2f9e'], [1000, '#e4ebf8', '#1f2f9e'], [1110, '#ffc2a6', '#42329a'], [1160, '#5b3f9e', '#1f1a62'], [1230, '#221f5c', '#110f3d'], [1440, '#10163f', '#0a0f30']];
    this.hm = this.hm === undefined ? this.clock() : this.to(this.hm, this.clock(), 0.12);
    const G = s.pal === 0;
    const ki = Math.max(1, K.findIndex((k) => k[0] >= this.hm)), a = K[ki - 1], b = K[ki], kq = (this.hm - a[0]) / (b[0] - a[0]), sky = G ? '#f0f4fe' : this.mix(a[1], b[1], kq), sea = G ? '#f0f4fe' : this.mix(a[2], b[2], kq), dark = this.lum(sky) < 0.3, ink = dark ? '#ffffff' : '#1b2150';
    if (ink !== this.inkC) { this.inkC = ink; this.setState({}); }
    const tone = (m) => m < 300 || m >= 1290 ? (dark ? '#8d9bff' : '#1b2150') : m < 720 ? '#ffbf1f' : m < 1050 ? '#ff6a3d' : dark ? '#4f7cff' : '#2f5bff';
    const strip = h < 240, wl = G ? h - (strip ? 22 : Math.max(44, h * 0.2)) : h * (strip ? 0.76 : 0.66), days = []; for (let d = 0; d < 35; d++) days.push(s.entries.filter((e) => e.d === d).sort((x, y) => x.m - y.m));
    const cols = G ? 2 : 3, most = this.most = this.to(this.most || 11, Math.max(9, ...days.slice(0, G ? Math.max(8, Math.round(w / 48)) : 35).map((x) => Math.ceil(x.reduce((q, e) => q + (e.secs || 6), 0) / 3))) + (s.rec ? Math.ceil(this.live / 3) : 0) + 2, 0.1), u = G ? Math.max(strip ? 4 : 6.5, Math.min(26, wl * (strip ? 0.66 : 0.68) / most, (w - 36) / (Math.max(8, Math.min(35, Math.round(w / 48))) * 2.75))) : Math.max(4, Math.min(24, wl * (strip ? 0.86 : 0.6) / most, w / 26)), sq = u * 0.82, pitch = u * cols + u * (G ? 0.75 : 1.15), mar = Math.max(18, u * 1.6);
    this.maxOff = Math.max(0, pitch * 35 - u * (G ? 0.75 : 1.15) + mar * 2 - w); if (this.off === undefined) this.off = 0;
    const pin = s.entries.find((e) => e.id === s.pin);
    if (s.rec || (!pin && !this.free)) this.off = this.to(this.off, 0, 0.08);
    else if (this.free && !this.dn) { this.off += (this.vel = (this.vel || 0) * 0.93); this.off = Math.abs(this.off - Math.max(0, Math.min(this.maxOff, this.off))) > 0.2 ? this.to(this.off, Math.max(0, Math.min(this.maxOff, this.off)), 0.2) : this.off; if (this.px === undefined && t - this.last > 25) this.free = false; }
    if (pin && !(this.dn)) { const x = w - mar - u * cols - pin.d * pitch; if (this.lastPin !== s.pin) { const sx = x + this.off; this.goal = sx < mar || sx > w - mar - u ? Math.max(0, Math.min(this.maxOff, w * 0.5 - x)) : this.off; this.free = false; } if (!this.free) this.off = this.to(this.off, this.goal, 0.1); }
    this.lastPin = s.pin;
    c.fillStyle = sky; c.fillRect(0, 0, w, h); c.fillStyle = sea; c.fillRect(0, wl, w, h - wl);
    if (s.rec && !this.mq.matches && Math.floor(this.live) !== this.tick) { this.tick = Math.floor(this.live); if (this.live > 0.5) (this.rip || (this.rip = [])).push({ t: t + 0.42 }); } if (!s.rec) this.tick = 0;
    this.rip = (this.rip || []).filter((r) => t - r.t < 7);
    const X = (d) => w - mar - u * cols - d * pitch + this.off, bob = (d) => { if (G) return 0; let y = Math.sin(t * 0.8 + d * 0.5) * u * 0.2 + Math.sin(t * 0.43 + d * 0.23) * u * 0.16; this.rip.forEach((r) => { const q = t - r.t, f = q * 4.2 - d; if (q > 0 && f > -1 && f < 5) y += Math.sin(f * 1.6) * Math.exp(-Math.abs(f - 0.6) * 0.8) * u * 0.55 * Math.exp(-q * 0.35); }); return y * 0.5; };
    let hit = null;
    const refl = (x, y, col, d, al) => { if (G) return; const dep = y / (h - wl); if (dep > 1.05) return; const sway = this.mq.matches ? 0 : (Math.sin(t * 1.5 + y * 0.11 + d * 0.9) * (0.5 + dep * 5) + Math.sin(t * 0.7 - y * 0.05) * dep * 3) * (1 + lv * 0.5) * Math.min(1, u / 11); c.globalAlpha = Math.max(0, 0.45 - dep * 0.42) * al; c.fillStyle = this.mix(sea, col === '#141b4d' ? '#8d9bff' : col, 0.8); c.fillRect(x + sway, wl + y * 0.94, sq, sq * 0.8); };
    const lit = pin || (s.hot !== null ? s.entries.find((e) => e.id === s.hot) : null); this.dim = this.to(this.dim || 0, lit ? 1 : 0, 0.12);
    for (let d = 0; d < 35; d++) {
      const x0 = X(d); if (x0 < -pitch || x0 > w + pitch) continue;
      const by = bob(d); let i = 0;
      days[d].forEach((e) => {
        const n = Math.max(1, Math.round(e.secs || 6)), on = lit && lit.id === e.id, al = on ? 1 : 1 - this.dim * 0.55, col = tone(e.m), i0 = i;
        for (let j = 0; j < n; j++, i++) {
          const cx = x0 + (i % cols) * u, ry = Math.floor(i / cols), y = wl - (ry + 1) * u + (u - sq) * 0.2 + by;
          if (this.px !== undefined && !s.rec && !(this.dn && this.dn.sum > 8) && this.px >= cx - u * 0.1 && this.px < cx + u && this.py >= y - u * 0.1 && this.py < y + u) hit = e.id;
          c.globalAlpha = al; if (e.secs) { c.fillStyle = col; c.fillRect(cx, y, sq, sq); } else { c.strokeStyle = ink; c.lineWidth = Math.max(1, u * 0.1); c.strokeRect(cx + c.lineWidth / 2, y + c.lineWidth / 2, sq - c.lineWidth, sq - c.lineWidth); }
          refl(cx, (ry + 0.15) * u - by, e.secs ? col : ink, d, al);
        }
      });
      if (s.rec && d === 0) { const n = Math.floor(this.mq.matches ? s.recS : this.live), col = tone(this.now()), at = (k) => [x0 + ((i + k) % cols) * u, wl - (Math.floor((i + k) / cols) + 1) * u + by]; c.globalAlpha = 1; for (let k = 0; k < n; k++) { const [x, y] = at(k), q = this.mq.matches ? 1 : Math.min(1, (this.live - k - 1) / 0.42), top = wl - most * u * 1.02; c.fillStyle = col; c.globalAlpha = 1; c.fillRect(x, top + (y - top) * q * q, sq, sq); if (q >= 1) refl(x, (Math.floor((i + k) / cols) + 0.15) * u - by, col, 0, 1); } const [x, y] = at(n), g = this.live % 1, z = sq * (0.35 + 0.35 * g + lv * 0.45), top = wl - most * u * 1.02; c.globalAlpha = 1; c.fillStyle = col; c.fillRect(x + (sq - z) / 2, top + (sq - z) / 2, z, z); }
      if (this.px !== undefined && !hit && !s.rec && !(this.dn && this.dn.sum > 8) && days[d].length && this.px > x0 - u * 0.5 && this.px < x0 + u * (cols + 0.5) && this.py > wl - (Math.ceil(i / cols) + 1.5) * u && this.py < h - 22) hit = days[d][days[d].length - 1].id;
      const dd = this.date(d, { day: 'numeric' }), step = pitch < 24 ? 5 : pitch < 34 ? 2 : 1; if (d % (G ? (pitch < 22 ? 5 : pitch < 30 ? 2 : 1) : step) === 0 && !strip) { c.globalAlpha = 1; c.fillStyle = lit && lit.d === d ? ink : (G ? '#5a6288' : this.mix(sea, '#ffffff', 0.62)); c.font = (lit && lit.d === d ? '600 ' : '500 ') + '13px "Hanken Grotesk", sans-serif'; c.textAlign = 'center'; c.textBaseline = 'alphabetic'; c.fillText(dd, x0 + (cols * u - u * 0.18) / 2, h - 14); }
    }
    c.globalAlpha = 1; this.hit2 = hit;
    if (this.free && (this.dn || Math.abs(this.vel || 0) > 0.5)) { const d = Math.max(0, Math.min(34, Math.round((w / 2 + this.off - mar) / pitch - 0.5))); this.say = this.dayName(d); }
    const pad = Math.max(16, Math.min(34, Math.min(w, h) * 0.05)), down = w < 330 ? 40 : 0; this.place({ l: pad, t: pad * 0.6 + down, w: Math.min(w - pad * 2, strip ? w * 0.42 : 620), h: strip ? wl - 6 : wl * 0.62 }, strip ? 17 : Math.min(32, Math.max(19, w * 0.045)));
    if (this.capEl) { const y = this.top = this.to(this.top ?? 60, this.shown() ? this.capEl.offsetTop + this.capEl.offsetHeight : 40, 0.15), f = 46, wd = strip ? this.capEl.offsetLeft + this.capEl.offsetWidth : w; if (y > wl - most * u * 0.95 - f && this.shown()) { const al = (k) => sky + Math.round(k * 255).toString(16).padStart(2, '0'); if (strip) { const gr = c.createLinearGradient(wd, 0, wd + f, 0); gr.addColorStop(0, al(0.94)); gr.addColorStop(1, al(0)); c.fillStyle = gr; c.fillRect(0, 0, wd + f, wl); } else { const gr = c.createLinearGradient(0, y - 6, 0, y + f); gr.addColorStop(0, al(0.94)); gr.addColorStop(1, al(0)); c.fillStyle = gr; c.fillRect(0, 0, w, y + f); } } }
    this.over = this.maxOff > 0 ? 'grab' : null;
  }''',extra='<div role="group" aria-label="Style" style="position: absolute; right: 8px; top: 6px; display: flex"><sc-for list="{{ sw }}" as="x" hint-placeholder-count="2"><button onClick="{{ x.pick }}" aria-pressed="{{ x.on }}" style="height: 44px; padding: 0 10px; border: 0; border-radius: 6px; background: {{ x.bg }}; color: {{ x.fg }}; font: 600 13px Figtree, sans-serif; cursor: pointer">{{ x.name }}</button></sc-for></div>')

# calmer Lens
out('Lens2.dc.html','Lens','family=Figtree:wght@400;500;600&family=Schibsted+Grotesk:wght@400;500','''body{margin:0;background:#aebbb3}a{color:#d9ffe6}a:hover{color:#fff}
input::placeholder{color:#9cc9b2;opacity:1}
button:focus-visible,input:focus-visible,textarea:focus-visible{outline:2px solid #dff3e6;outline-offset:-2px;border-radius:6px}
.r{transition:height .26s cubic-bezier(.2,.8,.2,1)}.r i{transition:background .25s,opacity .25s}
.r span{transition:opacity .25s}
@keyframes bloom{from{opacity:0;transform:translateY(5px)}to{opacity:1;transform:none}}
@keyframes come{from{opacity:0;transform:translateY(14px) scale(.985)}to{opacity:1;transform:none}}
@keyframes gone{from{opacity:1;transform:none}to{opacity:0;transform:translateY(10px) scale(.985)}}''',
desk('#aebbb3','''<sc-if value="{{ peek }}" hint-placeholder-val="{{ false }}"><div role="status" style="position: absolute; left: 50%; bottom: 28px; width: min(480px, 90vw); box-sizing: border-box; margin-left: calc(min(480px, 90vw) / -2); background: #0f3a2d; color: #e6f6ec; border-radius: 12px; padding: 14px 20px 16px; animation: come .4s cubic-bezier(.2,.8,.2,1)"><p style="margin: 0 0 2px; font-size: 13px; color: #a9d6bd">{{ peekMeta }}</p><p style="margin: 0; font: 400 18px/1.35 'Schibsted Grotesk', sans-serif">{{ peekText }}</p></div></sc-if>
<sc-if value="{{ up }}" hint-placeholder-val="{{ true }}"><div style="position: absolute; inset: 0; display: grid; place-items: center; padding: 10px; box-sizing: border-box"><div style="width: min(780px, 100%); height: min(620px, 100%); box-sizing: border-box; border-radius: 14px; overflow: hidden; background: #0f3a2d; color: #e6f6ec; box-shadow: 0 30px 70px -20px #0b2a2099, 0 4px 14px #0b2a2033; display: flex; flex-direction: column; animation: {{ blind }}">
<div style="display: flex; align-items: center; padding: 6px 20px 0 28px"><input aria-label="Search entries" placeholder="Search" value="{{ q }}" onChange="{{ find }}" style="flex: 1 1 0; min-width: 0; height: 48px; border: 0; background: transparent; padding: 0; font: 500 15px Figtree, sans-serif; color: #e6f6ec"><button onClick="{{ record }}" style="height: 48px; padding: 0 12px; border: 0; background: transparent; color: #e6f6ec; font: 500 15px Figtree, sans-serif; cursor: pointer">{{ recLabel }}</button><button onClick="{{ hide }}" style="height: 48px; padding: 0 12px; border: 0; background: transparent; color: #e6f6ec; font: 500 15px Figtree, sans-serif; cursor: pointer">Close</button></div>
<div ref="{{ list }}" onPointerMove="{{ track }}" onPointerDown="{{ track }}" style="flex: 1 1 0; min-height: 0; overflow: hidden; touch-action: none; margin: 8px 0 22px">
<sc-for list="{{ rows }}" as="r" hint-placeholder-count="20"><article class="r" style="height: {{ r.h }}; box-sizing: border-box; padding: 0 28px; overflow: hidden; display: flex; align-items: {{ r.al }}">
<sc-if value="{{ r.far }}" hint-placeholder-val="{{ true }}"><button onClick="{{ r.go }}" onFocus="{{ r.go }}" aria-label="{{ r.label }}" style="flex: 1 1 0; min-width: 0; height: 100%; display: flex; align-items: center; border: 0; padding: 0; background: transparent; color: #e6f6ec; font: 400 {{ r.fs }} 'Schibsted Grotesk', sans-serif; text-align: left; cursor: pointer; position: relative"><i style="position: absolute; left: 0; width: {{ r.len }}; height: {{ r.th }}; border-radius: 2px; background: {{ r.bar }}; opacity: {{ r.io }}"></i><span style="opacity: {{ r.to }}; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%">{{ r.text }}</span></button></sc-if>
<sc-if value="{{ r.near }}" hint-placeholder-val="{{ false }}"><div style="flex: 1 1 0; min-width: 0; animation: bloom .3s cubic-bezier(.2,.8,.2,1)"><div style="display: flex; align-items: center; min-height: 34px; font-size: 14px; font-weight: 500; color: #a9d6bd"><span>{{ r.when }}</span>
<sc-if value="{{ r.reading }}" hint-placeholder-val="{{ true }}"><button onClick="{{ r.edit }}" style="height: 44px; margin: -5px 0 -5px 6px; padding: 0 10px; border: 0; background: transparent; color: #e6f6ec; font: 500 14px Figtree, sans-serif; cursor: pointer">Edit</button></sc-if><sc-if value="{{ r.editing }}" hint-placeholder-val="{{ false }}"><button onClick="{{ r.save }}" style="height: 44px; margin: -5px 0 -5px 6px; padding: 0 10px; border: 0; background: transparent; color: #e6f6ec; font: 600 14px Figtree, sans-serif; cursor: pointer">Save</button></sc-if></div>
<sc-if value="{{ r.reading }}" hint-placeholder-val="{{ true }}"><p style="margin: 0; font: 400 {{ r.big }}/1.28 'Schibsted Grotesk', sans-serif; letter-spacing: -0.012em; text-wrap: pretty">{{ r.text }}</p></sc-if><sc-if value="{{ r.editing }}" hint-placeholder-val="{{ false }}"><textarea aria-label="Entry text" value="{{ draft }}" onChange="{{ setDraft }}" rows="4" style="width: 100%; box-sizing: border-box; padding: 10px 12px; border: 0; border-radius: 8px; background: #e6f6ec; color: #0f3a2d; font: 400 18px/1.4 'Schibsted Grotesk', sans-serif; touch-action: auto"></textarea></sc-if></div></sc-if>
</article></sc-for>
</div>
</div></div></sc-if>''','#0b2a20'),SUM+'''
  list = (n) => { this.box = n; if (n && !this.ro) { const m = () => { if (!this.box) return; this.H = this.box.clientHeight; this.W = this.box.clientWidth; this.forceUpdate(); }; this.ro = new ResizeObserver(m); } if (n) { this.ro.disconnect(); this.ro.observe(n); n.addEventListener('wheel', (ev) => { ev.preventDefault(); if (this.state.editId !== null) return; this.acc = (this.acc || 0) + ev.deltaY; if (Math.abs(this.acc) < 40) return; const k = Math.sign(this.acc); this.acc = 0; this.setState((s) => ({ f: Math.max(0, Math.min(s.entries.length - 1, s.f + k)) })); }, { passive: false }); } };
  track = (ev) => {
    if (this.state.editId !== null || !this.box) return;
    const b = this.box.getBoundingClientRect(), hs = this.hs || []; let y = (ev.clientY - b.top) * (this.box.clientHeight / b.height || 1), i = 0;
    while (i < hs.length - 1 && y > hs[i]) { y -= hs[i]; i++; }
    if (i !== this.state.f) this.setState({ f: i });
  };
  renderVals() {
    const s = this.state, b = this.shared(260), all = this.sorted(), n = all.length, H = this.H || 520, W = (this.W || 780) - 56, f = Math.min(s.f, n - 1), q = s.q.trim();
    const e0 = all[f], big = W < 420 ? 22 : 27, ln = Math.ceil(e0.text.length * big * 0.47 / W + 0.3), focus = s.editId !== null ? 176 : Math.min(H * 0.62, 34 + ln * big * 1.28 + 30), nb = [0, 34, 28], used = [1, 2].reduce((a, k) => a + (f - k >= 0 ? nb[k] : 0) + (f + k < n ? nb[k] : 0), 0), nf = n - 1 - [1, 2].reduce((a, k) => a + (f - k >= 0) + (f + k < n), 0), rest = Math.min(11, (H - focus - used) / Math.max(1, nf));
    const rows = all.map((e, i) => { const d = Math.abs(i - f), near = !d, h = near ? focus : nb[d] || rest, m = !q || this.hit(e);
      return { ...this.row(e), near, far: !near, h: h + 'px', al: near ? 'center' : 'stretch', fs: d === 1 ? '16px' : '14px', big: big + 'px', len: Math.max(5, Math.min(100, e.text.length / 2.3)) + '%', th: q && m ? '3px' : '2px', bar: q && m ? '#dff3e6' : '#3f7d66', io: d <= 2 ? 0 : q && !m ? 0.45 : 1, to: d === 1 ? 0.78 : d === 2 ? 0.66 : 0, when: this.dayName(e.d) + ', ' + this.time(e.m), label: this.dayName(e.d) + ': ' + e.text, go: () => this.setState({ f: i, editId: null }) }; });
    this.hs = rows.map((r) => parseFloat(r.h));
    return { ...b, list: this.list, track: this.track, rows, find: (ev) => { const v = ev.target.value, i = all.findIndex((e) => v.trim() && e.text.toLowerCase().includes(v.trim().toLowerCase())); this.setState({ q: v, ...(i >= 0 ? { f: i } : {}) }); }, blind: s.leaving ? 'gone .24s ease-in both' : 'come .36s cubic-bezier(.2,.8,.2,1)' };
  }''')

POOL=SKY.replace("sky()","_sky()")
ambient3('Pond.dc.html','Pond','Hanken Grotesk, sans-serif','family=Hanken+Grotesk:wght@500;600','#12706c','#ffffff',"""
  extra() { return {}; }
  tap(p) { this.setState({ pin: this.hit2 ?? null, editId: null }); if (this.hit2 === null) { this.call = { x: p.x, y: p.y, t: performance.now() / 1000 }; this.ring(p.x, p.y, 1); } }
  ring(x, y, a) { (this.rings || (this.rings = [])).push({ x, y, a, t: performance.now() / 1000 }); }
  kind(e) { return !e.secs ? 4 : e.m < 300 || e.m >= 1290 ? 0 : e.m < 720 ? 1 : e.m < 1050 ? 2 : 3; }
  koi(c, f, e, z, shadow, hot, shc) {
    const B = [['#f7f7fa', '#20222c'], ['#ffc42e', '#fff0bf'], ['#fdfbfa', '#ff4a26'], ['#ff8f7a', '#ffffff'], ['#a9bfd4', '#e9f0f6']][this.kind(e)], P = f.pts, n = P.length, L = f.len, prof = [0.3, 0.66, 0.88, 0.98, 1, 0.97, 0.9, 0.8, 0.68, 0.55, 0.43, 0.32, 0.23, 0.17];
    const nor = P.map((p, i) => { const a = P[Math.max(0, i - 1)], b = P[Math.min(n - 1, i + 1)], dx = a[0] - b[0], dy = a[1] - b[1], d = Math.hypot(dx, dy) || 1; return [dx / d, dy / d]; }), W = L * 0.115;
    const side = (s) => P.map((p, i) => [p[0] - nor[i][1] * W * prof[i] * s, p[1] + nor[i][0] * W * prof[i] * s]);
    const body = () => { const a = side(1), b = side(-1).reverse(), h = [P[0][0] + nor[0][0] * W * 0.62, P[0][1] + nor[0][1] * W * 0.62], all = [h, ...a, ...b]; c.beginPath(); const m = (p, q) => [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2]; let s = m(all[all.length - 1], all[0]); c.moveTo(s[0], s[1]); all.forEach((p, i) => { const q = m(p, all[(i + 1) % all.length]); c.quadraticCurveTo(p[0], p[1], q[0], q[1]); }); c.closePath(); };
    const fin = (i, s, len, wd, ang) => { const a = Math.atan2(nor[i][1], nor[i][0]) + Math.PI + s * ang; c.save(); c.translate(P[i][0] - nor[i][1] * W * prof[i] * 0.8 * -s, P[i][1] + nor[i][0] * W * prof[i] * 0.8 * -s); c.rotate(a); c.beginPath(); c.moveTo(0, 0); c.bezierCurveTo(len * 0.3, -wd * 1.1, len, -wd, len, -wd * 0.1); c.bezierCurveTo(len * 0.85, wd * 0.7, len * 0.3, wd * 0.6, 0, 0); c.fill(); c.restore(); };
    const flap = Math.sin(f.ph * 0.5) * 0.16, tail = () => { const p = P[n - 1], a = Math.atan2(nor[n - 1][1], nor[n - 1][0]) + Math.PI + Math.sin(f.ph - 3.4) * 0.3 * f.go; c.save(); c.translate(p[0], p[1]); c.rotate(a); c.beginPath(); c.moveTo(-L * 0.03, 0); c.bezierCurveTo(L * 0.08, -L * 0.03, L * 0.17, -L * 0.13, L * 0.26, -L * 0.12); c.quadraticCurveTo(L * 0.19, -L * 0.03, L * 0.17, 0); c.quadraticCurveTo(L * 0.19, L * 0.05, L * 0.23, L * 0.1); c.bezierCurveTo(L * 0.14, L * 0.1, L * 0.07, L * 0.03, -L * 0.03, 0); c.fill(); c.restore(); };
    const fins = () => { fin(3, 1, L * 0.2, L * 0.062, 0.95 + flap); fin(3, -1, L * 0.2, -L * 0.062, 0.95 - flap); fin(8, 1, L * 0.1, L * 0.034, 0.7); fin(8, -1, L * 0.1, -L * 0.034, 0.7); tail(); };
    if (shadow) { c.save(); c.translate(L * 0.07, L * 0.13); c.fillStyle = shc; fins(); body(); c.fill(); c.restore(); return; }
    c.fillStyle = this.mix(B[0], '#ffffff', 0.35); c.globalAlpha *= 0.72; fins(); c.globalAlpha /= 0.72;
    c.fillStyle = B[0]; body(); c.fill();
    c.save(); body(); c.clip(); c.fillStyle = B[1]; const k = this.kind(e), spots = k === 1 || k === 4 ? [] : [0, 1, 2, 3];
    spots.forEach((q) => { const i = Math.min(n - 2, Math.floor(0.6 + q * 3.1 + this.rnd(e.id, q + 40) * 1.6)), r = W * (0.62 + this.rnd(e.id, q + 50) * 0.55) * (1 - q * 0.12), o = (this.rnd(e.id, q + 60) - 0.5) * W * 1.1; if (q === 2 && this.rnd(e.id, 71) < 0.3) return; const x = P[i][0] - nor[i][1] * o, y = P[i][1] + nor[i][0] * o; c.beginPath(); c.ellipse(x, y, r * 1.35, r * 0.92, Math.atan2(nor[i][1], nor[i][0]), 0, 7); c.fill(); c.beginPath(); c.arc(x - nor[i][0] * r, y - nor[i][1] * r + r * 0.3, r * 0.6, 0, 7); c.fill(); });
    if (!spots.length) { c.lineWidth = W * 0.5; c.lineCap = 'round'; c.strokeStyle = B[1]; c.beginPath(); c.moveTo(P[1][0], P[1][1]); for (let i = 2; i < n - 2; i++) c.lineTo(P[i][0], P[i][1]); c.stroke(); }
    c.restore();
    c.strokeStyle = this.mix(B[0], '#20222c', 0.18); c.lineWidth = Math.max(1, W * 0.14); c.lineCap = 'round'; c.beginPath(); c.moveTo(P[4][0], P[4][1]); for (let i = 5; i < 9; i++) c.lineTo(P[i][0], P[i][1]); c.stroke();
    c.fillStyle = '#1a1c24'; [1, -1].forEach((s) => { c.beginPath(); c.arc(P[0][0] - nor[0][1] * W * 0.42 * s, P[0][1] + nor[0][0] * W * 0.42 * s, Math.max(0.9, W * 0.1), 0, 7); c.fill(); });
  }
  draw(c, w, h, t, lv) {
    const s = this.state, K = [[0, '#0b2b3d', '#1d5a50'], [340, '#0d3344', '#1f6153'], [430, '#2e6a78', '#4c9169'], [600, '#12706c', '#58ad66'], [1000, '#12706c', '#58ad66'], [1110, '#5a4a78', '#5d9a72'], [1230, '#14304c', '#235f58'], [1440, '#0b2b3d', '#1d5a50']];
    this.hm = this.hm === undefined ? this.clock() : this.to(this.hm, this.clock(), 0.12);
    const ki = Math.max(1, K.findIndex((k) => k[0] >= this.hm)), a = K[ki - 1], b = K[ki], kq = (this.hm - a[0]) / (b[0] - a[0]), water = this.mix(a[1], b[1], kq), green = this.mix(a[2], b[2], kq), deep = this.mix(water, '#04161c', 0.3);
    const now = performance.now() / 1000, dt = this.mq.matches ? 0 : this.dt, z = Math.max(0.62, Math.min(1.35, Math.sqrt(w * h) / 620)), strip = h < 240;
    c.fillStyle = water; c.fillRect(0, 0, w, h);
    for (let i = 0; i < 70; i++) { c.globalAlpha = 0.1 + this.rnd(i, 21) * 0.12; c.fillStyle = i % 3 ? deep : this.mix(water, '#d8e8c8', 0.5); c.beginPath(); c.ellipse(this.rnd(i, 22) * w, this.rnd(i, 23) * h, (5 + this.rnd(i, 24) * 16) * z, (4 + this.rnd(i, 25) * 10) * z, this.rnd(i, 26) * 3, 0, 7); c.fill(); }
    c.strokeStyle = '#d9fff2'; c.lineCap = 'round'; for (let i = 0; i < 22; i++) { const x = this.rnd(i, 31) * w + Math.sin(t * 0.23 + i) * 24, y = this.rnd(i, 32) * h + Math.cos(t * 0.19 + i * 2) * 18, q = Math.max(0, Math.sin(t * 0.5 + i * 1.9)); c.globalAlpha = 0.04 + q * 0.07; c.lineWidth = (3 + q * 4) * z; c.beginPath(); c.moveTo(x - 34 * z, y); c.bezierCurveTo(x - 12 * z, y - 16 * z, x + 10 * z, y + 14 * z, x + 36 * z, y - 4 * z); c.stroke(); }
    c.globalAlpha = 1;
    const pad = Math.max(16, Math.min(34, Math.min(w, h) * 0.05)); this.place({ l: pad, t: pad * 0.6, w: Math.min(w - pad * 2, strip ? w * 0.42 : w > 900 ? 560 : 520), h: strip ? h - 14 : h * 0.5 }, strip ? 20 : Math.min(32, Math.max(19, w * 0.045)));
    const words = !!this.shown(), cw = this.capEl && words ? this.capEl.offsetLeft + this.capEl.offsetWidth + 10 : 200, ch = this.capEl ? this.capEl.offsetTop + this.capEl.offsetHeight + 16 : 50;
    const list = this.sorted(), M = Math.max(6, Math.min(16, Math.round(w * h / 26000 / (z * z) ))), act = list.slice(0, M), pin = list.find((e) => e.id === s.pin); if (pin && !act.includes(pin)) act.push(pin);
    this.fish = this.fish || {};
    if (this.wh && (this.wh[0] !== w || this.wh[1] !== h)) Object.values(this.fish).forEach((f) => { const nx = f.x * w / this.wh[0], ny = f.y * h / this.wh[1], dx = nx - f.x, dy = ny - f.y; f.x = nx; f.y = ny; f.raw = f.raw.map((p) => [p[0] + dx, p[1] + dy]); });
    this.wh = [w, h];
    const src = { x: w * (strip ? 0.75 : 0.56), y: h * 0.62 };
    if (s.rec && now - (this.lastRing || 0) > 0.42 && this.voice(t) > 0.35) { this.lastRing = now; this.ring(src.x, src.y, 0.35 + lv * 0.65); }
    this.rings = (this.rings || []).filter((r) => now - r.t < 3.6);
    c.lineWidth = 1.6; this.rings.forEach((r) => { const q = (now - r.t) / 3.6; for (let j = 0; j < 2; j++) { const rad = (q - j * 0.09) * 190 * z; if (rad <= 0) continue; c.strokeStyle = '#ffffff'; c.globalAlpha = Math.pow(1 - q, 2) * 0.42 * r.a / (j + 1); c.beginPath(); c.ellipse(r.x, r.y, rad, rad * 0.94, 0, 0, 7); c.stroke(); } }); c.globalAlpha = 1;
    let bd = 1e9, best = null;
    act.forEach((e, ix) => {
      let f = this.fish[e.id]; const len = (54 + Math.min(20, e.secs || 7) * 4.6) * z;
      if (!f) { const fresh = this.born && this.born.id === e.id && now - this.born.t < 3, x = fresh ? src.x : pin === e && ix >= M ? w + len : w * (0.12 + 0.78 * this.rnd(e.id, 1)), y = fresh ? src.y : h * (0.36 + 0.56 * ((ix * 0.618 + 0.2) % 1)), th = this.rnd(e.id, 3) * 6.28; f = this.fish[e.id] = { x, y, th, v: 16, ph: this.rnd(e.id, 4) * 9, go: 1, gr: fresh ? 0.05 : 1, pts: [] }; for (let i = 0; i < 14; i++) f.raw = (f.raw || []).concat([[x - Math.cos(th) * i * len * 0.058, y - Math.sin(th) * i * len * 0.058]]); }
      f.gr = this.to(f.gr, 1, 0.025); f.len = len * f.gr;
      const on = s.pin === e.id || (s.hot === e.id && !s.rec), mrg = 26 * z + f.len * 0.3; let ax = Math.cos(f.th), ay = Math.sin(f.th), spd = (15 + this.rnd(e.id, 5) * 10) * z;
      const wa = Math.sin(t * (0.16 + this.rnd(e.id, 6) * 0.12) + e.id * 2.3) * 0.9; ax += -Math.sin(f.th) * wa * 0.5; ay += Math.cos(f.th) * wa * 0.5;
      const push = (d, x, y, k) => { if (d < 1) { ax += x * k * (1 - d); ay += y * k * (1 - d); } };
      push((f.x - 0) / (mrg * 2.4), 1, 0, 2.4); push((w - f.x) / (mrg * 2.4), -1, 0, 2.4); push(f.y / (mrg * 2), 0, 1, 2.4); push((h - f.y) / (mrg * 2), 0, -1, 2.4);
      if (f.x < cw + 40 && f.y < ch + 50) { if (strip) ax += 2.2; else ay += 2.2; spd *= words ? 2 : 1.2; }
      act.forEach((o) => { const g = this.fish[o.id]; if (!g || g === f) return; const dx = f.x - g.x, dy = f.y - g.y, d = Math.hypot(dx, dy) || 1; if (d < 74 * z) { ax += dx / d * 0.9 * (1 - d / (74 * z)); ay += dy / d * 0.9 * (1 - d / (74 * z)); } });
      const seek = (x, y, k, r) => { const dx = x - f.x, dy = y - f.y, d = Math.hypot(dx, dy) || 1; if (d > r) { ax += dx / d * k; ay += dy / d * k; spd *= 1 + Math.min(1.3, d / 260) * k * 0.6; } else { ax += -dy / d * k * 0.8; ay += dx / d * k * 0.8; } };
      if (s.rec) seek(src.x, src.y, 0.9, (70 + (ix % 4) * 34) * z); else if (this.call && now - this.call.t < 6) seek(this.call.x, this.call.y, 1.1, (30 + (ix % 4) * 18) * z); else if (s.pin === e.id) seek(w * (strip ? 0.72 : 0.5), Math.max(ch + 60 * z, h * 0.68), 1, 60 * z);
      if (s.hot === e.id && s.pin !== e.id) spd *= 0.4;
      const want = Math.atan2(ay, ax), dth = Math.atan2(Math.sin(want - f.th), Math.cos(want - f.th)); f.th += Math.max(-1.5, Math.min(1.5, dth * 1.5)) * dt; f.v += (spd - f.v) * Math.min(1, dt * 1.6); f.go = this.to(f.go, Math.min(1.25, 0.45 + f.v / (45 * z)), 0.05);
      f.x += Math.cos(f.th) * f.v * dt; f.y += Math.sin(f.th) * f.v * dt; f.ph += dt * (2.1 + f.v / (11 * z));
      const R = f.raw, seg = f.len * 0.058; R[0] = [f.x, f.y]; for (let i = 1; i < 14; i++) { const dx = R[i][0] - R[i - 1][0], dy = R[i][1] - R[i - 1][1], d = Math.hypot(dx, dy) || 1; R[i] = [R[i - 1][0] + dx / d * seg, R[i - 1][1] + dy / d * seg]; }
      f.pts = R.map((p, i) => { const q = R[Math.max(0, i - 1)], r = R[Math.min(13, i + 1)], dx = q[0] - r[0], dy = q[1] - r[1], d = Math.hypot(dx, dy) || 1, o = Math.sin(f.ph - i * 0.42) * f.len * 0.034 * f.go * Math.pow(i / 13, 1.3); return [p[0] - dy / d * o, p[1] + dx / d * o]; });
      f.lit = this.to(f.lit || 0, on ? 1 : 0, 0.12);
      if (this.px !== undefined && !s.rec) f.pts.forEach((p) => { const d = Math.hypot(this.px - p[0], this.py - p[1]); if (d < 24 * z + 6 && d < bd) { bd = d; best = e.id; } });
    });
    this.dim = this.to(this.dim || 0, pin ? 1 : 0, 0.08);
    act.forEach((e) => this.koi(c, this.fish[e.id], e, z, true, false, deep));
    act.forEach((e) => { const f = this.fish[e.id]; c.globalAlpha = 1 - this.dim * 0.5 * (1 - f.lit); this.koi(c, f, e, z, false, false); }); c.globalAlpha = 1;
    this.veil = this.to(this.veil || 0, words ? 1 : 0, 0.1);
    if (this.veil > 0.02 && this.capEl) { c.save(); c.globalAlpha = this.veil * 0.82; c.shadowColor = water; c.shadowBlur = 44 * (window.devicePixelRatio || 1); c.fillStyle = water; c.beginPath(); c.roundRect(-60, -60, cw + 60, ch + 52, 36); c.fill(); c.restore(); }
    this.hit2 = best;
    const pads = [[1.0, 0.98, 74, 0], [0.86, 1.04, 52, 2], [1.03, 0.76, 40, 1], [0.02, 1.02, 62, 3], [0.15, 1.05, 38, 5], [1.01, 0.06, 56, 4], [0.89, -0.03, 36, 2.5]];
    const pd = (x, y, r, an, col, vein) => { c.save(); c.translate(x, y); c.rotate(an); c.fillStyle = col; c.beginPath(); c.moveTo(r * 0.12, 0); c.arc(0, 0, r, 0.17, 6.283 - 0.17); c.closePath(); c.fill(); if (vein) { c.strokeStyle = vein; c.lineWidth = Math.max(1, r * 0.022); for (let i = 1; i < 9; i++) { const q = 0.17 + i * 0.661; c.beginPath(); c.moveTo(Math.cos(q) * r * 0.1, Math.sin(q) * r * 0.1); c.lineTo(Math.cos(q) * r * 0.86, Math.sin(q) * r * 0.86); c.stroke(); } } c.restore(); };
    pads.forEach(([x, y, r, q], i) => { const k = z * (strip ? 0.72 : 1), X = x * w + Math.sin(t * 0.17 + i) * 5, Y = y * h + Math.cos(t * 0.14 + i * 2) * 4, an = q + Math.sin(t * 0.1 + i) * 0.08; pd(X + r * k * 0.1, Y + r * k * 0.16, r * k, an, deep); pd(X, Y, r * k, an, i % 2 ? this.mix(green, '#ffffff', 0.1) : green, this.mix(green, '#ffffff', 0.3)); });
    const lotus = (x, y, r) => { c.save(); c.translate(x, y); [[9, 1, '#f7a3c4'], [8, 0.78, '#ffc6da'], [6, 0.52, '#ffe6ee']].forEach(([n, q, col], j) => { c.fillStyle = col; for (let i = 0; i < n; i++) { c.save(); c.rotate(i / n * 6.283 + j * 0.35 + Math.sin(t * 0.2) * 0.04); c.beginPath(); c.moveTo(0, 0); c.bezierCurveTo(-r * 0.32 * q, -r * 0.4 * q, -r * 0.2 * q, -r * 0.85 * q, 0, -r * q); c.bezierCurveTo(r * 0.2 * q, -r * 0.85 * q, r * 0.32 * q, -r * 0.4 * q, 0, 0); c.fill(); c.restore(); } }); c.fillStyle = '#ffcf3f'; c.beginPath(); c.arc(0, 0, r * 0.17, 0, 7); c.fill(); c.restore(); };
    lotus(w * 0.93 + Math.sin(t * 0.17) * 5, h * 0.9 + Math.cos(t * 0.14) * 4, 27 * z * (strip ? 0.72 : 1));
  }""",hour=True)

ambient3('Mobile.dc.html','Mobile','Schibsted Grotesk, sans-serif','family=Schibsted+Grotesk:wght@400;500;600','{{ ground }}','{{ ink }}',"""
  PAL = [
    { name: 'Gallery', g: '#d9e2ea', i: '#16181d', t: ['#16181d', '#ffc21f', '#f0391f', '#2456e6'] },
    { name: 'Lemon', g: '#ffd23c', i: '#1c1608', t: ['#1c1608', '#ffffff', '#f0391f', '#1d4fd8'] },
    { name: 'Blush', g: '#f7b7c4', i: '#3a0f1e', t: ['#3a0f1e', '#ffe14d', '#e3341c', '#ffffff'] },
    { name: 'Pine', g: '#17443a', i: '#f0f6ec', t: ['#f0f6ec', '#ffc93f', '#ff6f4d', '#8fc7ff'] },
    { name: 'Ink', g: '#16181f', i: '#f3f4f7', t: ['#f3f4f7', '#ffc93f', '#ff5a3a', '#5c86ff'] }];
  extra() { const p = this.PAL[this.state.pal]; return { ground: p.g, ink: p.i, sw: this.PAL.map((x, i) => ({ name: x.name, g: x.g, v: x.t[2], ring: i === this.state.pal ? p.i : 'transparent', on: i === this.state.pal, pick: () => this.setState({ pal: i }) })) }; }
  drag(p, dx) { this.gustX = p.x; this.gustY = p.y; this.gust = Math.max(-1, Math.min(1, dx / 16)); }
  wt(e) { return 3 + (e.secs || 6); }
  tree(l, chain) { if (l.length === 1) return { e: l[0], w: this.wt(l[0]), k: 'l' + l[0].id }; const cut = chain ? 1 : Math.max(1, l.length >> 1); let a, b; if (chain) { a = this.tree([l[l.length - 1]], chain); b = this.tree(l.slice(0, -1), chain); } else { a = this.tree(l.filter((_, i) => i % 2 === 0), chain); b = this.tree(l.filter((_, i) => i % 2), chain); } return { a, b, w: a.w + b.w, k: chain ? 'a' + l[l.length - 1].id : 'a' + l.map((e) => e.id).join('.'), n: l.length, seed: l[l.length - 1].id }; }
  shape(c, kind, r, sx) {
    c.save(); c.scale(Math.max(0.14, Math.abs(sx)) * (sx < 0 ? -1 : 1), 1); c.beginPath();
    if (kind === 0) { c.moveTo(0, 0); c.bezierCurveTo(r * 1.25, r * 0.1, r * 1.15, r * 1.75, r * 0.1, r * 2.1); c.bezierCurveTo(-r * 0.35, r * 1.6, -r * 0.95, r * 0.8, 0, 0); }
    else if (kind === 1) { c.ellipse(0, r * 0.98, r * 0.98, r * 0.98, 0, 0, 7); }
    else if (kind === 2) { c.moveTo(-r * 0.1, 0); c.bezierCurveTo(r * 0.7, -r * 0.05, r * 1.35, r * 0.75, r * 1.05, r * 1.3); c.bezierCurveTo(r * 0.75, r * 1.8, -r * 0.7, r * 1.95, -r * 1.05, r * 1.4); c.bezierCurveTo(-r * 1.3, r * 0.95, -r * 0.75, r * 0.05, -r * 0.1, 0); }
    else if (kind === 3) { c.moveTo(0, 0); c.bezierCurveTo(r * 0.75, r * 0.45, r * 0.95, r * 1.35, r * 0.62, r * 2.15); c.bezierCurveTo(r * 0.2, r * 1.85, -r * 0.5, r * 1.75, -r * 0.85, r * 1.95); c.bezierCurveTo(-r * 0.9, r * 1.2, -r * 0.55, r * 0.4, 0, 0); }
    else { c.ellipse(0, r * 0.98, r * 0.95, r * 0.95, 0, 0, 7); c.moveTo(r * 0.55, r * 0.98); c.ellipse(0, r * 0.98, r * 0.55, r * 0.55, 0, 0, 7, true); }
    c.closePath(); c.restore();
  }
  draw(c, w, h, t, lv) {
    const s = this.state, P = this.PAL[s.pal], q = this.cur || (this.cur = { g: P.g, i: P.i, t: [...P.t] }), dt = this.mq.matches ? 0 : this.dt, now = performance.now() / 1000;
    const near = (a, b) => { const m = this.mix(a, b, 0.14); return m === a || this.mq.matches ? b : m; }; q.g = near(q.g, P.g); q.i = near(q.i, P.i); q.t = q.t.map((x, i) => near(x, P.t[i]));
    const strip = h < 240, wide = w > h * 1.15, pad = Math.max(16, Math.min(34, Math.min(w, h) * 0.05)), side = strip || (wide && h < 430);
    this.place(side ? { l: pad, b: pad * 0.6, w: strip ? w * 0.34 : w * 0.4, h: h - 54 } : { l: pad, b: pad * 0.6, w: Math.min(w - pad * 2, 640), h: h * 0.4 }, strip ? 20 : side ? 19 : Math.min(32, Math.max(19, w * 0.045)));
    c.fillStyle = q.g; c.fillRect(0, 0, w, h);
    const capT = this.capEl ? this.capEl.offsetTop : h - 40, bot = this.bot = this.to(this.bot ?? h * 0.86, side ? h - 14 : Math.min(h * 0.9, capT - 8), 0.08), x0 = side ? w * (strip ? 0.44 : 0.44) : 0, Wd = w - x0, chain = !wide || (side && !strip);
    const list = this.sorted(), n = strip ? 14 : chain ? Math.max(5, Math.min(8, Math.round(h / 95))) : 12, set = list.slice(0, n), pin = list.find((e) => e.id === s.pin); if (pin && !set.includes(pin)) { const i = list.indexOf(pin); set.splice(0, set.length, ...list.slice(Math.max(0, Math.min(list.length - n, i - (n >> 1))), Math.max(0, Math.min(list.length - n, i - (n >> 1))) + n)); }
    const root = this.tree(set, chain), S = this.st || (this.st = {}), rmax = chain ? Math.min(Wd * 0.105, bot * 0.075) : Math.min(Wd * 0.036, bot * 0.115) * (strip ? 1.15 : 1), size = (e) => rmax * (0.46 + 0.66 * Math.sqrt(Math.min(20, e.secs || 6) / 20));
    const items = [], wires = [], depth = chain ? set.length : Math.ceil(Math.log2(set.length)) + 1, vs = chain ? (bot - rmax * 2.2) / (depth + 0.1) : (bot - rmax * 2.4) / (depth + 0.2);
    const node = (k, home) => { const o = S[k] || (S[k] = { a: home, v: 0, x: null }); o.seen = this.fr; return o; };
    const breeze = (o, x, y, home, sd) => { if (Math.abs(o.a - home) > 1.4) { o.a = home; o.v = 0; } let f = Math.sin(t * 0.31 + sd * 1.7) * 0.05 + lv * 0.42 * Math.sin(t * 1.1 + sd); if (this.px !== undefined && this.lastX !== undefined) { const d = Math.hypot(this.px - x, this.py - y); if (d < 120) f += (this.px - this.lastX) * 0.09 * (1 - d / 120); } if (this.gust && this.dn) f += this.gust * 0.6; o.v += (f - (o.a - home) * 0.55 - o.v * 0.6) * dt; o.a += o.v * dt * 1.6; };
    const walk = (T, x, y, span, lv2, px2, py2) => {
      const home = T.e ? 0.35 * (this.rnd(T.e.id, 21) - 0.5) : (chain ? (lv2 % 2 ? 0.25 : Math.PI + 0.3) : (lv2 % 2 ? 0.5 : -0.28)) + (this.rnd(T.seed, 22) - 0.5) * 0.35, o = node(T.k, home);
      if (o.x === null) { o.x = px2; o.y = py2; if (this.fr < 3) { o.x = x; o.y = y; } } o.x = this.to(o.x, x, 0.12); o.y = this.to(o.y, y, 0.12); breeze(o, x, y, home, (T.e ? T.e.id : T.seed + 50) + lv2);
      if (T.e) { items.push({ e: T.e, x: o.x, y: o.y, a: o.a, r: size(T.e) }); return o; }
      const f = Math.max(0.27, Math.min(0.73, T.b.w / T.w)), la = span * (chain ? Math.max(0.5, f) : f), lb = span * (chain ? 0.24 : 1 - f), cs = Math.cos(o.a), tilt = Math.sin(o.a * 1.3 + lv2) * span * 0.035, A = [o.x + la * cs, o.y + span * 0.05 + tilt], B = [o.x - lb * cs, o.y + span * 0.05 - tilt];
      const inx = (v) => Math.max(x0 + rmax * 1.1, Math.min(w - rmax * 1.1, v)); A[0] = inx(A[0]); B[0] = inx(B[0]);
      wires.push([A, [o.x, o.y], B]);
      const drop = (Q) => Q.e ? vs * (chain ? 0.3 : 0.42) : vs * 0.92, go = (Q, p) => { const y1 = p[1] + drop(Q), q2 = walk(Q, p[0], y1, span * (chain ? 0.95 : 0.52), lv2 + 1, p[0], p[1]); wires.push([p, [q2.x, q2.y]]); }; go(T.a, A); go(T.b, B); return o;
    };
    const top = [x0 + Wd * (chain ? 0.5 : 0.5), -4], r0 = walk(root, top[0], chain ? vs * 0.42 : vs * 0.55, chain ? Math.min(Wd * (w < 330 ? 0.27 : 0.5), bot * 0.62) : Wd * 0.5, 0, top[0], top[1]); wires.push([top, [r0.x, r0.y]]);
    const line = (col, off) => { c.strokeStyle = col; c.lineCap = 'round'; c.lineJoin = 'round'; wires.forEach((p) => { c.lineWidth = p.length === 3 ? Math.max(1.6, rmax * 0.055) : 1; c.beginPath(); c.moveTo(p[0][0] + off, p[0][1] + off * 0.9); if (p.length === 3) c.quadraticCurveTo(p[1][0] + off, p[1][1] - (p[0][1] - p[1][1]) * 0.6 + off * 0.9, p[2][0] + off, p[2][1] + off * 0.9); else c.lineTo(p[1][0] + off, p[1][1] + off * 0.9); c.stroke(); }); };
    const shade = this.mix(q.g, this.lum(q.g) > 0.2 ? '#1a2440' : '#000000', this.lum(q.g) > 0.2 ? 0.13 : 0.32), so = Math.max(9, rmax * 0.62), kind = (e) => !e.secs ? 4 : e.m < 300 || e.m >= 1290 ? 0 : e.m < 720 ? 1 : e.m < 1050 ? 2 : 3;
    let bd = 1e9, best = null;
    items.forEach((o) => { const g = S['l' + o.e.id], on = s.pin === o.e.id || s.hot === o.e.id; g.lit = this.to(g.lit || 0, on ? 1 : 0, 0.12); o.r *= 1 + g.lit * 0.2; o.sx = Math.cos(o.a * 1.5) * (1 - g.lit) + g.lit; if (this.born && this.born.id === o.e.id) o.r *= Math.min(1, 0.3 + (now - this.born.t) * 0.9); if (this.px !== undefined && !s.rec && !(this.dn && this.dn.sum > 8)) { const d = Math.hypot(this.px - o.x, this.py - o.y - o.r) / o.r; if (d < 1.25 && d < bd) { bd = d; best = o.e.id; } } });
    line(shade, so); c.fillStyle = shade; items.forEach((o) => { c.save(); c.translate(o.x + so, o.y + so * 0.9); this.shape(c, kind(o.e), o.r, o.sx); c.fill(); c.restore(); });
    const lx = x0 + Wd * (chain ? 0.88 : 0.95); this.mk = this.to(this.mk || 0, s.rec ? 1 : 0, 0.09);
    if (this.mk > 0.01) { const nn = s.rec ? (this.mq.matches ? s.recS : this.live) : 2, r = rmax * (0.3 + 0.78 * Math.sqrt(Math.min(20, nn) / 20)) * this.mk, y = Math.min(bot * 0.62, bot * (0.16 + Math.min(1, nn / 12) * 0.34)) * this.mk, x = lx + Math.sin(t * 0.9) * (4 + lv * 12), k = kind({ secs: 1, m: this.now() }); [[so, shade, shade], [0, q.i, q.t[k]]].forEach(([f, a, b]) => { c.strokeStyle = a; c.lineWidth = 1; c.beginPath(); c.moveTo(lx + f, -4); c.quadraticCurveTo(lx + f, y * 0.5 + f * 0.9, x + f, y + f * 0.9); c.stroke(); c.save(); c.translate(x + f, y + f * 0.9); c.fillStyle = b; this.shape(c, k, r, Math.cos(Math.sin(t * 0.8) * (0.4 + lv * 0.7))); c.fill(); c.restore(); }); }
    line(q.i, 0); items.sort((a, b) => S['l' + a.e.id].lit - S['l' + b.e.id].lit).forEach((o) => { const k = kind(o.e); c.save(); c.translate(o.x, o.y); c.fillStyle = k === 4 ? q.i : q.t[k]; this.shape(c, k, o.r, o.sx); c.fill(); c.fillStyle = q.g; c.beginPath(); c.arc(0, Math.max(3.5, o.r * 0.16), Math.max(1, o.r * 0.045), 0, 7); c.fill(); c.restore(); });
    this.hit2 = best; this.lastX = this.px; if (!this.dn) this.gust = 0;
    if (this.fr % 300 === 0) Object.keys(S).forEach((k) => { if (S[k].seen < this.fr - 200) delete S[k]; });
  }""",extra=GSW)

out('Skylight.dc.html','Skylight','family=Figtree:wght@400;500;600&family=Bricolage+Grotesque:opsz,wght@12..96,400;12..96,500','''body{margin:0;background:#c3cad6}a{color:#fff}a:hover{color:#ddd}
.bar input::placeholder{color:currentColor;opacity:1}
button:focus-visible,input:focus-visible,textarea:focus-visible{outline:2px solid currentColor;outline-offset:-3px;border-radius:8px}
.sl{transition:height .22s cubic-bezier(.2,.9,.3,1),opacity .3s}
@keyframes up{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
@keyframes upp{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
@keyframes lidopen{from{clip-path:inset(47% 6% round 14px)}to{clip-path:inset(0 round 14px)}}
@keyframes lidshut{from{clip-path:inset(0 round 14px)}to{clip-path:inset(50% 12% round 14px)}}
@keyframes come{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}''',
desk('#c3cad6',"""<sc-if value="{{ peek }}" hint-placeholder-val="{{ false }}"><div role="status" style="position: absolute; left: 50%; bottom: 28px; width: min(480px, 90vw); box-sizing: border-box; margin-left: calc(min(480px, 90vw) / -2); background: {{ peekBg }}; color: {{ peekInk }}; border-radius: 14px; padding: 14px 20px 16px; animation: come .45s cubic-bezier(.2,.8,.2,1)"><p style="margin: 0 0 2px; font-size: 13px; font-weight: 500">{{ peekMeta }}</p><p style="margin: 0; font: 400 20px/1.3 'Bricolage Grotesque', sans-serif">{{ peekText }}</p></div></sc-if>
<sc-if value="{{ up }}" hint-placeholder-val="{{ true }}"><div style="position: absolute; inset: 0; display: grid; place-items: center; padding: 10px; box-sizing: border-box"><div style="filter: drop-shadow(0 24px 34px #2a344a55); width: min(760px, 100%); height: min(560px, 100%)"><div ref="{{ win }}" style="position: relative; height: 100%; box-sizing: border-box; border-radius: 14px; overflow: hidden; background: {{ bg }}; color: {{ ink }}; transition: background .7s, color .45s; display: flex; flex-direction: column; animation: {{ blind }}">
<div aria-hidden="true" style="position: absolute; width: {{ sr }}; height: {{ sr }}; left: {{ sx }}; top: {{ sy }}; margin: calc({{ sr }} / -2); border-radius: 50%; background: {{ sun }}; transition: left .9s cubic-bezier(.3,.8,.2,1), top .9s cubic-bezier(.3,.8,.2,1), background .7s"></div>
<div class="bar" style="position: relative; display: flex; align-items: center; padding: 6px 18px 0 30px"><input aria-label="Search entries" placeholder="Search" value="{{ q }}" onChange="{{ find }}" style="flex: 1 1 0; min-width: 0; height: 48px; border: 0; background: transparent; padding: 0; font: 500 15px Figtree, sans-serif; color: inherit"><button onClick="{{ record }}" style="height: 48px; padding: 0 12px; border: 0; background: transparent; color: inherit; font: 500 15px Figtree, sans-serif; cursor: pointer">{{ recLabel }}</button><button onClick="{{ hide }}" style="height: 48px; padding: 0 12px; border: 0; background: transparent; color: inherit; font: 500 15px Figtree, sans-serif; cursor: pointer">Close</button></div>
<div style="position: relative; flex: 1 1 0; min-height: 0; overflow-y: auto; scrollbar-width: none; display: flex; padding: 0 30px"><div style="margin: auto 0; width: 100%; animation: {{ turn }}">
<sc-if value="{{ one.reading }}" hint-placeholder-val="{{ true }}"><p style="margin: 0; max-width: 21em; font-family: 'Bricolage Grotesque', sans-serif; font-weight: 400; font-size: {{ size }}; line-height: 1.16; letter-spacing: -0.02em; text-wrap: pretty">{{ one.text }}</p></sc-if>
<sc-if value="{{ one.editing }}" hint-placeholder-val="{{ false }}"><textarea aria-label="Entry text" value="{{ draft }}" onChange="{{ setDraft }}" rows="5" style="width: 100%; box-sizing: border-box; padding: 12px 14px; border: 0; border-radius: 10px; background: #ffffff; color: #15171b; font: 400 20px/1.35 'Bricolage Grotesque', sans-serif"></textarea></sc-if>
<div style="display: flex; align-items: center; min-height: 44px; margin-top: 8px; font-size: 15px; font-weight: 500"><span>{{ one.when }}</span><sc-if value="{{ one.reading }}" hint-placeholder-val="{{ true }}"><button onClick="{{ one.edit }}" style="height: 44px; padding: 0 12px; margin-left: 4px; border: 0; background: transparent; color: inherit; font: 500 15px Figtree, sans-serif; cursor: pointer">Edit</button></sc-if><sc-if value="{{ one.editing }}" hint-placeholder-val="{{ false }}"><button onClick="{{ one.save }}" style="height: 44px; padding: 0 12px; margin-left: 4px; border: 0; background: transparent; color: inherit; font: 600 15px Figtree, sans-serif; cursor: pointer">Save</button></sc-if></div></div></div>
<div ref="{{ strip }}" onPointerMove="{{ scrub }}" onPointerDown="{{ scrub }}" role="group" aria-label="All entries, oldest to newest" style="position: relative; flex: none; height: 92px; display: flex; align-items: flex-end; touch-action: none"><sc-for list="{{ slivers }}" as="v" hint-placeholder-count="30"><button onClick="{{ v.go }}" onFocus="{{ v.go }}" aria-label="{{ v.label }}" style="flex: 1 1 0; min-width: 0; height: 100%; padding: 0; border: 0; background: transparent; display: flex; align-items: flex-end; cursor: pointer"><i class="sl" style="display: block; width: 100%; height: {{ v.h }}; background: {{ v.c }}; opacity: {{ v.o }}"></i></button></sc-for></div>
</div></div></div></sc-if>""",'#1a2233'),SUM+"""
  mix(a, b, t) { const p = (h, i) => parseInt(h.slice(i, i + 2), 16), q = (i) => Math.round(p(a, i) + (p(b, i) - p(a, i)) * t).toString(16).padStart(2, '0'); return '#' + q(1) + q(3) + q(5); }
  lum(h) { const p = (i) => Math.pow(parseInt(h.slice(i, i + 2), 16) / 255, 2.2); return p(1) * 0.2126 + p(3) * 0.7152 + p(5) * 0.0722; }
  hue(m) { const K = [[0, '#131842', '#2a3270'], [300, '#1f2560', '#3a4390'], [380, '#e98f8c', '#ffc6a0'], [450, '#ffc3a1', '#fff0b5'], [570, '#a9dbf0', '#fff7cd'], [780, '#7cc4ee', '#fff3b8'], [930, '#8dc9ea', '#fff0ae'], [1020, '#ffc27a', '#fff0b0'], [1090, '#f58a63', '#ffd08a'], [1160, '#8a4d9c', '#ff9d7a'], [1250, '#2f2c74', '#5553a8'], [1440, '#131842', '#2a3270']], i = Math.max(1, K.findIndex((k) => k[0] >= m)), a = K[i - 1], b = K[i], q = (m - a[0]) / (b[0] - a[0]); return [this.mix(a[1], b[1], q), this.mix(a[2], b[2], q)]; }
  inkOn(c) { const l = this.lum(c); return 1.05 / (l + 0.05) > (l + 0.05) / 0.06 ? '#ffffff' : '#141a30'; }
  win = (n) => { if (n && n !== this.wn) { this.wn = n; n.addEventListener('wheel', (ev) => { if (this.state.editId !== null) return; ev.preventDefault(); this.acc = (this.acc || 0) + (Math.abs(ev.deltaX) > Math.abs(ev.deltaY) ? ev.deltaX : ev.deltaY); if (Math.abs(this.acc) < 50) return; const k = Math.sign(this.acc); this.acc = 0; this.setState((s) => ({ f: Math.max(0, Math.min(s.entries.length - 1, s.f + k)) })); }, { passive: false }); } };
  strip = (n) => { this.sn = n; };
  scrub = (ev) => { if (!this.sn || this.state.editId !== null) return; const b = this.sn.getBoundingClientRect(), n = this.state.entries.length, i = n - 1 - Math.max(0, Math.min(n - 1, Math.floor((ev.clientX - b.left) / b.width * n))); if (i !== this.state.f) this.setState({ f: i }); };
  renderVals() {
    const s = this.state, b = this.shared(380), all = this.sorted(), n = all.length, f = Math.min(s.f, n - 1), e = all[f], [bg, sun] = this.hue(e.m), day = e.m > 340 && e.m < 1200, u = day ? (e.m - 340) / 860 : ((e.m + 1440 - 1200) % 1440) / 580, q = s.q.trim(), [pb] = this.hue(this.now());
    if (this.lf !== e.id) { this.lf = e.id; this.fl = !this.fl; }
    const len = e.text.length, small = typeof window !== 'undefined' && window.innerWidth < 560, max = len < 50 ? 54 : len < 95 ? 45 : len < 150 ? 36 : 29;
    return { ...b, bg, sun: this.mix(bg, sun, day ? 0.82 : 0.6), ink: this.inkOn(this.mix(bg, sun, 0.2)), peekBg: pb, peekInk: this.inkOn(pb), sr: day ? '210px' : '130px', sx: 8 + u * 84 + '%', sy: 82 - Math.sin(u * Math.PI) * 60 + '%', win: this.win, strip: this.strip, scrub: this.scrub, size: (small ? Math.round(max * 0.72) : max) + 'px', turn: (this.fl ? 'up' : 'upp') + ' .45s cubic-bezier(.2,.8,.2,1)',
      one: { ...this.row(e), when: this.dayName(e.d) + ', ' + this.time(e.m) },
      slivers: all.map((x, i) => { const d = Math.abs(i - f), m = !q || this.hit(x); return { c: this.hue(x.m)[i === f ? 1 : 0] === bg && i !== f ? this.mix(bg, this.inkOn(bg), 0.22) : i === f ? this.inkOn(bg) : this.mix(this.hue(x.m)[0], '#ffffff', 0.12), h: Math.max(14, 14 + 66 * Math.exp(-d * d / 5)) + 'px', o: m ? 1 : 0.18, label: this.dayName(x.d) + ', ' + this.time(x.m), go: () => { if (this.state.editId === null) this.setState({ f: i }); } }; }).reverse(),
      find: (ev) => { const v = ev.target.value, i = all.findIndex((x) => v.trim() && x.text.toLowerCase().includes(v.trim().toLowerCase())); this.setState({ q: v, ...(i >= 0 ? { f: i } : {}) }); }, blind: s.leaving ? 'lidshut .36s cubic-bezier(.6,0,.8,.4) both' : 'lidopen .55s cubic-bezier(.2,.9,.2,1)' };
  }""")
