"""Data-driven reel: any script JSON -> one HyperFrames composition. Own designs, 4 looks in rotation.
Scene = {type, head:[line1, line2], words:[[caption, spoken], ...], ...fields}. Items appear on the word in their "cue"."""
import html, json, os, re, shutil
from . import common as C, toon as T

E = lambda t: html.escape(str(t))
LOOKS = {  # accent, good, bad, ink, bg centre / middle / edge, card, orb 1 / orb 2
    "neon":   dict(y="#ffd21f", g="#2ee58f", r="#ff4d5e", ink="#0a0f24", b0="#1c3a9a", b1="#101b4d", b2="#0a0f24", card="rgba(18,28,74,.94)", o1="#3d6bff", o2="#ffb800"),
    "violet": dict(y="#c6ff3d", g="#43f0c8", r="#ff5c8a", ink="#150a2b", b0="#5b22b8", b1="#2c1166", b2="#150a2b", card="rgba(44,18,96,.94)", o1="#a64dff", o2="#ff5c8a"),
    "ember":  dict(y="#ffb02e", g="#5ee68a", r="#ff5348", ink="#1d0c08", b0="#93301b", b1="#4a1710", b2="#1d0c08", card="rgba(74,24,16,.94)", o1="#ff6a3d", o2="#ffd21f"),
    "ocean":  dict(y="#ffe45c", g="#4df0a0", r="#ff6464", ink="#03201f", b0="#0b7a78", b1="#064644", b2="#03201f", card="rgba(5,62,60,.94)", o1="#19d3c5", o2="#7dff9b"),
}
TYPES = ("hook", "shot", "compare", "reveal", "steps", "number", "points", "catch", "tip", "cta")

CSS = """*{margin:0;padding:0;box-sizing:border-box}html,body{width:1080px;height:1920px;overflow:hidden;background:%(b2)s}
:root{--y:%(y)s;--g:%(g)s;--r:%(r)s;--ink:%(ink)s}
#root{position:relative;width:1080px;height:1920px;overflow:hidden;font-family:ZMukta,ZPop,sans-serif;font-weight:800;color:#fff}
#bg{position:absolute;inset:0;background:radial-gradient(circle at 50%% 38%%,%(b0)s 0,%(b1)s 45%%,%(b2)s 78%%)}
#grid{position:absolute;left:-200px;top:-200px;width:1480px;height:3800px;opacity:.13;background-image:linear-gradient(#fff 2px,transparent 2px),linear-gradient(90deg,#fff 2px,transparent 2px);background-size:120px 120px}
.orb{position:absolute;border-radius:50%%;filter:blur(90px);opacity:.4}#o1{width:520px;height:520px;left:-160px;top:240px;background:%(o1)s}#o2{width:460px;height:460px;right:-160px;top:1180px;background:%(o2)s;opacity:.22}
.dust{position:absolute;border-radius:50%%;background:#fff}
.scene{position:absolute;left:0;top:90px;width:1080px;height:1830px;opacity:0}.a{position:absolute}
.hd{position:absolute;left:50px;right:50px;top:236px;text-align:center;line-height:1.22}.hd div{width:max-content;margin:0 auto;font-size:88px;white-space:nowrap}.hd .k{margin-top:10px;background:var(--y);color:var(--ink);padding:0 26px;border-radius:16px}.hd .k.g{background:var(--g)}.hd .k.r{background:var(--r);color:#fff}
.card{position:absolute;background:%(card)s;border:3px solid rgba(255,255,255,.3);border-radius:36px;box-shadow:0 30px 70px rgba(0,0,0,.45)}
.num{font-family:ZPop,ZMukta;font-weight:900}.fit{white-space:nowrap;width:max-content}
.row{display:flex;align-items:center;gap:34px;padding:0 40px}.row .ic{flex:0 0 120px;height:120px;border-radius:32px;background:var(--y);color:var(--ink);display:grid;place-items:center}.row .ic svg{width:70px;height:70px}.row .tx{min-width:0;flex:1}
.stamp{position:absolute;border-radius:18px;padding:4px 40px;text-align:center;line-height:1.35;white-space:nowrap;box-shadow:0 16px 40px rgba(0,0,0,.45)}
.chip{position:absolute;font-size:46px;line-height:1.3;padding:8px 30px;border-radius:40px;background:#fff;color:var(--ink);white-space:nowrap;box-shadow:0 12px 30px rgba(0,0,0,.35)}
.bars{display:flex;align-items:center;gap:12px}.bars i{display:block;width:16px;height:100%%;border-radius:8px;background:var(--y)}
#caps{position:absolute;left:50px;right:50px;top:1400px;height:110px}.capg{position:absolute;left:0;right:0;top:0;text-align:center;opacity:0;white-space:nowrap}
.capg span{display:inline-block;font-size:60px;line-height:1.35;padding:0 14px;border-radius:12px;text-shadow:0 4px 14px rgba(0,0,0,.6)}
#brand{position:absolute;left:0;right:0;top:180px;text-align:center;font-size:44px;line-height:1.3}#brand b{color:var(--y)}
#pb{position:absolute;left:0;top:0;height:10px;width:1080px;background:var(--y);transform-origin:0 50%%}svg{display:block}"""

