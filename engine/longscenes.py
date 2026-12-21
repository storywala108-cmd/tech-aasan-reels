"""Long YouTube guide (16:9, 1920x1080): one HyperFrames composition per chapter. Same brand looks as the reels.
Scene = {type, head, words:[[caption, spoken], ...], ...fields}; items appear on their "cue" word.
Types: open (chapter title), talk (2-4 points), page (official page picture), term (a REAL command + its REAL output
from the cloud run, never written by the AI), warn (an honest limit), end (subscribe + comment)."""
import html, json, os, re, shutil
from . import common as C
from .scenes import LOOKS, norm

E = lambda t: html.escape(str(t))
W, H = 1920, 1080

CSS = """*{margin:0;padding:0;box-sizing:border-box}html,body{width:1920px;height:1080px;overflow:hidden;background:%(b2)s}
:root{--y:%(y)s;--g:%(g)s;--r:%(r)s;--ink:%(ink)s}
#root{position:relative;width:1920px;height:1080px;overflow:hidden;font-family:ZMukta,ZPop,sans-serif;font-weight:800;color:#fff}
#bg{position:absolute;inset:0;background:radial-gradient(circle at 30%% 40%%,%(b0)s 0,%(b1)s 48%%,%(b2)s 85%%)}
#grid{position:absolute;left:-200px;top:-200px;width:2600px;height:1800px;opacity:.09;background-image:linear-gradient(#fff 2px,transparent 2px),linear-gradient(90deg,#fff 2px,transparent 2px);background-size:110px 110px}
.orb{position:absolute;border-radius:50%%;filter:blur(110px);opacity:.35}#o1{width:620px;height:620px;left:-180px;top:-120px;background:%(o1)s}#o2{width:560px;height:560px;right:-160px;bottom:-200px;background:%(o2)s;opacity:.2}
#brand{position:absolute;left:56px;top:34px;font-size:34px;line-height:1.3}#brand b{color:var(--y)}
#chap{position:absolute;right:56px;top:36px;font-size:28px;line-height:1.3;padding:4px 22px;border-radius:24px;background:rgba(255,255,255,.12)}
.scene{position:absolute;inset:0;opacity:0}.a{position:absolute}
.hd{position:absolute;left:120px;right:120px;top:118px;line-height:1.2}.hd div{width:max-content;font-size:66px;white-space:nowrap}.hd .k{margin-top:6px;background:var(--y);color:var(--ink);padding:0 22px;border-radius:14px}.hd .k.r{background:var(--r);color:#fff}
.card{position:absolute;background:%(card)s;border:3px solid rgba(255,255,255,.28);border-radius:30px;box-shadow:0 26px 60px rgba(0,0,0,.45)}
.fit{white-space:nowrap;width:max-content}.num{font-family:ZPop,ZMukta;font-weight:900}
.row{display:flex;align-items:center;gap:30px;padding:0 34px}.row .ic{flex:0 0 110px;height:110px;border-radius:28px;background:var(--y);color:var(--ink);display:grid;place-items:center;font-size:56px}.row .ic svg{width:56px;height:56px}.row .tx{min-width:0;flex:1}
.term{position:absolute;left:120px;top:300px;width:1680px;height:560px;border-radius:24px;background:#0b0f17;border:3px solid rgba(255,255,255,.22);box-shadow:0 30px 70px rgba(0,0,0,.55);overflow:hidden;font-family:ZMono,monospace;font-weight:500}
.term .bar{height:54px;background:#1b2130;display:flex;align-items:center;gap:12px;padding:0 22px}.term .bar i{width:18px;height:18px;border-radius:50%%;display:block}
.term .bar span{margin-left:18px;font-size:24px;color:#9aa6bf;font-family:ZPop}.term pre{position:absolute;left:34px;right:34px;top:78px;font-size:27px;line-height:1.42;white-space:pre;color:#d7dce8;font-family:inherit}
.term .cmd{color:#7dffb0}.term .pr{color:var(--y)}
.real{position:absolute;right:140px;top:870px;font-size:26px;line-height:1.4;padding:4px 20px;border-radius:20px;background:var(--g);color:var(--ink);font-family:ZPop;font-weight:700}
#caps{position:absolute;left:80px;right:80px;top:950px;height:90px}.capg{position:absolute;left:0;right:0;top:0;text-align:center;opacity:0;white-space:nowrap}
.capg span{display:inline-block;font-size:46px;line-height:1.4;padding:0 12px;border-radius:10px;text-shadow:0 4px 12px rgba(0,0,0,.7)}
#pb{position:absolute;left:0;bottom:0;height:8px;width:1920px;background:var(--y);transform-origin:0 50%%}svg{display:block}"""

