s3=open('build3.py').read()
exec(s3[:s3.index("GSW='''")])

SHARED='''
  get held() { return this.dn; }
  get lit() { return this.state.pin ?? this.state.hot; }
  near(x, y, r) { return this.px !== undefined && Math.hypot(this.px - x, this.py - y) < r; }
  tone(m) { return m < 300 || m >= 1290 ? this.T[0] : m < 720 ? this.T[1] : m < 1050 ? this.T[2] : this.T[3]; }
  extra() {
    const s = this.state, e = this.shown(), n = s.entries.filter((x) => x.d === 0).length, len = e ? e.text.length : 0;
    const o = { fs: len > 140 ? '14px' : len > 60 ? '16px' : '20px' };
    if (!e) { o.reading = true; o.capText = s.rec ? 'Listening' : n + ' entries today'; }
    return o;
  }'''
CSS='''
.tile{container-type:size}
.art{position:absolute;left:0;top:0;width:100%;height:calc(100% - 112px)}
.cap{left:14px;right:14px;bottom:8px;height:100px;overflow:auto}
.cap button{pointer-events:auto!important}
@container (min-aspect-ratio: 9/5) and (max-height: 330px){.art{left:38%;width:62%;height:100%}.cap{right:auto;width:calc(38% - 24px);top:10px;height:auto}}
@container (max-width: 260px){.art{height:calc(100% - 150px)}.cap{height:138px}}'''

def sketch(name,title,face,fonts,bg,fg,js,drag=False):
    global out
    real=out
    def wrapped(n,t,f,css,body,j,w=1280,h=800):
        body=body.replace('style="position: absolute; inset: 0; width: 100%; height: 100%; display: block; touch-action: none"','class="art" style="display: block; touch-action: none"')
        body=body.replace(f'style="position: absolute; pointer-events: none; color: {fg}; transition: color .5s"',f'style="position: absolute; color: {fg}; --fs: {{{{ fs }}}}"')
        assert 'class="art"' in body and '--fs: {{ fs }}' in body, n
        real(n,t,f,css+CSS,body,j,w,h)
    out=wrapped
    ambient3(name,title,face,fonts,bg,fg,SHARED+js)
    out=real

def patch(js,pairs):
    for a,b in pairs:
        assert js.count(a)==1,a
        js=js.replace(a,b)
    return js
_sk=sketch
def sketch4(name,title,face,fonts,bg,fg,js,drag=False):
    js=js.replace('s.hot','this.lit')
    if name=='Loom.dc.html': js=patch(js,[("Math.max(5, Math.min(13,","Math.max(3, Math.min(15,")])
    if name=='Jar.dc.html':
        js=patch(js,[("this.step(J);\n  }","this.sim(J);\n  }"),("  step(J) {","  sim(J) {"),("if (!this.mq.matches) this.step(J);","if (!this.mq.matches) this.sim(J);")])
    if name=='Street.dc.html':
        js=patch(js,[("pan = this.px === undefined ? 0 : Math.max(0, 1 - this.px / w * 1.25) * Math.max(0, hw * 35 - w);","far = Math.max(0, (hw + 6) * 35 + 48 - w);"),
          ("this.pan = (this.pan || 0) + (pan - (this.pan || 0)) * 0.035;","""const pe = s.pin === null ? null : s.entries.find((e) => e.id === s.pin);
    if (pe && this.seen !== pe.id) this.off = (pe.d + 1) * (hw + 6) - hw / 2 + 24 - w / 2;
    this.seen = pe ? pe.id : null;
    if (s.rec) this.off = 0;
    this.off = Math.max(0, Math.min(far, this.off || 0));
    this.pan = this.to(this.pan || 0, this.off, this.dn ? 0.6 : 0.1);""")])
        js+='''
  drag(p, dx) { if (this.dn.sum >= 8) this.off = (this.off || 0) + dx; }
  wheel(d) { this.off = (this.off || 0) + d; }'''
    if name=='Reels.dc.html':
        js=patch(js,[("const end = x;","""const end = x;
    if (s.pin === null || this.held || s.rec) this.aim = undefined;
    else if (this.seen !== s.pin) { const q = L.find((a) => a[2].id === s.pin); if (q) this.aim = q[0] + q[1] / 2; }
    this.seen = s.pin;
    if (this.aim !== undefined) this.pos += (this.aim - this.pos) * (this.mq.matches ? 1 : 0.12);"""),
          ("else if (!this.held && Math.abs","else if (this.aim === undefined && !this.held && Math.abs"),
          ("|| (under && hit === null && this.py === undefined) ",""),])
        js+='''
  wheel(d) { this.pos += d; this.seen = this.state.pin; this.aim = undefined; }'''
    if name=='Shore.dc.html':
        js=patch(js,[("rows = list.slice(0, s.rec ? count - 1 : count);","size = s.rec ? count - 1 : count, at = list.findIndex((e) => e.id === s.pin), rows = list.slice(at >= size ? at - size + 1 : 0).slice(0, size);"),
          ("if (!e.live && this.py >","if (!e.live && this.px !== undefined && this.py >")])
    if name=='Shelf.dc.html':
        js=patch(js,[("list = this.sorted().slice(0, per * rows);","all = this.sorted(), at = all.findIndex((e) => e.id === s.pin), list = all.slice(at >= per * rows - 1 ? at - per * rows + 2 : 0).slice(0, per * rows);")])
    _sk(name,title,face,fonts,bg,fg,js)

s4=open('build4.py').read()
exec(s4[s4.index('# 1 Loom'):].replace("sketch('","sketch4('"))