JS_HEAD = """const tl=gsap.timeline({paused:true}),$=(i)=>document.getElementById(i),rnd=(k)=>{const x=Math.sin(k*127.1+3.7)*43758.5453;return x-Math.floor(x)};
const ticks=[],wave=[];
const pop=(s,t,o={})=>tl.fromTo(s,{opacity:0,scale:.5,y:60,...o},{opacity:1,scale:1,x:0,y:0,duration:.42,ease:"back.out(1.9)",immediateRender:true},t);
const slam=(s,t,r)=>tl.fromTo(s,{opacity:0,scale:2.6,rotation:r*3},{opacity:1,scale:1,rotation:r,duration:.24,ease:"power4.in",immediateRender:true},t);
const count=(id,t0,t1,txt)=>{const m=txt.match(/^([^\\d]*)([\\d,.]+)(.*)$/);if(!m)return;const n=parseFloat(m[2].replace(/,/g,"")),dec=(m[2].split(".")[1]||"").length;
 ticks.push((t)=>{const p=Math.min(1,Math.max(0,(t-t0)/(t1-t0)));$(id).textContent=p>=1?txt:m[1]+(n*(1-Math.pow(1-p,3))).toFixed(dec)+m[3]})};
const type=(id,t0,t1,s)=>ticks.push((t)=>{const p=Math.min(1,Math.max(0,(t-t0)/(t1-t0)));$(id).textContent=s.slice(0,Math.round(s.length*p))});
const bars=(id,n,t0,t1)=>{for(let i=0;i<n;i++)$(id).appendChild(document.createElement("i"));wave.push({el:[...$(id).children],t0,t1,s:wave.length*40})};
for(let i=0;i<34;i++){const d=document.createElement("div"),s=3+rnd(i)*6;d.className="dust";d.id="d"+i;d.style.cssText=`width:${s}px;height:${s}px;left:${rnd(i+50)*1080}px;top:${rnd(i+99)*1920}px;opacity:${.2+rnd(i+7)*.4}`;$("dusts").appendChild(d);tl.fromTo("#d"+i,{y:0},{y:-160-rnd(i+5)*260,duration:TOTAL,ease:"none"},0)}
tl.fromTo("#grid",{x:0,y:0},{x:-120,y:-120*Math.round(TOTAL/6),duration:TOTAL,ease:"none"},0);
tl.fromTo("#o1",{x:0,y:0},{x:420,y:500,duration:TOTAL,ease:"sine.inOut"},0);tl.fromTo("#o2",{x:0,y:0},{x:-480,y:-420,duration:TOTAL,ease:"sine.inOut"},0);
tl.fromTo("#pb",{scaleX:0},{scaleX:1,duration:TOTAL,ease:"none"},0);
"""
JS_TAIL = """
const st={t:0};tl.fromTo(st,{t:0},{t:TOTAL,duration:TOTAL,ease:"none",onUpdate:()=>paint(st.t)},0);
function paint(t){ticks.forEach((f)=>f(t));wave.forEach((w)=>{const on=t>=w.t0&&t<=w.t1?1:.12;w.el.forEach((b,i)=>{b.style.height=Math.max(8,(18+78*Math.abs(Math.sin(t*(5+rnd(i+w.s)*6)+i*.9))*(.45+.55*rnd(i+w.s+9)))*on)+"%"})})}
// any text wider than its box shrinks (offsetWidth ignores the animation transforms)
function fit(){document.querySelectorAll("[data-max]").forEach((e)=>{const m=+e.dataset.max;let s=parseFloat(getComputedStyle(e).fontSize);while(s>26&&e.offsetWidth>m){s-=2;e.style.fontSize=s+"px"}})}
fit();document.fonts.ready.then(fit);
window.__timelines=window.__timelines||{};window.__timelines["main"]=tl;tl.seek(0);paint(0);"""