JS_HEAD = """const tl=gsap.timeline({paused:true}),$=(i)=>document.getElementById(i),ticks=[];
const pop=(s,t,o={})=>tl.fromTo(s,{opacity:0,scale:.7,y:50,...o},{opacity:1,scale:1,x:0,y:0,duration:.42,ease:"back.out(1.7)",immediateRender:true},t);
const type=(id,t0,t1,s)=>ticks.push((t)=>{const p=Math.min(1,Math.max(0,(t-t0)/(t1-t0)));$(id).textContent=s.slice(0,Math.round(s.length*p))});
const lines=(id,t0,t1,arr)=>ticks.push((t)=>{const p=Math.min(1,Math.max(0,(t-t0)/Math.max(.01,t1-t0)));$(id).textContent=arr.slice(0,Math.ceil(arr.length*p)).join("\\n")});
tl.fromTo("#grid",{x:0,y:0},{x:-110,y:-110,duration:TOTAL,ease:"none"},0);
tl.fromTo("#o1",{x:0,y:0},{x:520,y:260,duration:TOTAL,ease:"sine.inOut"},0);tl.fromTo("#o2",{x:0,y:0},{x:-520,y:-220,duration:TOTAL,ease:"sine.inOut"},0);
tl.fromTo("#pb",{scaleX:0},{scaleX:1,duration:TOTAL,ease:"none"},0);
"""
JS_TAIL = """
const st={t:0};tl.fromTo(st,{t:0},{t:TOTAL,duration:TOTAL,ease:"none",onUpdate:()=>ticks.forEach((f)=>f(st.t))},0);
function fit(){document.querySelectorAll("[data-max]").forEach((e)=>{const m=+e.dataset.max;let s=parseFloat(getComputedStyle(e).fontSize);while(s>22&&e.offsetWidth>m){s-=2;e.style.fontSize=s+"px"}})}
fit();document.fonts.ready.then(fit);
window.__timelines=window.__timelines||{};window.__timelines["main"]=tl;tl.seek(0);ticks.forEach((f)=>f(0));"""

TERM_ROWS, TERM_COLS = 12, 96


def term_text(step):
    """the real command and the real output, cut to what fits; long lines are cut, never rewritten"""
    out = [l.rstrip()[:TERM_COLS] for l in re.sub(r"\x1b\[[0-9;?]*[A-Za-z]|\r", "", step.get("out", "")).split("\n") if l.strip()]
    if len(out) > TERM_ROWS - 2: out = out[:4] + [f"... ({len(out) - (TERM_ROWS - 6)} lines more) ..."] + out[-(TERM_ROWS - 7):]
    cmd = step["cmd"] if len(step["cmd"]) <= TERM_COLS - 2 else step["cmd"][:TERM_COLS - 5] + "..."
    return cmd, out


def fonts_extra(hf):
    """a free monospace font for the terminal (DejaVu, comes with Ubuntu / the repo)"""
    for p in ("assets/fonts/DejaVuSansMono.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", "C:/Windows/Fonts/consola.ttf"):
        if os.path.exists(p):
            shutil.copy(p, os.path.join(hf, "assets", "mono.ttf")); return "@font-face{font-family:ZMono;src:url('assets/mono.ttf')}"
    return ""


