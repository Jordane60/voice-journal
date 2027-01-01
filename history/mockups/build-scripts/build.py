import json,datetime
E=[ # day offset, minutes, kind, text
(0,512,'quick note',"Woke up before the alarm and the whole street was quiet."),
(0,565,'dictation',"Leftover pie for breakfast, no regrets. I want to keep today slow. Fix the squeaky kitchen drawer, call Aunt Rosa back, and then nothing at all until the film tonight."),
(0,742,'quick note',"The drawer was one loose screw. Two years of squeaking, one loose screw."),
(1,640,'dictation',"The kids next door built a snowman with a colander for a hat. We stood at the window with coffee and watched them argue about the arms for about ten minutes. Best show on this week."),
(1,1290,'quick note',"Too much food, exactly enough people."),
(2,1105,'typed',"Wrapped the last present with a map because the paper ran out. Looks better than the others."),
(3,455,'quick note',"Idea: label the spice jars on the lids, not the sides."),
(3,1330,'quick note',"Read forty pages and didn't touch my phone once."),
(4,800,'dictation',"Walked the long way round the reservoir. The water was completely flat and there was one heron standing on the old jetty like it owned the place. I should bring the good camera next time and go earlier, before the dog walkers."),
(5,22,'quick note',"Can't sleep. The wind sounds like the sea tonight."),
(5,530,'quick note',"Porridge with burnt sugar on top. Write that one down."),
(6,1180,'dictation',"Pottery class, week three. My bowl collapsed again, but slower than last time, which the teacher says is progress. Everyone's bowls look like the person who made them."),
(7,610,'quick note',"The bakery on Mill Lane does a rye loaf on Saturdays only."),
(7,1015,'typed',"Paint colour for the hallway: the green from the old library doors."),
(8,1260,'quick note',"Rang Sam. Forty minutes about nothing, felt great."),
(9,480,'quick note',"New running shoes. Suspiciously fast."),
(9,845,'quick note',"Lunch outside in December, coat on, sun out."),
(10,1395,'dictation',"I keep thinking about what Priya said, that you don't need a reason to start something, you only need a Tuesday. So on Tuesday I'm going to start the garden plan. Raised beds by the fence, herbs near the door, and one ridiculous sunflower."),
(11,700,'quick note',"The train was late, and I got to finish the chapter."),
(13,515,'quick note',"Frost on the inside of the shed window, like feathers."),
(13,1120,'quick note',"Soup tip: add the lemon after the heat is off."),
(14,955,'dictation',"Finally cleared the box room. Found the postcards from the Lisbon trip, a key that fits nothing, and my old sketchbook. Some of the drawings are honestly not bad. Keeping the key too."),
(15,1310,'quick note',"Learned three chords. My fingers have filed a complaint."),
(16,560,'quick note',"Overheard at the market: these apples have opinions."),
(17,1230,'typed',"Film list: the one with the lighthouse, the one Sam won't stop quoting."),
(18,445,'quick note',"Pink sky for about ninety seconds."),
(18,1065,'dictation',"The garden plan is on paper now. It's mostly arrows. If the beds go in by March there's time for beans, and I can borrow the big drill from next door instead of buying one."),
(20,780,'quick note',"Found a shortcut through the allotments."),
(21,1350,'quick note',"Good tired today, not bad tired."),
(22,625,'dictation',"Pancakes went wrong and then went right. The trick was a hotter pan and more patience, which is probably true of other things as well."),
(23,1140,'quick note',"The choir practises on Thursdays with the windows open."),
(24,35,'quick note',"Dreamt the house had one more room."),
(25,900,'quick note',"Returned the library books. Left with more library books."),
(26,1205,'dictation',"Pottery class, week one. I made something. It might be a cup. The clay does whatever you're worried it will do, so the whole evening is really about not worrying."),
(28,735,'quick note',"Heron at the reservoir again, same post."),
(29,1275,'typed',"Try the café with the blue door before it gets famous."),
(30,500,'quick note',"First proper frost. Scraped the car with a library card."),
(31,1045,'dictation',"Started talking to this thing instead of typing. It feels odd for the first ten seconds and then it doesn't. I say more than I'd write, and it sounds more like me."),
(33,820,'quick note',"The big oak dropped all its leaves in one afternoon."),
(34,1160,'quick note',"Note to self: the good scissors live in the blue tin."),
]
data=json.dumps([list(e) for e in E],ensure_ascii=False)
COMMON='''
  state = { entries: this.seed(), q: '', editId: null, draft: '', rec: false, recS: 0, day: 0, open: 1, turn: 0, hover: null };
  seed() {
    return DATA.map((r, i) => ({ id: i, d: r[0], m: r[1], kind: r[2], text: r[3], secs: r[2] === 'typed' ? 0 : Math.max(3, Math.round(r[3].split(' ').length / 2.4)) }));
  }
  date(d, o) { const x = new Date(2026, 11, 26 - d); return x.toLocaleDateString('en-US', o); }
  time(m) { const h = Math.floor(m / 60); return (h % 12 || 12) + ':' + String(m % 60).padStart(2, '0') + (h < 12 ? ' AM' : ' PM'); }
  meta(e) { return this.time(e.m) + ' · ' + e.kind + (e.secs ? ' · ' + e.secs + 's' : ''); }
  hit(e) { const q = this.state.q.trim().toLowerCase(); return !q || e.text.toLowerCase().includes(q); }
  still() { return window.matchMedia('(prefers-reduced-motion: reduce)').matches; }
  row(e) {
    const editing = this.state.editId === e.id;
    return { ...e, time: this.time(e.m), meta: this.meta(e), editing, reading: !editing,
      edit: () => this.setState({ editId: e.id, draft: e.text }),
      save: () => this.setState((s) => ({ editId: null, entries: s.entries.map((x) => x.id === e.id ? { ...x, text: s.draft } : x) })) };
  }
  record() {
    if (!this.state.rec) {
      this.setState({ rec: true, recS: 0, day: 0, q: '', open: null, editId: null });
      this.timer = setInterval(() => this.setState((s) => ({ recS: s.recS + 1 })), 1000);
      return;
    }
    clearInterval(this.timer);
    const n = new Date();
    this.setState((s) => { const id = s.entries.length; return { rec: false, q: '', day: 0, open: id, entries: [{ id, d: 0, m: n.getHours() * 60 + n.getMinutes(), kind: 'quick note', secs: Math.max(1, s.recS), text: 'Your words would land here a moment after you stop talking.' }, ...s.entries] }; });
  }
  componentWillUnmount() { clearInterval(this.timer); clearTimeout(this.t2); }
  base() {
    const s = this.state;
    return { q: s.q, draft: s.draft, rec: s.rec, recTime: '0:' + String(s.recS % 60).padStart(2, '0'), recLabel: s.rec ? 'Stop' : 'Dictate',
      setQ: (ev) => this.setState({ q: ev.target.value }), clearQ: () => this.setState({ q: '' }), hasQ: !!s.q.trim(),
      setDraft: (ev) => this.setState({ draft: ev.target.value }), record: () => this.record() };
  }
'''.replace('DATA',data)
PILL='''<sc-if value="{{ rec }}" hint-placeholder-val="{{ false }}"><div role="status" style="position: fixed; left: 50%; bottom: 24px; transform: translateX(-50%); display: flex; align-items: center; gap: 12px; padding: 12px 20px; border-radius: 99px; background: PBG; color: PFG; font-size: 15px; white-space: nowrap; z-index: 9"><span aria-hidden="true" style="display: flex; align-items: center; gap: 3px; height: 20px"><i class="bar" style="width: 3px; height: 8px; border-radius: 2px; background: PAC; animation-delay: -0.1s"></i><i class="bar" style="width: 3px; height: 14px; border-radius: 2px; background: PAC; animation-delay: -0.5s"></i><i class="bar" style="width: 3px; height: 20px; border-radius: 2px; background: PAC; animation-delay: -0.3s"></i><i class="bar" style="width: 3px; height: 11px; border-radius: 2px; background: PAC; animation-delay: -0.7s"></i><i class="bar" style="width: 3px; height: 17px; border-radius: 2px; background: PAC; animation-delay: -0.2s"></i><i class="bar" style="width: 3px; height: 9px; border-radius: 2px; background: PAC; animation-delay: -0.6s"></i></span><span>Listening</span><span style="font-variant-numeric: tabular-nums">{{ recTime }}</span></div></sc-if>'''
def page(name,title,fonts,css,body,js,props='{"$preview":{"width":1080,"height":740}}'):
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
@keyframes bar{{0%,100%{{transform:scaleY(.35)}}50%{{transform:scaleY(1)}}}}.bar{{animation:bar .9s ease-in-out infinite}}
button{{-webkit-tap-highlight-color:transparent}}
@media (prefers-reduced-motion: reduce){{*{{transition:none!important;animation:none!important}}}}
</style>
</helmet>
{body}
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{props}'>
class Component extends DCLogic {{{COMMON}
{js}
}}
</script>
</body>
</html>
''')
def pill(bg,fg,ac): return PILL.replace('PBG',bg).replace('PFG',fg).replace('PAC',ac)

# ---------- 1 Headlines
page('Main.dc.html','Headlines','family=Archivo:wdth,wght@75..125,400..700','''body{margin:0;background:#fff}a{color:#0b0b0b}a:hover{color:#444}
input::placeholder{color:#5c5c5c;opacity:1}
button:focus-visible,input:focus-visible,textarea:focus-visible{outline:3px solid #2b4bff;outline-offset:-3px}
.line{transition:transform 2.4s cubic-bezier(.3,0,.2,1)}
.row:hover .line,.row:focus-visible .line{transform:translateX(min(0px,calc(-100% + 88vw)))}
.row:hover{background:#ffe1ee}
.open .row:hover{background:transparent}
@keyframes unfold{from{clip-path:inset(0 0 100% 0);transform:translateY(-18px)}to{clip-path:inset(0);transform:none}}
.body{animation:unfold .38s cubic-bezier(.2,.8,.2,1)}
@media(hover:none){.clip{overflow-x:auto!important;scrollbar-width:none}.row:hover .line{transform:none}}
@media(max-width:700px){.row{grid-template-columns:1fr!important;row-gap:2px}.body{padding-left:24px!important}}''',
'''<div style="min-height: 100vh; background: #ffffff; color: #0b0b0b; font-family: Archivo, sans-serif">
<header style="display: flex; flex-wrap: wrap; align-items: stretch; border-bottom: 4px solid #0b0b0b; position: sticky; top: 0; background: #ffffff; z-index: 5">
<h1 style="margin: 0; padding: 14px 24px; font-size: 26px; font-weight: 600; letter-spacing: -0.02em">Journal</h1>
<input aria-label="Search entries" placeholder="Search" value="{{ q }}" onChange="{{ setQ }}" style="flex: 1 1 100px; min-width: 0; min-height: 60px; box-sizing: border-box; border: 0; border-left: 4px solid #0b0b0b; padding: 0 20px; font: 400 20px Archivo, sans-serif; color: #0b0b0b; background: transparent; border-radius: 0">
<button onClick="{{ record }}" style="border: 0; background: #ff6fae; color: #0b0b0b; font: 600 20px Archivo, sans-serif; padding: 0 22px; min-height: 60px; cursor: pointer">{{ recLabel }}</button>
</header>
<main style="overflow-x: clip">
<sc-if value="{{ rec }}" hint-placeholder-val="{{ false }}"><div class="body" style="padding: 14px 24px; background: #ff6fae; border-bottom: 4px solid #0b0b0b; display: flex; align-items: baseline; justify-content: space-between; font-size: clamp(48px, 11vw, 150px); line-height: 1; letter-spacing: -0.045em; font-weight: 500"><span>Listening</span><span style="font-variant-numeric: tabular-nums">{{ recTime }}</span></div></sc-if>
<sc-for list="{{ groups }}" as="g" hint-placeholder-count="3"><section>
<h2 style="margin: 0; padding: 20px 24px 10px; font-size: 20px; font-weight: 600; border-bottom: 2px solid #0b0b0b">{{ g.label }}</h2>
<sc-for list="{{ g.rows }}" as="r" hint-placeholder-count="3"><article class="{{ r.cls }}" style="border-bottom: 2px solid #0b0b0b; background: {{ r.bg }}; transition: background .25s">
<button class="row" aria-expanded="{{ r.isOpen }}" onClick="{{ r.toggle }}" style="display: grid; grid-template-columns: 200px minmax(0, 1fr); align-items: center; width: 100%; box-sizing: border-box; border: 0; background: transparent; color: inherit; font-family: inherit; text-align: left; padding: 10px 0 10px 24px; cursor: pointer; overflow: hidden">
<span style="font-size: 14px; line-height: 1.3; position: relative">{{ r.meta }}</span>
<sc-if value="{{ r.shut }}" hint-placeholder-val="{{ true }}"><span class="clip" style="overflow: hidden; display: block; min-width: 0"><span class="line" style="display: inline-block; white-space: nowrap; font-size: {{ r.size }}; line-height: 1.12; letter-spacing: -0.03em; font-weight: 500">{{ r.line }}</span></span></sc-if>
<sc-if value="{{ r.isOpen }}" hint-placeholder-val="{{ false }}"><span style="justify-self: end; padding-right: 24px; font-size: 14px; font-weight: 600">Close</span></sc-if>
</button>
<sc-if value="{{ r.isOpen }}" hint-placeholder-val="{{ false }}"><div class="body" style="padding: 0 24px 24px 224px; display: flex; flex-direction: column; gap: 16px; align-items: flex-start">
<sc-if value="{{ r.reading }}" hint-placeholder-val="{{ true }}"><p style="margin: 0; font-size: clamp(28px, 4vw, 52px); line-height: 1.12; letter-spacing: -0.025em; font-weight: 500; text-wrap: pretty">{{ r.text }}</p><button onClick="{{ r.edit }}" style="min-height: 44px; padding: 0 20px; border: 2px solid #0b0b0b; background: transparent; color: #0b0b0b; font: 600 16px Archivo, sans-serif; cursor: pointer">Edit</button></sc-if>
<sc-if value="{{ r.editing }}" hint-placeholder-val="{{ false }}"><textarea aria-label="Entry text" value="{{ draft }}" onChange="{{ setDraft }}" rows="5" style="width: 100%; max-width: 760px; box-sizing: border-box; font: 400 22px/1.45 Archivo, sans-serif; color: #0b0b0b; background: #ffffff; border: 2px solid #0b0b0b; padding: 14px; border-radius: 0"></textarea><button onClick="{{ r.save }}" style="min-height: 44px; padding: 0 20px; border: 2px solid #0b0b0b; background: #0b0b0b; color: #ffffff; font: 600 16px Archivo, sans-serif; cursor: pointer">Save</button></sc-if>
</div></sc-if>
</article></sc-for>
</section></sc-for>
<sc-if value="{{ none }}" hint-placeholder-val="{{ false }}"><p style="margin: 0; padding: 40px 24px; font-size: 40px; letter-spacing: -0.03em">You haven’t said that yet.</p></sc-if>
</main>
'''+pill('#0b0b0b','#ffffff','#ff6fae')+'</div>',
'''  lead(t) {
    const q = this.state.q.trim().toLowerCase(), i = q ? t.toLowerCase().indexOf(q) : 0;
    if (i < 14) return t;
    return '… ' + t.slice(t.lastIndexOf(' ', i - 5) + 1);
  }
  renderVals() {
    const groups = [];
    this.state.entries.filter((e) => this.hit(e)).sort((a, b) => a.d - b.d || b.m - a.m).forEach((e) => {
      let g = groups[groups.length - 1];
      if (!g || g.d !== e.d) { g = { d: e.d, label: e.d === 0 ? 'Today' : this.date(e.d, { weekday: 'long', month: 'long', day: 'numeric' }), rows: [] }; groups.push(g); }
      const isOpen = this.state.open === e.id;
      g.rows.push({ ...this.row(e), line: this.lead(e.text), isOpen, shut: !isOpen, cls: isOpen ? 'open' : '', bg: isOpen ? '#ff9cc7' : '#ffffff',
        size: e.secs > 12 ? 'clamp(40px, 7.4vw, 104px)' : e.secs > 4 ? 'clamp(32px, 5vw, 72px)' : 'clamp(26px, 3.4vw, 48px)',
        toggle: () => this.setState({ open: isOpen ? null : e.id, editId: null }) });
    });
    return { ...this.base(), groups, none: !groups.length };
  }''')

# ---------- 2 Tide
page('Tide.dc.html','Voice tide','family=Hanken+Grotesk:wght@400;500;600','''body{margin:0;background:#f1f4fb}a{color:#1b2250}a:hover{color:#3457f0}
input::placeholder{color:#565d7e;opacity:1}
button:focus-visible,input:focus-visible,textarea:focus-visible{outline:3px solid #3457f0;outline-offset:2px}
.day svg{transition:transform .28s cubic-bezier(.2,.8,.2,1),opacity .25s;transform-origin:50% 100%}
.day path{transition:opacity .2s}
@keyframes drop{from{transform:translateY(-22px)}to{transform:none}}
.live{animation:drop .45s cubic-bezier(.5,0,.8,1)}
@keyframes riseA{from{transform:translateY(16px);opacity:.2}to{transform:none;opacity:1}}
@keyframes riseB{from{transform:translateY(16px);opacity:.2}to{transform:none;opacity:1}}
.sea{direction:rtl;overflow-x:auto;overflow-y:hidden;scrollbar-width:none}
@media(max-width:760px){.sky{margin-bottom:-120px!important}.find{order:3;flex:1 0 100%!important}}''',
'''<div style="min-height: 100vh; box-sizing: border-box; background: #f1f4fb; color: #1b2250; font-family: 'Hanken Grotesk', sans-serif; display: flex; flex-direction: column">
<header style="display: flex; flex-wrap: wrap; align-items: center; gap: 12px 16px; padding: 24px 32px 0">
<h1 style="margin: 0 auto 0 0; font-size: 30px; font-weight: 500; letter-spacing: -0.02em">Journal</h1>
<input aria-label="Search entries" placeholder="Search" class="find" value="{{ q }}" onChange="{{ setQ }}" style="flex: 0 1 260px; min-width: 0; height: 44px; box-sizing: border-box; border: 0; border-bottom: 2px solid #1b2250; background: transparent; padding: 0 4px; font: 400 17px 'Hanken Grotesk', sans-serif; color: #1b2250; border-radius: 0">
<button onClick="{{ record }}" style="height: 44px; padding: 0 22px; border: 0; border-radius: 4px; background: #1b2250; color: #ffffff; font: 600 16px 'Hanken Grotesk', sans-serif; cursor: pointer">{{ recLabel }}</button>
</header>
<div class="sky" style="padding: 28px 32px 0; margin-bottom: -150px; pointer-events: none; min-height: 150px; box-sizing: border-box">
<h2 style="margin: 0; font-size: clamp(44px, 7.6vw, 92px); line-height: 0.95; font-weight: 500; letter-spacing: -0.045em">{{ heading }}</h2>
<p style="margin: 10px 0 0; font-size: 17px; color: #474e70">{{ summary }}</p></div>
<div class="sea"><div onMouseLeave="{{ leave }}" style="direction: ltr; display: flex; align-items: flex-end; min-width: 840px; height: 336px; padding: 0 32px; box-sizing: border-box">
<sc-for list="{{ days }}" as="d" hint-placeholder-count="35"><button class="day" onClick="{{ d.pick }}" onMouseEnter="{{ d.enter }}" aria-label="{{ d.aria }}" aria-pressed="{{ d.on }}" style="flex: 1 1 0; min-width: 0; height: 100%; padding: 0; border: 0; background: transparent; cursor: pointer; display: flex; flex-direction: column; justify-content: flex-end; color: #1b2250; font-family: inherit">
<svg viewBox="0 0 2.6 24" aria-hidden="true" style="display: block; width: 100%; height: auto; opacity: {{ d.fade }}; transform: {{ d.lift }}; overflow: visible"><sc-for list="{{ d.waves }}" as="w" hint-placeholder-count="2"><path d="{{ w.d }}" fill="{{ w.fill }}" stroke="{{ w.stroke }}" stroke-width="0.12" opacity="{{ w.o }}"></path></sc-for><sc-for list="{{ d.live }}" as="w" hint-placeholder-count="0"><path class="live" d="{{ w.d }}" fill="{{ w.fill }}"></path></sc-for></svg>
<span style="display: block; height: 4px; margin: 6px 14% 0 0; background: {{ d.bar }}"></span>
<span style="font-size: 12px; line-height: 24px; height: 24px; white-space: nowrap; font-weight: {{ d.weight }}">{{ d.num }}</span>
</button></sc-for>
</div></div>
<div style="display: flex; flex-wrap: wrap; gap: 6px 20px; padding: 10px 32px 0; font-size: 14px; color: #474e70">
<span style="margin-right: auto">One square is one second of talking</span>
<span><b style="display: inline-block; width: 10px; height: 10px; margin-right: 7px; background: #1b2250"></b>Night</span>
<span><b style="display: inline-block; width: 10px; height: 10px; margin-right: 7px; background: #ffc21a"></b>Morning</span>
<span><b style="display: inline-block; width: 10px; height: 10px; margin-right: 7px; background: #ff6a3d"></b>Afternoon</span>
<span><b style="display: inline-block; width: 10px; height: 10px; margin-right: 7px; background: #3457f0"></b>Evening</span>
<span><b style="display: inline-block; width: 8px; height: 8px; margin-right: 7px; border: 1px solid #1b2250"></b>Typed</span>
</div>
<main style="display: flex; flex-wrap: wrap; gap: 20px 48px; padding: 32px">
<div style="flex: 1 1 120px">
<div style="display: flex; gap: 8px"><button aria-label="Earlier day" onClick="{{ older }}" style="width: 48px; height: 44px; border: 2px solid #1b2250; border-radius: 4px; background: transparent; cursor: pointer"><svg width="18" height="14" viewBox="0 0 18 14" aria-hidden="true"><path d="M8 1 2 7l6 6M2 7h15" fill="none" stroke="#1b2250" stroke-width="2"></path></svg></button><button aria-label="Later day" onClick="{{ newer }}" style="width: 48px; height: 44px; border: 2px solid #1b2250; border-radius: 4px; background: transparent; cursor: pointer"><svg width="18" height="14" viewBox="0 0 18 14" aria-hidden="true"><path d="m10 1 6 6-6 6M16 7H1" fill="none" stroke="#1b2250" stroke-width="2"></path></svg></button></div>
</div>
<div style="flex: 999 1 420px; min-width: 0; display: flex; flex-direction: column; gap: 26px">
<sc-for list="{{ rows }}" as="r" hint-placeholder-count="3"><article onMouseEnter="{{ r.enter }}" onMouseLeave="{{ r.leave }}" style="display: grid; grid-template-columns: 14px minmax(0, 1fr) auto; column-gap: 16px; align-items: start; animation: {{ r.anim }}">
<span aria-hidden="true" style="width: 14px; height: 14px; margin-top: 3px; box-sizing: border-box; background: {{ r.color }}; border: 1.5px solid {{ r.edge }}"></span>
<div style="min-width: 0"><p style="margin: 0 0 6px; font-size: 14px; color: #474e70">{{ r.when }}</p>
<sc-if value="{{ r.reading }}" hint-placeholder-val="{{ true }}"><p style="margin: 0; font-size: 19px; line-height: 1.5; max-width: 36em">{{ r.text }}</p></sc-if>
<sc-if value="{{ r.editing }}" hint-placeholder-val="{{ false }}"><textarea aria-label="Entry text" value="{{ draft }}" onChange="{{ setDraft }}" rows="4" style="width: 100%; box-sizing: border-box; font: 400 19px/1.5 'Hanken Grotesk', sans-serif; color: #1b2250; background: #ffffff; border: 2px solid #1b2250; border-radius: 4px; padding: 10px"></textarea></sc-if></div>
<sc-if value="{{ r.reading }}" hint-placeholder-val="{{ true }}"><button onClick="{{ r.edit }}" style="min-height: 44px; padding: 0 12px; border: 0; background: transparent; color: #2a48cf; font: 600 15px 'Hanken Grotesk', sans-serif; cursor: pointer">Edit</button></sc-if>
<sc-if value="{{ r.editing }}" hint-placeholder-val="{{ false }}"><button onClick="{{ r.save }}" style="min-height: 44px; padding: 0 12px; border: 0; background: transparent; color: #2a48cf; font: 600 15px 'Hanken Grotesk', sans-serif; cursor: pointer">Save</button></sc-if>
</article></sc-for>
</div>
</main>
'''+pill('#1b2250','#ffffff','#ffc21a')+'</div>',
'''  tone(m) { return m < 300 || m >= 1320 ? '#1b2250' : m < 720 ? '#ffc21a' : m < 1050 ? '#ff6a3d' : '#3457f0'; }
  rnd(a, b) { const x = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return x - Math.floor(x); }
  waves(d) {
    const es = this.state.entries.filter((e) => e.d === d).sort((a, b) => a.m - b.m);
    const n = es.reduce((t, e) => t + (e.secs || Math.ceil(e.text.split(' ').length / 2.4)), 0);
    const cells = [];
    for (let r = 0; r < 24; r++) for (let c = 0; c < 2; c++) cells.push({ r, c, k: r + (d ? this.rnd(d * 40 + r, c) * (1 + r * 0.3) : c / 9) });
    cells.sort((a, b) => a.k - b.k).length = Math.min(n, 48);
    cells.sort((a, b) => a.r - b.r || a.c - b.c);
    let i = 0;
    return es.map((e) => {
      const k = e.secs || Math.ceil(e.text.split(' ').length / 2.4);
      const p = cells.slice(i, i + k).map((q) => 'M' + (q.c + 0.07) + ' ' + (23 - q.r + 0.07) + 'h.86v.86h-.86z').join('');
      i += k;
      return { d: p, fill: e.secs ? this.tone(e.m) : '#f1f4fb', stroke: e.secs ? 'none' : '#1b2250', o: this.state.hover !== null && this.state.hover <= -100 && d === this.state.day && this.state.hover !== -100 - e.id ? 0.2 : 1 };
    });
  }
  live() {
    const out = [], n = new Date(), base = this.state.entries.filter((e) => e.d === 0).reduce((t, e) => t + (e.secs || 6), 0);
    for (let i = 0; i < Math.min(this.state.recS, 48 - base); i++) out.push({ d: 'M' + ((base + i) % 2 + 0.07) + ' ' + (23 - Math.floor((base + i) / 2) + 0.07) + 'h.86v.86h-.86z', fill: this.tone(n.getHours() * 60 + n.getMinutes()) });
    return out;
  }
  renderVals() {
    const s = this.state, b = this.base(), days = [];
    for (let d = 34; d >= 0; d--) {
      const on = !b.hasQ && s.day === d, es = s.entries.filter((e) => e.d === d), match = es.some((e) => this.hit(e));
      const first = d === 34 || this.date(d, { day: 'numeric' }) === '1';
      const near = s.hover === null || s.hover < 0 ? 0 : Math.max(0, 4 - Math.abs(s.hover - d)) / 4;
      days.push({ on, live: d === 0 && s.rec ? this.live() : [], lift: 'scaleY(' + (1 + near * near * 0.7) + ')', enter: () => this.setState({ hover: d }), waves: this.waves(d), fade: b.hasQ && !match ? 0.13 : 1, bar: on || (b.hasQ && match) ? '#1b2250' : 'transparent', weight: on ? 600 : 400,
        num: d === 34 ? 'Nov' : this.date(d, { day: 'numeric' }) === '1' ? 'Dec' : this.date(d, { day: 'numeric' }),
        aria: this.date(d, { month: 'long', day: 'numeric' }) + ', ' + es.length + ' entries', pick: () => this.setState({ day: d, q: '', editId: null }) });
    }
    const list = s.entries.filter((e) => b.hasQ ? this.hit(e) : e.d === s.day).sort((a, c) => a.d - c.d || c.m - a.m);
    const rows = list.map((e, i) => ({ ...this.row(e), enter: () => this.setState({ hover: -100 - e.id }), leave: () => this.setState({ hover: null }), anim: (s.day % 2 ? 'riseA' : 'riseB') + ' .42s cubic-bezier(.2,.8,.2,1) ' + i * 45 + 'ms backwards', color: e.secs ? this.tone(e.m) : 'transparent', edge: e.secs ? this.tone(e.m) : '#1b2250', when: (b.hasQ ? this.date(e.d, { month: 'short', day: 'numeric' }) + ', ' : '') + this.meta(e) }));
    const secs = list.reduce((t, e) => t + e.secs, 0), n = rows.length;
    return { ...b, days, rows, leave: () => this.setState({ hover: null }), heading: b.hasQ ? (n ? 'Found ' + n : 'Nothing yet') : s.day === 0 ? 'Today' : this.date(s.day, { weekday: 'long', month: 'long', day: 'numeric' }),
      summary: n ? n + (n === 1 ? ' entry' : ' entries') + (secs ? ', ' + secs + ' seconds of talking' : '') : b.hasQ ? 'No entry has those words.' : 'A quiet day.',
      older: () => this.setState({ day: Math.min(34, s.day + 1), q: '', editId: null }), newer: () => this.setState({ day: Math.max(0, s.day - 1), q: '', editId: null }) };
  }''')

# ---------- 3 Flip book
page('Flipbook.dc.html','Flip book','family=Literata:opsz,wght@7..72,400;7..72,500&family=Figtree:wght@400;500;600','''body{margin:0;background:#120f1c}a{color:#e9e4ff}a:hover{color:#fff}
input::placeholder{color:#5b5668;opacity:1}
button:focus-visible,input:focus-visible,textarea:focus-visible{outline:3px solid #8f7bff;outline-offset:2px}
.leaf{transition:flex-grow .2s ease-out,transform .2s ease-out,background .15s}
.leaf:hover,.leaf:focus-visible{transform:translateY(-12px)}
input[type=range]{accent-color:#ffd93b}
@keyframes blink{50%{opacity:0}}
@keyframes fwd{from{transform:rotateY(0)}to{transform:rotateY(-180deg)}}
@keyframes back{from{transform:rotateY(-180deg)}to{transform:rotateY(0)}}
@media(max-width:760px){.book{flex-direction:column;height:auto!important;padding:0 12px!important}.edge{width:100%!important;height:44px!important;flex:none!important;flex-direction:row!important}.pg{flex:none!important;width:100%!important}.turn{display:none}.lp{padding:24px!important}.rp{padding:24px!important;overflow:visible!important}.leaf{height:100%!important}}''',
'''<div style="min-height: 100vh; box-sizing: border-box; background: #120f1c; color: #f3f1f8; font-family: Figtree, sans-serif; display: flex; flex-direction: column; justify-content: center; gap: 14px; padding: 28px 0">
<div class="book" style="display: flex; align-items: stretch; height: 556px; max-width: 1240px; width: 100%; box-sizing: border-box; margin: 0 auto; padding: 0 28px; perspective: 2200px">
<nav class="edge" aria-label="Earlier days" style="flex: 0 1 130px; min-width: 60px; display: flex; padding: 8px 0"><sc-for list="{{ before }}" as="d" hint-placeholder-count="12"><button class="leaf" onClick="{{ d.pick }}" onMouseEnter="{{ d.enter }}" onMouseLeave="{{ d.leave }}" onFocus="{{ d.enter }}" onBlur="{{ d.leave }}" aria-label="{{ d.aria }}" style="flex: {{ d.grow }} 1 0; min-width: 2px; height: {{ d.h }}; align-self: center; padding: 0; border: 0; border-left: 1px solid #a69fbd; background: {{ d.bg }}; cursor: pointer; border-radius: 2px 0 0 2px"></button></sc-for></nav>
<section class="pg lp" style="flex: 0.8 1 0; min-width: 0; box-sizing: border-box; padding: 36px 32px; background: #ffd93b; color: #1c1630; display: flex; flex-direction: column; gap: 14px; border-radius: 3px 0 0 3px">
<p style="margin: 0; font-size: 16px; font-weight: 500">{{ weekday }}</p>
<h1 style="margin: 0; font-family: Literata, serif; font-size: clamp(64px, 11vw, 148px); line-height: 0.86; font-weight: 400; letter-spacing: -0.05em">{{ num }}</h1>
<p style="margin: 0 0 auto; font-family: Literata, serif; font-size: 26px">{{ month }}</p>
<input aria-label="Search entries" placeholder="Search the book" value="{{ q }}" onChange="{{ setQ }}" style="width: 100%; min-width: 0; height: 48px; box-sizing: border-box; border: 0; border-radius: 3px; background: #fff3bd; padding: 0 14px; font: 400 16px Figtree, sans-serif; color: #1c1630">
<button onClick="{{ record }}" style="height: 48px; border: 0; border-radius: 3px; background: #1c1630; color: #ffffff; font: 600 16px Figtree, sans-serif; cursor: pointer">{{ recLabel }}</button>
</section>
<section class="pg" style="flex: 1.25 1 0; min-width: 0; position: relative; perspective: 4200px; perspective-origin: 0 50%; background: #f7f7fb; color: #1c1630; border-radius: 0 3px 3px 0">
<div class="rp" style="height: 100%; box-sizing: border-box; overflow-y: auto; padding: 36px 40px; display: flex; flex-direction: column; gap: 26px">
<sc-if value="{{ rec }}" hint-placeholder-val="{{ false }}"><p style="margin: 0; font-family: Literata, serif; font-size: 20px; color: #5a3fd6">Listening <span aria-hidden="true" style="display: inline-block; width: 2px; height: 22px; vertical-align: -4px; background: #5a3fd6; animation: blink 1s steps(1) infinite"></span></p></sc-if>
<sc-for list="{{ rows }}" as="r" hint-placeholder-count="3"><article>
<div style="display: flex; align-items: center; justify-content: space-between; gap: 12px"><p style="margin: 0; font-size: 14px; color: #5b5668">{{ r.when }}</p>
<sc-if value="{{ r.reading }}" hint-placeholder-val="{{ true }}"><button onClick="{{ r.edit }}" style="min-height: 44px; padding: 0 8px; border: 0; background: transparent; color: #5a3fd6; font: 600 15px Figtree, sans-serif; cursor: pointer">Edit</button></sc-if>
<sc-if value="{{ r.editing }}" hint-placeholder-val="{{ false }}"><button onClick="{{ r.save }}" style="min-height: 44px; padding: 0 8px; border: 0; background: transparent; color: #5a3fd6; font: 600 15px Figtree, sans-serif; cursor: pointer">Save</button></sc-if></div>
<sc-if value="{{ r.reading }}" hint-placeholder-val="{{ true }}"><p style="margin: 0; font-family: Literata, serif; font-size: 20px; line-height: 1.5">{{ r.text }}</p></sc-if>
<sc-if value="{{ r.editing }}" hint-placeholder-val="{{ false }}"><textarea aria-label="Entry text" value="{{ draft }}" onChange="{{ setDraft }}" rows="5" style="width: 100%; box-sizing: border-box; font: 400 20px/1.5 Literata, serif; color: #1c1630; background: #ffffff; border: 2px solid #5a3fd6; border-radius: 3px; padding: 10px"></textarea></sc-if>
</article></sc-for>
<sc-if value="{{ blank }}" hint-placeholder-val="{{ false }}"><p style="margin: auto; font-family: Literata, serif; font-size: 24px; color: #5b5668">{{ blankText }}</p></sc-if>
</div>
<sc-if value="{{ turning }}" hint-placeholder-val="{{ false }}"><div class="turn" aria-hidden="true" style="position: absolute; inset: 0; background: #ffffff; border-right: 6px solid #cfcbdd; box-sizing: border-box; transform-origin: 0 50%; animation: {{ turnAnim }}"></div></sc-if>
</section>
<nav class="edge" aria-label="Later days" style="flex: 0 1 130px; min-width: 60px; display: flex; padding: 8px 0"><sc-for list="{{ after }}" as="d" hint-placeholder-count="12"><button class="leaf" onClick="{{ d.pick }}" onMouseEnter="{{ d.enter }}" onMouseLeave="{{ d.leave }}" onFocus="{{ d.enter }}" onBlur="{{ d.leave }}" aria-label="{{ d.aria }}" style="flex: {{ d.grow }} 1 0; min-width: 2px; height: {{ d.h }}; align-self: center; padding: 0; border: 0; border-right: 1px solid #a69fbd; background: {{ d.bg }}; cursor: pointer; border-radius: 0 2px 2px 0"></button></sc-for><sc-for list="{{ unwritten }}" as="u" hint-placeholder-count="16"><i aria-hidden="true" style="flex: 1 1 0; min-width: 0; height: {{ u.h }}; align-self: center; border-right: 1px solid #a69fbd; background: #dcd8e6"></i></sc-for></nav>
</div>
<p style="margin: 0; padding: 0 20px; text-align: center; font-size: 16px; line-height: 24px; min-height: 24px; color: #d6d1e6; overflow: hidden; white-space: nowrap; text-overflow: ellipsis">{{ peek }}</p>
<div style="display: flex; align-items: center; justify-content: center; gap: 20px; padding: 0 16px"><button onClick="{{ older }}" style="min-height: 44px; padding: 0 14px; border: 0; background: transparent; color: #f3f1f8; font: 600 16px Figtree, sans-serif; cursor: pointer">Earlier</button>
<input type="range" aria-label="Riffle through days" min="0" max="34" value="{{ slide }}" onChange="{{ riffle }}" style="flex: 0 1 420px; min-width: 0; height: 44px; cursor: pointer">
<button onClick="{{ newer }}" style="min-height: 44px; padding: 0 14px; border: 0; background: transparent; color: #f3f1f8; font: 600 16px Figtree, sans-serif; cursor: pointer">Later</button></div>
'''+pill('#f7f7fb','#1c1630','#5a3fd6').replace('bottom: 24px','bottom: 8px').replace('padding: 12px 20px','padding: 7px 18px')+'</div>',
'''  go(d) {
    const day = Math.max(0, Math.min(34, d));
    if (day === this.state.day && !this.state.q) return;
    const turn = this.still() ? 0 : day > this.state.day ? -1 : 1;
    clearTimeout(this.t2);
    this.setState({ day, turn, q: '', editId: null, hover: null });
    this.t2 = setTimeout(() => this.setState({ turn: 0 }), 480);
  }
  renderVals() {
    const s = this.state, b = this.base(), leaf = (d) => {
      const es = s.entries.filter((e) => e.d === d), t = es.reduce((n, e) => n + (e.secs || 4), 0), match = es.some((e) => this.hit(e));
      const near = s.hover === null ? 0 : Math.max(0, 3 - Math.abs(s.hover - d));
      return { grow: 1 + t / 9 + near * 2.5, bg: b.hasQ ? (match ? '#ffd93b' : '#b7b1c6') : s.hover === d ? '#ffd93b' : es.some((e) => e.kind === 'dictation') ? '#a898ff' : es.length ? '#f7f7fb' : '#c9c4d6', h: 'calc(100% - ' + Math.abs(d - s.day) * 0.32 + '%)',
        aria: this.date(d, { month: 'long', day: 'numeric' }), pick: () => this.go(d), enter: () => this.setState({ hover: d }), leave: () => this.setState({ hover: null }) };
    };
    const before = [], after = [];
    for (let d = 34; d > s.day; d--) before.push(leaf(d));
    for (let d = s.day - 1; d >= 0; d--) after.push(leaf(d));
    const rows = s.entries.filter((e) => b.hasQ ? this.hit(e) : e.d === s.day).sort((a, c) => a.d - c.d || c.m - a.m)
      .map((e) => ({ ...this.row(e), when: (b.hasQ ? this.date(e.d, { month: 'short', day: 'numeric' }) + ', ' : '') + this.meta(e) }));
    const h = s.hover === null ? s.day : s.hover, he = s.entries.filter((e) => e.d === h), hn = he.length;
    return { ...b, before, after, rows, blank: !rows.length, blankText: b.hasQ ? 'No page has those words.' : 'Nothing said this day.',
      weekday: b.hasQ ? 'In the whole book' : this.date(s.day, { weekday: 'long' }), num: b.hasQ ? String(rows.length) : this.date(s.day, { day: 'numeric' }), month: b.hasQ ? 'found' : this.date(s.day, { month: 'long' }),
      peek: this.date(h, { month: 'long', day: 'numeric' }) + ': ' + (hn ? he[0].text : 'an empty page'), slide: 34 - s.day, riffle: (ev) => this.go(34 - Number(ev.target.value)), unwritten: Array.from({ length: 16 }, (_, i) => ({ h: 'calc(100% - ' + (s.day + i + 1) * 0.32 + '%)' })),
      turning: s.turn !== 0, turnAnim: s.turn < 0 ? 'back .48s ease-in-out both' : 'fwd .48s ease-in-out both',
      older: () => this.go(s.day + 1), newer: () => this.go(s.day - 1) };
  }''')
b={}
for i,(f,t) in enumerate([('Main.dc.html','1. Headlines'),('Tide.dc.html','2. Voice tide'),('Flipbook.dc.html','3. Flip book')]):
    b[f]={"x":i*1160,"y":0,"w":1080,"h":740,"title":t,"expand":"fill","is_interactive":True}
json.dump({"v":3,"createdOnFiles":{"v":1,"at":"2026-12-26T13:10:00Z"},"title":"Journal window directions","launch":{"view":"canvas"},"pages":[],"boards":b,"order":list(b),"notes":{},"designSystems":[]},open('root/project/canvas.json','w'))