def norm(w):
    return re.sub(r"[^\w\u0900-\u097f]", "", str(w)).lower()


def build(d, script, words, vdur, look, brand=("Tech", "आसान"), profile=None, mix=None):
    """words[i] = [[start, end, caption], ...]; returns (hf folder, total seconds, sfx events, cover time)"""
    hf = os.path.join(d, "hf"); os.makedirs(hf, exist_ok=True); C.copy_assets(os.path.join(hf, "assets"))
    sc = script["scenes"]; n = len(sc)
    st = [0.0] + [round(words[i][0][0] - .1, 3) for i in range(1, n)]
    en = st[1:] + [round(vdur + .8, 3)]; total = en[-1]
    H, J, sfx = [], [], []; cover_t = en[0] - .25; tp = T.plan(script, mix) if mix is not None else {"scenes": {}}

    def img(src):
        if not src or not os.path.exists(src): return None
        shutil.copy(src, hf); return os.path.basename(src)

    def cue(i, item, k, m):
        """time of the cue word; without a usable cue the items are spread over the scene"""
        c = norm(item.get("cue", "")) if isinstance(item, dict) else ""
        hit = [w[0] for w in words[i] if c and norm(w[2]) == c]
        t = hit[0] - .06 if hit else st[i] + .35 + (en[i] - st[i] - 1.0) * k / max(1, m)
        return round(min(max(t, st[i] + .25), en[i] - .6), 3)

    for i, x in enumerate(sc):
        s, e, t, b = st[i], en[i], x["type"], ""; a = J.append; q = f"s{i}"
        tone = {"reveal": "g", "compare": "r"}.get(t, "")
        hd = [h for h in x.get("head", []) if h][:2]
        head = "".join(f'<div class="fit {"k " + tone if k == len(hd) - 1 else ""}" data-max="960">{E(h)}</div>' for k, h in enumerate(hd))
        bg = ""
        if i in tp["scenes"]:                    # a cartoon scene with the drawn host
            bg, js, fx, cv, b = T.scene(q, x, tp, tp["scenes"][i], s, e, words[i], lambda it, k, m, i=i: cue(i, it, k, m))
            J += js; sfx += fx; cover_t = cv or cover_t
        elif t == "hook":
            ic = x.get("icon") if x.get("icon") in C.ICONS else "robot"
            b = (f'<div class="a" id="{q}i" style="left:390px;top:560px;width:300px;height:300px;border-radius:50%;background:var(--y);color:var(--ink);display:grid;place-items:center"><svg viewBox="0 0 24 24" width="170" height="170"><path fill="currentColor" d="{C.ICONS[ic]}"/></svg></div>'
                 f'<div class="a bars" id="{q}l" style="left:70px;top:610px;width:280px;height:200px;justify-content:flex-end"></div><div class="a bars" id="{q}r" style="left:730px;top:610px;width:280px;height:200px"></div>'
                 f'<div class="card" id="{q}c" style="left:140px;top:900px;width:800px;height:230px;display:grid;place-items:center"><div class="fit" data-max="720" style="font-size:78px;margin-top:-30px">{E(x.get("card", ""))}</div></div>'
                 f'<div class="a" id="{q}z" style="left:0;top:1090px;width:1080px;display:grid;place-items:center"><div class="stamp fit" data-max="820" style="position:static;background:var(--r);font-size:78px">{E(x.get("stamp", ""))}</div></div>')
            a(f'tl.fromTo("#{q}i",{{scale:.85}},{{scale:1.06,duration:.5,repeat:{max(1, int((e - s) / .5) - 1)},yoyo:true,ease:"sine.inOut"}},{s});bars("{q}l",9,{s},{e});bars("{q}r",9,{s},{e});')
            t1, t2 = cue(i, {"cue": x.get("card_cue")}, 1, 3), cue(i, {"cue": x.get("stamp_cue")}, 2, 3); t2 = min(max(t2, t1 + .4), e - .5)
            a(f'pop("#{q}c",{t1});slam("#{q}z",{t2},-5);'); sfx += [(t1, "pop"), (t2 + .2, "hit")]; cover_t = min(e - .2, t2 + .45)
        elif t == "shot":
            f = img(x.get("image"))
            if not f: raise RuntimeError("screenshot missing")
            b = (f'<div class="a" id="{q}p" style="left:70px;top:540px;width:940px;height:530px;border-radius:28px;overflow:hidden;border:6px solid #fff;box-shadow:0 30px 80px rgba(0,0,0,.5)"><img id="{q}m" src="{f}" style="width:100%;height:100%;object-fit:cover;object-position:0 0"></div>'
                 f'<div class="a" id="{q}n" style="left:0;top:1120px;width:1080px;display:grid;place-items:center"><div class="fit" data-max="900" style="font-size:60px;background:#fff;color:var(--ink);border-radius:40px;padding:4px 40px">{E(x.get("note", ""))}</div></div>')
            t1 = cue(i, {"cue": x.get("cue")}, 1, 2)
            a(f'pop("#{q}p",{s + .1},{{y:120}});tl.fromTo("#{q}m",{{scale:1,transformOrigin:"0% 0%"}},{{scale:1.12,duration:{e - s:.3f},ease:"none"}},{s});pop("#{q}n",{t1});'); sfx.append((t1, "pop"))
        elif t == "compare":
            for k, (it, col) in enumerate(zip((x["left"], x["right"]), ("var(--r)", "var(--g)"))):
                b += (f'<div class="card" id="{q}c{k}" style="left:90px;top:{530 + k * 350}px;width:900px;height:310px;border-color:{col};text-align:center;padding-top:34px"><div style="display:grid;place-items:center"><div class="fit" data-max="800" style="font-size:58px;line-height:1.3">{E(it["name"])}</div>'
                      f'<div class="num fit" id="{q}v{k}" data-max="800" style="font-size:130px;line-height:1.2;color:{col}">{E(it["value"])}</div></div></div>')
                tk = cue(i, it, k, 2) if k else round(s + .3, 3); a(f'pop("#{q}c{k}",{tk},{{x:{-200 if k == 0 else 200},y:0}});count("{q}v{k}",{tk},{min(tk + .7, e - .35):.3f},{json.dumps(str(it["value"]))});'); sfx.append((tk, "pop"))
        elif t == "reveal":
            t1, t2 = s + .3, cue(i, {"cue": x.get("cue")}, 1, 2)
            b = (f'<div class="a" id="{q}b" style="left:0;top:510px;width:1080px;display:grid;place-items:center"><div class="num fit" data-max="960" style="font-size:270px;line-height:1.15;color:var(--g)">{E(x.get("big", "FREE"))}</div></div>'
                 f'<div class="card" id="{q}c" style="left:90px;top:870px;width:900px;height:350px;display:grid;place-items:center;align-content:center"><div class="num fit" data-max="820" style="font-size:120px;line-height:1.2">{E(x["name"])}</div><div class="fit" data-max="820" style="font-size:52px;line-height:1.3;opacity:.85">{E(x.get("sub", ""))}</div>'
                 f'<div class="fit" data-max="820" style="font-size:44px;line-height:1.4;margin-top:14px;background:#fff;color:var(--ink);border-radius:40px;padding:2px 34px">{E(x.get("badge", ""))}</div></div><div id="{q}f"></div>')
            a(f'slam("#{q}b",{t1:.3f},0);pop("#{q}c",{t2},{{y:140}});for(let i=0;i<46;i++){{const c=document.createElement("div");c.id="{q}k"+i;c.className="a";c.style.cssText=`left:540px;top:640px;width:${{12+rnd(i)*12}}px;height:${{18+rnd(i+3)*14}}px;background:${{["var(--y)","var(--g)","#4f8dff","var(--r)","#fff"][i%5]}};border-radius:4px;opacity:0`;$("{q}f").appendChild(c);const g=rnd(i+11)*6.283,r=260+rnd(i+21)*420;'
              f'tl.set(c,{{opacity:1}},{t1 + .2:.3f});tl.fromTo(c,{{x:0,y:0,rotation:0}},{{x:Math.cos(g)*r,y:Math.sin(g)*r*.8+260,rotation:400*(rnd(i+31)-.5),duration:1.4,ease:"power2.out",immediateRender:false}},{t1 + .2:.3f});tl.to(c,{{opacity:0,duration:.35}},{t1 + 1.25:.3f})}}')
            sfx += [(t1 + .2, "hit"), (t2, "pop")]
        elif t in ("steps", "points"):
            its = x["items"][:3]; h = 216
            for k, it in enumerate(its):
                ic = it.get("icon") if it.get("icon") in C.ICONS else "check"
                mark = f'<span class="num" style="font-size:76px">{k + 1}</span>' if t == "steps" else f'<svg viewBox="0 0 24 24"><path fill="currentColor" d="{C.ICONS[ic]}"/></svg>'
                b += (f'<div class="card row" id="{q}c{k}" style="left:80px;top:{540 + k * (h + 16)}px;width:920px;height:{h}px"><div class="ic">{mark}</div><div class="tx"><div class="fit" data-max="680" style="font-size:60px;line-height:1.3">{E(it["text"])}</div>'
                      + (f'<div class="fit" data-max="680" style="font-size:42px;line-height:1.3;opacity:.8">{E(it["sub"])}</div>' if it.get("sub") else "") + "</div></div>")
                tk = cue(i, it, k, len(its)) if k else round(s + .3, 3); a(f'pop("#{q}c{k}",{tk},{{x:{-200 if k % 2 == 0 else 200},y:0}});'); sfx.append((tk, "pop"))
        elif t == "number":
            t1 = cue(i, {"cue": x.get("cue")}, 1, 3)
            b = f'<div class="a" style="left:0;top:690px;width:1080px;display:grid;place-items:center"><div class="num fit" id="{q}v" data-max="900" style="font-size:250px;line-height:1.1;color:var(--y)">{E(x["value"])}</div><div class="fit" data-max="900" style="font-size:66px;line-height:1.3">{E(x.get("label", ""))}</div></div>'
            for k, (c, (px, py)) in enumerate(zip(x.get("chips", [])[:4], ((80, 520), (590, 560), (80, 1130), (590, 1150)))):
                b += f'<div class="chip fit" id="{q}h{k}" data-max="430" style="left:{px}px;top:{py}px{";background:var(--y)" if k == 0 else ""}">{E(c)}</div>'
                a(f'pop("#{q}h{k}",{s + .25 + k * .2:.3f});')
            a(f'pop("#{q}v",{t1 - .15:.3f});count("{q}v",{t1 - .15:.3f},{min(t1 + .7, e - .35):.3f},{json.dumps(str(x["value"]))});'); sfx.append((t1, "pop"))
        elif t in ("catch", "tip"):              # tip = the friendly version (owner 2026-12-22), catch only for old scripts
            t1, t2 = round(s + .3, 3), cue(i, {"cue": x.get("tip_cue")}, 1, 2); t2 = min(max(t2, t1 + .5), e - .5)
            b = (f'<div class="card" id="{q}c" style="left:90px;top:540px;width:900px;height:340px;border-color:var({"--r" if t == "catch" else "--y"});display:grid;place-items:center;align-content:center"><div class="fit" data-max="800" style="font-size:58px;line-height:1.3">{E(x.get("title", ""))}</div><div class="num fit" id="{q}v" data-max="800" style="font-size:130px;line-height:1.25;color:var(--y)">{E(x.get("value", ""))}</div></div>'
                 f'<div class="card row" id="{q}t" style="left:90px;top:910px;width:900px;height:290px;border-color:var(--g)"><div class="ic" style="background:var(--g)"><svg viewBox="0 0 24 24"><path fill="currentColor" d="{C.ICONS["shield" if t == "catch" else "check"]}"/></svg></div><div class="tx"><div class="fit" data-max="660" style="font-size:60px;line-height:1.3">{E(x.get("tip", ""))}</div></div></div>')
            a(f'pop("#{q}c",{t1},{{y:120}});pop("#{q}t",{t2},{{y:140}});'); sfx += [(t1, "pop"), (t2, "pop")]
        elif t == "cta":
            kw = str(x["keyword"]).upper()[:12]; t1, t2 = cue(i, {"cue": kw.split()[0]}, 1, 3), cue(i, {"cue": "follow"}, 2, 3); t2 = min(max(t2 - .7, t1 + .9), e - .7)
            fw = [w[0] for w in words[i] if norm(w[2]) == "follow"]; first = bool(fw) and fw[0] < t1       # "follow करके ... comment": the follow card comes first, on top
            p = img(profile)
            b = (f'<div class="card" id="{q}c" style="left:90px;top:{860 if first else 540}px;width:900px;height:360px;background:#fff;color:var(--ink);border-color:#fff"><div class="a" style="left:44px;top:28px;font-size:54px;line-height:1.3">Comments</div><div class="a" style="left:44px;top:122px;width:812px;height:4px;background:#e3e7f5"></div><div class="a" style="left:44px;top:190px;width:110px;height:110px;border-radius:50%;background:#4f8dff"></div>'
                 f'<div class="a num" style="left:180px;top:190px;width:500px;height:110px;border-radius:55px;background:#eef1fb;font-size:58px;line-height:110px;padding-left:40px"><span id="{q}v"></span></div><div class="a num" id="{q}b" style="left:700px;top:190px;width:160px;height:110px;border-radius:55px;background:#4f8dff;color:#fff;font-size:44px;line-height:110px;text-align:center">Post</div></div>'
                 f'<div class="card" id="{q}f" style="left:90px;top:{540 if first else 930}px;width:900px;height:290px">' + (f'<img class="a" src="{p}" style="left:44px;top:48px;width:190px;height:190px;border-radius:50%;border:6px solid var(--y)">' if p else "")
                 + f'<div class="a" style="left:270px;top:36px;font-size:72px;line-height:1.3">{E(brand[0])} <span style="color:var(--y)">{E(brand[1])}</span></div><div class="a" id="{q}g" style="left:270px;top:150px;width:560px;height:100px;border-radius:26px;background:var(--y);color:var(--ink);font-size:58px;line-height:100px;text-align:center">Follow करो</div></div>')
            t0 = s + .1
            if first: t0, t2 = max(round(fw[0] + .35, 3), t1 - .7), s + .15
            a(f'pop("#{q}c",{t0:.3f},{{y:100}});type("{q}v",{t1 - .1:.3f},{t1 + .6:.3f},{json.dumps(kw)});tl.to("#{q}b",{{scale:.86,duration:.12,yoyo:true,repeat:1}},{t1 + .75:.3f});pop("#{q}f",{t2:.3f},{{y:140}});tl.to("#{q}g",{{scale:1.07,duration:.3,yoyo:true,repeat:3,ease:"sine.inOut"}},{(fw[0] - .05) if first else t2 + .5:.3f});')
            sfx += [(t1 + .8, "notif"), (t2, "pop")]
        H.append(f'<div class="scene{" toon" if bg else ""}" id="{q}">{bg}<div class="hd">{head}</div>{b}</div>')
        if i == 0: a(f'tl.set("#{q}",{{opacity:1}},0);tl.fromTo("#{q} .hd",{{scale:1.12}},{{scale:1,duration:.5,ease:"power3.out"}},0);')
        else:
            a(f'tl.fromTo("#{q}",{{opacity:0,scale:1.08}},{{opacity:1,scale:1,duration:.24,ease:"power3.out",immediateRender:false}},{s});tl.fromTo("#{q} .hd",{{y:-60,opacity:0}},{{y:0,opacity:1,duration:.38,ease:"back.out(1.6)",immediateRender:true}},{s + .04:.3f});'); sfx.append((s, "whoosh"))
        if i < n - 1: a(f'tl.to("#{q}",{{opacity:0,scale:.95,duration:.15,ease:"power2.in"}},{e - .15:.3f});tl.set("#{q}",{{opacity:0}},{e});')
    # captions: up to 3 words, spoken word highlighted
    groups, caps = [], []
    for ws in words:
        cur = []
        for w in ws:
            if cur and (len(cur) == 3 or len(" ".join(x[2] for x in cur + [w])) > 21): groups.append(cur); cur = []
            cur.append(w)
            if w[2][-1] in "?!।,": groups.append(cur); cur = []
        if cur: groups.append(cur)
    L = LOOKS[look]
    for g, ws in enumerate(groups):
        t0 = max(0, ws[0][0] - .04) if g else 0; t1 = groups[g + 1][0][0] - .04 if g + 1 < len(groups) else total
        caps.append(f'<div class="capg" id="g{g}">' + "".join(f'<span id="w{g}_{k}">{E(w[2])}</span>' for k, w in enumerate(ws)) + "</div>")
        J.append(f'tl.set("#g{g}",{{opacity:1}},{t0:.3f});tl.set("#g{g}",{{opacity:0}},{t1:.3f});')
        for k, w in enumerate(ws):
            J.append(f'tl.set("#w{g}_{k}",{{backgroundColor:"{L["y"]}",color:"{L["ink"]}",textShadow:"none"}},{max(t0, w[0]):.3f});')
            if k + 1 < len(ws): J.append(f'tl.set("#w{g}_{k}",{{backgroundColor:"rgba(0,0,0,0)",color:"#ffffff"}},{ws[k + 1][0]:.3f});')
    page = (f'<!doctype html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=1080, height=1920"><script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script><style>{C.fonts_css()}{CSS % L}{T.CSS}</style></head><body>'
            f'<div id="root" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="1080" data-height="1920"><div id="bg"></div><div id="grid"></div><div id="o1" class="orb"></div><div id="o2" class="orb"></div><div id="dusts"></div>'
            f'{"".join(H)}<div id="brand">{E(brand[0])} <b>{E(brand[1])}</b></div><div id="caps">{"".join(caps)}</div><div id="pb"></div></div><script>const TOTAL={total:.3f};{JS_HEAD}{T.JS}' + "\n".join(J) + JS_TAIL + "</script></body></html>")
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(page)
    return hf, total, sfx, cover_t


def shot_at(hf, t, out, cover=False):
    """picture of one moment; cover=True hides captions and progress bar"""
    p = open(os.path.join(hf, "index.html"), encoding="utf-8").read().replace("tl.seek(0);paint(0);", f"tl.seek({t});paint({t});")
    if cover: p = p.replace("</style>", "#caps,#pb{display:none}</style>", 1)
    f = os.path.join(hf, "_shot.html"); open(f, "w", encoding="utf-8").write(p)
    C.chrome_shot(f, out); os.remove(f)