def build(d, chapter, words, vdur, look, steps, shots, brand=("Tech", "आसान"), profile=None, chap_label=""):
    """words[i] = [[start, end, caption], ...] per scene; steps = real cloud run; shots = {name: png}. Returns (hf, total, sfx)"""
    hf = os.path.join(d, "hf"); os.makedirs(hf, exist_ok=True); C.copy_assets(os.path.join(hf, "assets"))
    sc = chapter["scenes"]; n = len(sc)
    st = [0.0] + [round(words[i][0][0] - .12, 3) for i in range(1, n)]
    en = st[1:] + [round(vdur + .9, 3)]; total = en[-1]
    HTML, J, sfx = [], [], []; a = J.append

    def img(src):
        if not src or not os.path.exists(src): return None
        shutil.copy(src, hf); return os.path.basename(src)

    def cue(i, c, k, m):
        c = norm(c or "")
        hit = [w[0] for w in words[i] if c and norm(w[2]) == c]
        t = hit[0] - .06 if hit else st[i] + .4 + (en[i] - st[i] - 1.2) * k / max(1, m)
        return round(min(max(t, st[i] + .25), en[i] - .6), 3)

    for i, x in enumerate(sc):
        s, e, t, b, q = st[i], en[i], x["type"], "", f"s{i}"
        hd = [h for h in x.get("head", []) if h][:2]
        tone = "r" if t == "warn" else ""
        head = "".join(f'<div class="fit {"k " + tone if k == len(hd) - 1 and len(hd) > 1 else ""}" data-max="1680">{E(h)}</div>' for k, h in enumerate(hd))
        if t == "open":
            head = ""
            b = (f'<div class="a" id="{q}n" style="left:0;right:0;top:250px;text-align:center"><div class="num" style="display:inline-block;font-size:44px;line-height:1.4;padding:4px 30px;border-radius:30px;background:var(--y);color:var(--ink)">{E(x.get("label", ""))}</div></div>'
                 f'<div class="a" id="{q}t" style="left:0;right:0;top:360px;display:grid;place-items:center"><div class="fit" data-max="1700" style="font-size:104px;line-height:1.25">{E(x.get("title", ""))}</div>'
                 f'<div class="fit" data-max="1500" style="font-size:52px;line-height:1.4;opacity:.85;margin-top:18px">{E(x.get("sub", ""))}</div></div>')
            b += f'<div class="a" id="{q}g" style="left:810px;top:600px;width:300px;height:300px;border-radius:50%;border:10px dashed var(--y);opacity:.35"></div>'
            a(f'pop("#{q}n",{s + .15:.3f});pop("#{q}t",{s + .4:.3f},{{y:80}});tl.fromTo("#{q}t",{{scale:1}},{{scale:1.05,duration:{max(1, e - s - .6):.3f},ease:"none"}},{s + .82:.3f});tl.fromTo("#{q}g",{{rotation:0,scale:.6}},{{rotation:200,scale:1,duration:{e - s:.3f},ease:"none"}},{s:.3f});'); sfx += [(s + .4, "hit")]
        elif t == "talk":
            its = (x.get("items") or [])[:4]; h = 150 if len(its) > 3 else 170
            top = 300 + (4 - len(its)) * 50
            for k, it in enumerate(its):
                ic = it.get("icon") if it.get("icon") in C.ICONS else "check"
                b += (f'<div class="card row" id="{q}c{k}" style="left:120px;top:{top + k * (h + 20)}px;width:1680px;height:{h}px"><div class="ic"><svg viewBox="0 0 24 24"><path fill="currentColor" d="{C.ICONS[ic]}"/></svg></div>'
                      f'<div class="tx"><div class="fit" data-max="1440" style="font-size:60px;line-height:1.3">{E(it.get("text", ""))}</div>'
                      + (f'<div class="fit" data-max="1440" style="font-size:38px;line-height:1.3;opacity:.82">{E(it["sub"])}</div>' if it.get("sub") else "") + "</div></div>")
                tk = cue(i, it.get("cue"), k, len(its)) if k else round(s + .35, 3); a(f'pop("#{q}c{k}",{tk},{{x:-160,y:0}});'); sfx.append((tk, "pop"))
        elif t == "page":
            f = img(shots.get(x.get("shot") or "page"))
            if not f: raise RuntimeError("page picture missing")
            b = (f'<div class="a" id="{q}p" style="left:240px;top:280px;width:1440px;height:640px;border-radius:24px;overflow:hidden;border:5px solid #fff;box-shadow:0 30px 70px rgba(0,0,0,.5)"><img id="{q}m" src="{f}" style="width:100%;height:auto;min-height:100%;object-fit:cover;object-position:0 0"></div>'
                 + (f'<div class="a" id="{q}n" style="left:0;right:0;top:830px;display:grid;place-items:center"><div class="fit" data-max="1500" style="font-size:44px;background:#fff;color:var(--ink);border-radius:36px;padding:2px 36px">{E(x["note"])}</div></div>' if x.get("note") else ""))
            a(f'pop("#{q}p",{s + .1:.3f},{{y:90}});tl.fromTo("#{q}m",{{y:0}},{{y:-Math.max(0,($("{q}m").naturalHeight*1440/Math.max(1,$("{q}m").naturalWidth))-640)*.55,duration:{max(1, e - s - .6):.3f},ease:"sine.inOut"}},{s + .4:.3f});')
            if x.get("note"): t1 = cue(i, x.get("cue"), 1, 2); a(f'pop("#{q}n",{t1});'); sfx.append((t1, "pop"))
        elif t == "term":
            stp = steps[int(x["run"])]; cmd, out = term_text(stp)
            t0 = round(s + .35, 3); t1 = round(min(t0 + .9 + .02 * len(cmd), s + (e - s) * .45), 3); t2 = round(min(t1 + .3, e - .8), 3); t3 = round(min(t2 + max(1.2, .25 * len(out)), e - .4), 3)
            b = (f'<div class="term" id="{q}w"><div class="bar"><i style="background:#ff5f57"></i><i style="background:#febc2e"></i><i style="background:#28c840"></i><span>Terminal</span></div>'
                 f'<pre><span class="pr">$ </span><span class="cmd" id="{q}c"></span>\n<span id="{q}o"></span></pre></div>'
                 f'<div class="real" id="{q}r">✓ असली run का असली output</div>')
            a(f'pop("#{q}w",{s + .1:.3f},{{y:60,scale:.92}});type("{q}c",{t0},{t1},{json.dumps(cmd)});lines("{q}o",{t2},{t3},{json.dumps(out, ensure_ascii=False)});pop("#{q}r",{t3:.3f},{{y:20}});')
            sfx += [(t0, "tick"), (t3, "pop")]
        elif t == "warn":
            b = (f'<div class="card row" id="{q}c" style="left:220px;top:380px;width:1480px;height:230px;border-color:var(--r)"><div class="ic" style="background:var(--r);color:#fff">!</div><div class="tx"><div class="fit" data-max="1220" style="font-size:56px;line-height:1.3">{E(x.get("title", ""))}</div>'
                 f'<div class="fit" data-max="1220" style="font-size:36px;line-height:1.35;opacity:.85">{E(x.get("detail", ""))}</div></div></div>'
                 + (f'<div class="card row" id="{q}t" style="left:220px;top:640px;width:1480px;height:170px;border-color:var(--g)"><div class="ic" style="background:var(--g)"><svg viewBox="0 0 24 24"><path fill="currentColor" d="{C.ICONS["shield"]}"/></svg></div><div class="tx"><div class="fit" data-max="1220" style="font-size:46px;line-height:1.3">{E(x["tip"])}</div></div></div>' if x.get("tip") else ""))
            a(f'pop("#{q}c",{s + .3:.3f},{{y:80}});'); sfx.append((s + .3, "pop"))
            if x.get("tip"): t1 = cue(i, x.get("tip_cue"), 1, 2); a(f'pop("#{q}t",{t1},{{y:80}});'); sfx.append((t1, "pop"))
        elif t == "end":
            p = img(profile)
            b = (f'<div class="card" id="{q}c" style="left:460px;top:300px;width:1000px;height:300px">' + (f'<img class="a" src="{p}" style="left:46px;top:50px;width:200px;height:200px;border-radius:50%;border:6px solid var(--y)">' if p else "")
                 + f'<div class="a" style="left:290px;top:54px;font-size:76px;line-height:1.3">{E(brand[0])} <span style="color:var(--y)">{E(brand[1])}</span></div>'
                 f'<div class="a" id="{q}s" style="left:290px;top:170px;width:330px;height:90px;border-radius:22px;background:#ff2b2b;font-size:46px;line-height:90px;text-align:center">Subscribe</div>'
                 f'<div class="a" id="{q}l" style="left:640px;top:170px;width:300px;height:90px;border-radius:22px;background:var(--y);color:var(--ink);font-size:46px;line-height:90px;text-align:center">👍 Like</div></div>'
                 f'<div class="card" id="{q}m" style="left:460px;top:640px;width:1000px;height:150px;display:grid;place-items:center;background:#fff;color:var(--ink);border-color:#fff"><div class="fit" data-max="900" style="font-size:46px;line-height:1.3">{E(x.get("ask", "सवाल हो तो comment में पूछो"))}</div></div>')
            a(f'pop("#{q}c",{s + .2:.3f},{{y:80}});tl.to("#{q}s",{{scale:1.08,duration:.32,yoyo:true,repeat:5,ease:"sine.inOut"}},{s + .9:.3f});pop("#{q}m",{cue(i, x.get("cue"), 1, 2)},{{y:80}});')
            sfx += [(s + .2, "pop")]
        HTML.append(f'<div class="scene" id="{q}"><div class="hd" id="{q}h">{head}</div>{b}</div>')
        if i == 0: a(f'tl.set("#{q}",{{opacity:1}},0);')
        else:
            a(f'tl.fromTo("#{q}",{{opacity:0,x:60}},{{opacity:1,x:0,duration:.3,ease:"power3.out",immediateRender:false}},{s});tl.fromTo("#{q}h",{{y:-40,opacity:0}},{{y:0,opacity:1,duration:.36,ease:"back.out(1.5)",immediateRender:true}},{s + .05:.3f});'); sfx.append((s, "whoosh"))
        if i < n - 1: a(f'tl.to("#{q}",{{opacity:0,x:-60,duration:.18,ease:"power2.in"}},{e - .18:.3f});tl.set("#{q}",{{opacity:0}},{e});')
    # captions: up to 6 words, spoken word highlighted
    groups, caps = [], []
    for ws in words:
        cur = []
        for w in ws:
            if cur and (len(cur) == 6 or len(" ".join(y[2] for y in cur + [w])) > 44): groups.append(cur); cur = []
            cur.append(w)
            if w[2][-1] in "?!।": groups.append(cur); cur = []
        if cur: groups.append(cur)
    L = LOOKS[look]
    for g, ws in enumerate(groups):
        t0 = max(0, ws[0][0] - .04) if g else 0; t1 = groups[g + 1][0][0] - .04 if g + 1 < len(groups) else total
        caps.append(f'<div class="capg" id="g{g}">' + "".join(f'<span id="w{g}_{k}">{E(w[2])}</span>' for k, w in enumerate(ws)) + "</div>")
        J.append(f'tl.set("#g{g}",{{opacity:1}},{t0:.3f});tl.set("#g{g}",{{opacity:0}},{t1:.3f});')
        for k, w in enumerate(ws):
            J.append(f'tl.set("#w{g}_{k}",{{backgroundColor:"{L["y"]}",color:"{L["ink"]}",textShadow:"none"}},{max(t0, w[0]):.3f});')
            if k + 1 < len(ws): J.append(f'tl.set("#w{g}_{k}",{{backgroundColor:"rgba(0,0,0,0)",color:"#ffffff"}},{ws[k + 1][0]:.3f});')
    page = (f'<!doctype html><html><head><meta charset="UTF-8"><meta name="viewport" content="width={W}, height={H}"><script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script><style>{C.fonts_css()}{fonts_extra(hf)}{CSS % L}</style></head><body>'
            f'<div id="root" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="{W}" data-height="{H}"><div id="bg"></div><div id="grid"></div><div id="o1" class="orb"></div><div id="o2" class="orb"></div>'
            f'<div id="brand">{E(brand[0])} <b>{E(brand[1])}</b></div>' + (f'<div id="chap">{E(chap_label)}</div>' if chap_label else "")
            + f'{"".join(HTML)}<div id="caps">{"".join(caps)}</div><div id="pb"></div></div><script>const TOTAL={total:.3f};{JS_HEAD}' + "\n".join(J) + JS_TAIL + "</script></body></html>")
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(page)
    return hf, total, sfx


def shot_at(hf, t, out, clean=False):
    p = open(os.path.join(hf, "index.html"), encoding="utf-8").read().replace("tl.seek(0);ticks.forEach((f)=>f(0));", f"tl.seek({t});ticks.forEach((f)=>f({t}));")
    if clean: p = p.replace("</style>", "#caps,#pb,#chap{display:none}</style>", 1)
    f = os.path.join(hf, "_shot.html"); open(f, "w", encoding="utf-8").write(p)
    C.chrome_shot(f, out, W, H); os.remove(f)
