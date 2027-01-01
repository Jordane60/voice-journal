import re
s=open('project/Loom.orig.html').read()
# --- template
s=s.replace('''.cap{left:14px;right:14px;bottom:8px;height:100px;overflow:auto}''','''.cap{left:16px;right:16px;bottom:8px;height:100px;overflow:auto}''')
s=re.sub(r'@container \(min-aspect-ratio: 9/5\).*?\n','@container (min-aspect-ratio: 3/2) and (max-height: 330px){.art{left:38%;width:62%;height:100%}.cap{right:auto;width:calc(38% - 28px);top:10px;height:auto}}\n',s)
s=re.sub(r'@container \(max-width: 260px\).*?\n','@container (max-width: 330px) and (min-height: 331px){.art{height:calc(100% - 142px)}.cap{height:130px}}\n@container (max-width: 330px) and (min-height: 460px){.art{height:calc(100% - 184px)}.cap{height:172px}}\n',s)
old='<canvas ref="{{ cv }}" aria-hidden="true" class="art" style="display: block; touch-action: none"></canvas>'
assert old in s
s=s.replace(old,old+'\n<canvas ref="{{ ov }}" aria-hidden="true" class="art" style="display: block; pointer-events: none"></canvas>')
# --- logic
a=s.index('  cv = (n) => {'); b=s.index('  shell() {')
s=s[:a]+open('engine.js').read()+s[b:]
s=s.replace("return { ...b, cv: this.cv, cap","return { ...b, cv: this.cv, ov: this.ov, cap")
a=s.index('  get held()'); b=s.index('</script>\n</body>')
s=s[:a]+open('tail.js').read()+s[b:]
# pieces no longer used
s=re.sub(r"  row\(e\) \{.*?\n  \}\n",'',s,flags=re.S)
s=s.replace("  hit(e) { const q = this.state.q.trim().toLowerCase(); return !q || e.text.toLowerCase().includes(q); }\n",'').replace("  meta(e) { return this.time(e.m) + ' · ' + e.kind + (e.secs ? ' · ' + e.secs + 's' : ''); }\n",'')
s=s.replace("this.t0 = performance.now() / 1000;\n","this.startLive();\n").replace("this.born = { id: e.id, t: performance.now() / 1000 };","this.endLive(e.id);")
open('project/Loom.dc.html','w').write(s)
s=open('project/Loom.dc.html').read()
s=s.replace(",\n      hour: this.clock(), hourName: this.time(this.clock()), setHour: (ev) => this.setState({ hour: +ev.target.value }) };"," };")
s=s.replace("s.scrub || this.date","this.date")
s=re.sub(r"state = \{.*?\};\n","state = { entries: this.seed(), editId: null, draft: '', rec: false, recS: 0, hot: null, pin: null, pulling: null, flash: null, lay: 'half' };\n",s,count=1)
s=s.replace("{ q: s.q, draft","{ draft").replace("setQ: (ev) => this.setState({ q: ev.target.value }), ","").replace("rec: false, q: '',","rec: false,")
open('project/Loom.dc.html','w').write(s)
s=open('project/Loom.dc.html').read()
a='display: flex; align-items: center; min-height: 32px; white-space: nowrap;'
assert a in s
s=s.replace(a,'display: flex; flex-wrap: wrap; align-items: center; min-height: 32px;')
a='rows="4" style="width: 100%;'
assert a in s
s=s.replace(a,'rows="3" style="display: block; width: 100%; height: calc(100% - 38px); min-height: 62px; resize: none;')
open('project/Loom.dc.html','w').write(s)
t=s.replace("componentDidMount() {","componentDidMount() { window.__l = this;").replace("this.slow > 0.026","false")
open('project/Test.dc.html','w').write(t)
for f in ('Loom','Test'):
    p=f'project/{f}.dc.html'; s=open(p).read()
    s=s.replace(".cap{right:auto;width:calc(38% - 28px);top:10px;height:auto}}",".cap{right:auto;width:calc(38% - 28px);top:10px;height:auto}}\n@container (max-width: 480px) and (max-height: 330px){.cap [aria-live]{flex:1 0 100%}.cap button:first-of-type{margin-left:-7px!important}}\n@container (max-width: 330px){.cap [aria-live]{flex:1 0 100%}.cap button:first-of-type{margin-left:-7px!important}}",1)
    open(p,'w').write(s)
