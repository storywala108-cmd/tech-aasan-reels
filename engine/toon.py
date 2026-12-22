"""Cartoon scenes for Tech आसान (owner 2026-12-22: reels must not all look the same; mix the Rahul Blogs kind of cartoon animation with the motion graphics).
Everything is code-drawn by us: 2 hosts, 6 outfits, 4 places. No AI, no downloads, so it works the same in the cloud."""
import html, json, random
from . import common as C

E = lambda t: html.escape(str(t)); O = "#14204a"
FITS = [("#ffcf33", "#26407f"), ("#ff6b5e", "#2b3a55"), ("#2fc48d", "#3a2d63"), ("#5b8cff", "#23304f"), ("#ff8fc0", "#2d3f73"), ("#ff9d3c", "#1f4a4a")]   # hoodie, trousers
SETS = ("room", "roof", "studio", "space")
OK = ("hook", "reveal", "points", "steps", "number", "compare", "tip")
MIXES = (("hook", "points", "tip"), ("reveal", "steps", "tip"), ("hook", "reveal", "steps"), ("hook", "number", "points", "compare", "tip"))   # never every scene: the rest stay motion graphics


def plan(script, n):
    """which scenes are cartoon in reel number n; the same reel always gets the same look"""
    sc = script["scenes"]; want = MIXES[n % 4]; hit = [i for i, x in enumerate(sc) if x["type"] in want]
    if len(hit) < 2: hit = [i for i, x in enumerate(sc) if x["type"] in OK][::2]
    r = random.Random(n * 7 + 3); places = [SETS[(n + k) % 4] for k in range(2)]
    return {"scenes": {i: places[k % 2] for k, i in enumerate(hit)}, "girl": n % 2 == 1, "fit": FITS[(n * 5 + r.randrange(2)) % 6]}


def _limb(x, y, w, c): return f'<path d="M0 0L{x} {y}" stroke="{O}" stroke-width="{w + 16}" stroke-linecap="round"/><path d="M0 0L{x} {y}" stroke="{c}" stroke-width="{w}" stroke-linecap="round"/>'


def host(q, p, left, top, w):
    shirt, pants = p["fit"]; SK, HAIR = ("#d99a6c", "#3a2036") if p["girl"] else ("#c88a5a", "#231a2b"); g = p["girl"]
    def arm(n): return f'<g id="{q}u{n}">{_limb(0, 112, 54, shirt)}<g transform="translate(0 112)"><g id="{q}a{n}">{_limb(0, 84, 46, shirt)}<g transform="translate(0 112)"><circle r="34" fill="{SK}" stroke="{O}" stroke-width="8"/><path d="M-18 14V38M0 18V44M17 14V38" stroke="{O}" stroke-width="25" stroke-linecap="round"/><path d="M-18 14V38M0 18V44M17 14V38" stroke="{SK}" stroke-width="12" stroke-linecap="round"/></g></g></g></g>'
    back = (f'<path d="M-118-110Q-150 60-96 96Q-60 40-70-40H70Q60 40 96 96Q150 60 118-110Z" fill="{HAIR}" stroke="{O}" stroke-width="10" stroke-linejoin="round"/>') if g else ""
    hair = (f'<path d="M-120-96Q-134-236 0-240Q134-236 120-96Q104-150 40-176Q-30-130-120-96Z" fill="{HAIR}" stroke="{O}" stroke-width="10" stroke-linejoin="round"/><circle cx="-112" cy="-52" r="10" fill="#ffd21f" stroke="{O}" stroke-width="5"/><circle cx="112" cy="-52" r="10" fill="#ffd21f" stroke="{O}" stroke-width="5"/>') if g else (
        f'<path d="M-120-104Q-146-190-92-214Q-84-262-20-244Q30-282 74-236Q136-232 122-160Q132-128 120-104Q104-150 78-158Q20-140-30-164Q-84-158-120-104Z" fill="{HAIR}" stroke="{O}" stroke-width="10" stroke-linejoin="round"/>'
        f'<path d="M-124-96Q-128-262 0-262Q128-262 124-96" fill="none" stroke="{O}" stroke-width="26"/><path d="M-124-96Q-128-262 0-262Q128-262 124-96" fill="none" stroke="#fff" stroke-width="10"/><rect x="-146" y="-130" width="42" height="74" rx="18" fill="{shirt}" stroke="{O}" stroke-width="8"/><rect x="104" y="-130" width="42" height="74" rx="18" fill="{shirt}" stroke="{O}" stroke-width="8"/>')
    eye = lambda x: f'<ellipse cx="{x}" cy="-80" rx="22" ry="27" fill="#fff" stroke="{O}" stroke-width="6"/><circle cx="{x + 4}" cy="-77" r="12" fill="{O}"/><circle cx="{x + 8}" cy="-82" r="4" fill="#fff"/>'
    return (f'<div class="a" id="{q}H" style="left:{left}px;top:{top}px;width:{w}px;height:{w * 2}px"><svg viewBox="0 0 500 1000" width="{w}" height="{w * 2}" style="overflow:visible"><ellipse cx="250" cy="985" rx="170" ry="20" fill="rgba(0,0,0,.3)"/><g id="{q}all">'
            f'<g transform="translate(212 650)">{_limb(-8, 270, 74, pants)}</g><g transform="translate(290 650)">{_limb(8, 270, 74, pants)}</g><path d="M140 975q0-52 62-52h44v52zM360 975q0-52-62-52h-44v52z" fill="#fff" stroke="{O}" stroke-width="9" stroke-linejoin="round"/>'
            f'<g transform="translate(250 330)">{back}</g><path d="M160 384Q250 338 340 384L356 690H144Z" fill="{shirt}" stroke="{O}" stroke-width="10" stroke-linejoin="round"/><path d="M186 590H314L326 668H174Z" fill="none" stroke="{O}" stroke-width="8" stroke-linejoin="round"/><path d="M190 368Q250 436 310 368" fill="none" stroke="{O}" stroke-width="14"/><path d="M262 440L222 520H250L238 576L284 494H256Z" fill="#fff" stroke="{O}" stroke-width="7" stroke-linejoin="round"/>'
            f'<rect x="222" y="315" width="56" height="58" fill="{SK}" stroke="{O}" stroke-width="9"/><g transform="translate(160 410)">{arm("L")}</g><g transform="translate(340 410)">{arm("R")}</g>'
            f'<g transform="translate(250 330)"><g id="{q}hd"><circle cx="-112" cy="-88" r="24" fill="{SK}" stroke="{O}" stroke-width="9"/><circle cx="112" cy="-88" r="24" fill="{SK}" stroke="{O}" stroke-width="9"/><path d="M-112-120Q-112 18 0 18Q112 18 112-120Q112-210 0-210Q-112-210-112-120Z" fill="{SK}" stroke="{O}" stroke-width="10"/>{hair}'
            f'<g id="{q}ey">{eye(-44)}{eye(44)}</g><path id="{q}bL" d="M-68-122L-22-122" stroke="{O}" stroke-width="10" stroke-linecap="round"/><path id="{q}bR" d="M22-122L68-122" stroke="{O}" stroke-width="10" stroke-linecap="round"/><path d="M-5-64Q-14-40 6-42" fill="none" stroke="{O}" stroke-width="7" stroke-linecap="round"/>'
            f'<g transform="translate(0 -16)"><g id="{q}mo"><path d="M-34-8Q0-2 34-8Q30 24 0 24Q-30 24-34-8Z" fill="#7a1622" stroke="{O}" stroke-width="6" stroke-linejoin="round"/><path d="M-16 17Q0 6 16 17Q0 26-16 17Z" fill="#ff7d86"/></g></g><path id="{q}sm" d="M-30-20Q0 6 30-20" fill="none" stroke="{O}" stroke-width="8" stroke-linecap="round"/></g></g></g></svg></div>')


def place(q, kind, s, e):
    """a drawn place behind the host; dark enough for white headlines and captions"""
    D = f"{e - s + .4:.2f}"; win = lambda x, y, k: f'<rect x="{x}" y="{y}" width="26" height="34" fill="{"#ffd977" if k % 3 else "#2d4a8f"}"/>'
    sway = f'tl.fromTo("#{q}mv",{{x:0}},{{x:-90,duration:{D},ease:"none"}},{s});'
    if kind == "room":
        v = ('<rect width="1080" height="1330" fill="#2b5fae"/><path d="M0 120H1080M0 300H1080M0 480H1080" stroke="#3670c4" stroke-width="10"/><g transform="translate(0 175)" stroke="#14204a" stroke-width="10"><rect x="700" y="470" width="300" height="330" rx="16" fill="#0f1f55"/><circle cx="910" cy="560" r="44" fill="#ffe9a8" stroke="none"/><path d="M850 470V800M700 635H1000"/>'
             '<rect x="60" y="520" width="330" height="24" fill="#c97b3d"/><rect x="84" y="430" width="38" height="90" fill="#ff6b5e"/><rect x="124" y="410" width="34" height="110" fill="#ffcf33"/><rect x="160" y="440" width="44" height="80" fill="#2fc48d"/><circle cx="310" cy="478" r="40" fill="#ff9d3c"/></g>'
             f'<rect y="1290" width="1080" height="700" fill="#1b2c5e"/><rect y="1290" width="1080" height="20" fill="#14204a"/><ellipse cx="540" cy="1420" rx="500" ry="90" fill="#253a78"/><g id="{q}mv" opacity=".0"></g>')
    elif kind == "roof":
        b = "".join(f'<g transform="translate({i * 190 - 20} {760 + (i * 137) % 230})"><rect width="172" height="700" fill="{["#3a2c78", "#2d2566", "#48368c"][i % 3]}" stroke="#14204a" stroke-width="8"/>' + "".join(win(26 + c * 48, 40 + r * 70, i + c * 2 + r) for c in range(3) for r in range(5)) + "</g>" for i in range(8))
        v = (f'<defs><linearGradient id="{q}sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3b1f7a"/><stop offset=".55" stop-color="#b2407f"/><stop offset="1" stop-color="#ff9d5c"/></linearGradient></defs><rect width="1080" height="1330" fill="url(#{q}sky)"/><circle cx="820" cy="800" r="130" fill="#ffd36b"/><g id="{q}mv">{b}</g><rect y="1290" width="1080" height="700" fill="#241a4d"/><rect y="1250" width="1080" height="44" fill="#4a3a8c" stroke="#14204a" stroke-width="8"/>')
    elif kind == "studio":
        t = "".join(f'<rect x="{x * 135 + 8}" y="{y * 135 + 330}" width="119" height="119" rx="12" fill="{"#135e63" if (x + y) % 2 else "#0f5055"}"/>' for x in range(8) for y in range(7))
        v = (f'<rect width="1080" height="1330" fill="#0c4146"/>{t}<g stroke="#14204a" stroke-width="10"><path d="M930 900L850 1300M930 900L1010 1300M930 900V1300" stroke-width="20"/><circle cx="930" cy="780" r="120" fill="none" stroke="#14204a" stroke-width="54"/><circle cx="930" cy="780" r="120" fill="none" stroke="#fff3c4" stroke-width="34"/><rect x="886" y="720" width="88" height="124" rx="14" fill="#26407f"/></g><path d="M0 1290H1080V2000H0Z" fill="#06292d"/><rect y="1290" width="1080" height="16" fill="#14204a"/><g id="{q}mv" opacity="0"></g>')
        sway = f'tl.fromTo("#{q}gl",{{opacity:.25}},{{opacity:.5,duration:.8,repeat:{max(1, int((e - s) / .8))},yoyo:true,ease:"sine.inOut"}},{s});'; v += f'<circle id="{q}gl" cx="930" cy="780" r="230" fill="#fff3c4" opacity=".3"/>'
    else:
        st = "".join(f'<circle cx="{(i * 379) % 1080}" cy="{(i * 211) % 1240}" r="{2 + i % 4}" fill="#fff" opacity="{.4 + (i % 5) / 9:.2f}"/>' for i in range(70))
        v = (f'<rect width="1080" height="1330" fill="#1a1450"/>{st}<circle cx="890" cy="720" r="120" fill="#ff8a5c" stroke="#14204a" stroke-width="10"/><path d="M730 760Q890 690 1050 670" fill="none" stroke="#ffd977" stroke-width="22" stroke-linecap="round"/><g id="{q}mv"><g transform="translate(90 190) rotate(28)"><path d="M0-90Q50-40 40 50H-40Q-50-40 0-90Z" fill="#fff" stroke="#14204a" stroke-width="9"/><circle cy="-20" r="17" fill="#5b8cff" stroke="#14204a" stroke-width="7"/><path d="M-40 20L-74 66L-38 54M40 20L74 66L38 54" fill="#ff6b5e" stroke="#14204a" stroke-width="8"/><path d="M-20 54L0 118L20 54Z" fill="#ffcf33"/></g></g>'
             '<path d="M0 1290Q540 1210 1080 1290V2000H0Z" fill="#3a3f7d" stroke="#14204a" stroke-width="10"/><ellipse cx="200" cy="1330" rx="90" ry="22" fill="#2b2f63"/><ellipse cx="860" cy="1350" rx="120" ry="26" fill="#2b2f63"/>')
        sway = f'tl.fromTo("#{q}mv",{{x:-120,y:60}},{{x:160,y:-80,duration:{D},ease:"none"}},{s});'
    return f'<svg class="a" style="left:0;top:-90px" viewBox="0 0 1080 1990" width="1080" height="1990">{v}</svg>', sway


CSS = """.tc{position:absolute;background:#fff;color:#14204a;border:9px solid #14204a;border-radius:40px;box-shadow:12px 14px 0 rgba(10,14,40,.55);display:grid;place-items:center;align-content:center;text-align:center}
.tail{position:absolute;width:56px;height:56px;background:#fff;border:9px solid #14204a;border-top:0;border-right:0;transform:rotate(45deg)}
.tr{display:flex;align-items:center;gap:22px;padding:0 24px;text-align:left}.tr .ti{flex:0 0 96px;height:96px;border-radius:26px;border:7px solid #14204a;background:var(--y);color:#14204a;display:grid;place-items:center}.tr .ti svg{width:56px;height:56px}
.toon .hd div{text-shadow:0 6px 0 #14204a,0 0 16px rgba(10,14,40,.8)}.toon .hd .k{text-shadow:none;border:7px solid #14204a}"""

# pose = [left upper, left fore, right upper, right fore] in degrees, outward positive; the mouth moves while a word is spoken
JS = """const POSE={idle:[14,18,14,18],shrug:[38,95,38,95],point:[16,20,84,6],pointL:[84,6,16,20],up:[16,22,140,14],cheer:[142,12,142,12],tell:[30,70,60,60]};
const mx=(a,b,x)=>a+(b-a)*x,eo=(x)=>{x=Math.min(1,Math.max(0,x));return 1-Math.pow(1-x,3)};
const actor=(q,s,e,keys,talk)=>{const G=(k)=>$(q+k),L=G("uL");ticks.push((t)=>{if(t<s-.3||t>e+.1)return;let k=0;while(k+1<keys.length&&t>=keys[k+1][0])k++;
 const x=eo((t-keys[k][0])/.32),A=POSE[keys[Math.max(0,k-1)][1]],B=POSE[keys[k][1]],a=B.map((v,i)=>mx(k?A[i]:v,v,x)),w=Math.sin(t*5.2),sad=keys[k][2]==="sad",hop=keys[k][2]==="hop"?70*Math.abs(Math.sin((t-keys[k][0])*7))*Math.max(0,1-(t-keys[k][0])/1.35):0;
 const on=talk.some((z)=>t>=z[0]&&t<=z[1]),v=on?.25+.75*Math.abs(Math.sin(t*15.7)*Math.cos(t*6.1)):0;
 G("all").setAttribute("transform",`translate(0 ${(-6-6*Math.sin(t*4.4)-hop).toFixed(2)}) rotate(${(1.3*Math.sin(t*2.2)).toFixed(2)} 250 980)`);G("hd").setAttribute("transform",`rotate(${((sad?-6:0)+4*Math.sin(t*2.7)+v*3).toFixed(2)})`);
 L.setAttribute("transform",`rotate(${(a[0]+3*w).toFixed(2)})`);G("aL").setAttribute("transform",`rotate(${(a[1]+5*w).toFixed(2)})`);G("uR").setAttribute("transform",`rotate(${(-a[2]-3*w).toFixed(2)})`);G("aR").setAttribute("transform",`rotate(${(-a[3]-5*w).toFixed(2)})`);
 const b=(t%2.6)>2.48?.1:1;G("ey").setAttribute("transform",`translate(0 ${-80*(1-b)}) scale(1 ${b})`);const br=sad?16:-6,up=sad?0:-6;G("bL").setAttribute("transform",`translate(0 ${up}) rotate(${-br} -45 -122)`);G("bR").setAttribute("transform",`translate(0 ${up}) rotate(${br} 45 -122)`);
 G("mo").style.display=v>.05?"":"none";G("sm").style.display=v>.05?"none":"";G("mo").setAttribute("transform",`scale(${(1-.12*v).toFixed(2)} ${(.3+.95*v).toFixed(2)})`);G("sm").setAttribute("transform",sad?"translate(0 -26) scale(1 -1)":"")})};
"""


def scene(q, x, p, kind, s, e, words, cue):
    """returns (html, js lines, sounds, cover time or None): the host talks on one side, the facts pop up on the other"""
    t = x["type"]; bg, js = place(q, kind, s, e); J = [js]; sfx = []; cov = None; b = ""
    def card(i, l, tp, w, h, body, col="#fff", cls="tc", extra=""): return f'<div class="{cls}" id="{q}{i}" style="left:{l}px;top:{tp}px;width:{w}px;height:{h}px;background:{col}">{extra}{body}</div>'
    txt = lambda v, size, m, c="", st="": f'<div class="fit {c}" data-max="{m}" style="font-size:{size}px;line-height:1.3;{st}">{E(v)}</div>'
    tail = '<div class="tail" style="left:-36px;top:150px"></div>'
    if t in ("points", "steps", "number", "compare"):                                          # host right, cards left
        hl, keys = 670, [(s, "pointL", ""), ((s + e) / 2, "tell", ""), (e - .9, "pointL", "")]
        if t in ("points", "steps"):
            its = x["items"][:3]; h = 208
            for k, it in enumerate(its):
                ic = it.get("icon") if it.get("icon") in C.ICONS else "check"; mark = f'<span class="num" style="font-size:60px">{k + 1}</span>' if t == "steps" else f'<svg viewBox="0 0 24 24"><path fill="currentColor" d="{C.ICONS[ic]}"/></svg>'
                b += card(f"c{k}", 44, 530 + k * (h + 26) + (70 if len(its) == 2 else 0), 620, h, f'<div class="ti">{mark}</div><div>{txt(it["text"], 56, 430)}{txt(it["sub"], 40, 430, "", "opacity:.8;") if it.get("sub") else ""}</div>', cls="tc tr")
                tk = cue(it, k, len(its)) if k else round(s + .3, 3); J.append(f'pop("#{q}c{k}",{tk},{{x:-220,y:0}});'); sfx.append((tk, "pop"))
        elif t == "number":
            t1 = cue({"cue": x.get("cue")}, 1, 3); b = card("c", 44, 560, 620, 380, f'<div class="num fit" id="{q}v" data-max="540" style="font-size:180px;line-height:1.15;color:#1c49c9">{E(x["value"])}</div>{txt(x.get("label", ""), 54, 540)}')
            J.append(f'pop("#{q}c",{t1 - .15:.3f},{{x:-220,y:0}});count("{q}v",{t1 - .15:.3f},{min(t1 + .7, e - .35):.3f},{json.dumps(str(x["value"]))});'); sfx.append((t1, "pop"))
            for k, c in enumerate(x.get("chips", [])[:3]):
                b += f'<div class="tc" id="{q}h{k}" style="left:{44 + k * 210}px;top:1000px;width:194px;height:104px;border-radius:30px;background:var(--y)">{txt(c, 40, 160)}</div>'; tk = min(t1 + .5 + k * .35, e - .6); J.append(f'pop("#{q}h{k}",{tk:.3f});')
        else:
            for k, (it, col) in enumerate(zip((x["left"], x["right"]), ("#ffd9d6", "#c9f7de"))):
                b += card(f"c{k}", 44, 540 + k * 330, 620, 290, f'{txt(it["name"], 54, 540)}<div class="num fit" id="{q}v{k}" data-max="540" style="font-size:130px;line-height:1.15">{E(it["value"])}</div>', col)
                tk = cue(it, k, 2) if k else round(s + .3, 3); J.append(f'pop("#{q}c{k}",{tk},{{x:-220,y:0}});count("{q}v{k}",{tk},{min(tk + .7, e - .35):.3f},{json.dumps(str(it["value"]))});'); sfx.append((tk, "pop"))
    else:                                                                                       # host left, bubble right
        hl = 20
        if t == "hook":
            t1, t2 = cue({"cue": x.get("card_cue")}, 1, 3), cue({"cue": x.get("stamp_cue")}, 2, 3); t2 = min(max(t2, t1 + .4), e - .5)
            b = card("c", 450, 560, 580, 280, txt(x.get("card", ""), 76, 500), extra=tail) + f'<div class="a" id="{q}z" style="left:450px;top:900px;width:580px;display:grid;place-items:center"><div class="stamp fit" data-max="480" style="position:static;background:var(--r);border:8px solid #14204a;font-size:78px">{E(x.get("stamp", ""))}</div></div>'
            J.append(f'pop("#{q}c",{t1});slam("#{q}z",{t2},-5);'); sfx += [(t1, "pop"), (t2 + .2, "hit")]; keys = [(s, "shrug", "sad"), (t2, "cheer", "hop")]; cov = min(e - .2, t2 + .45)
        elif t == "reveal":
            t1, t2 = s + .3, cue({"cue": x.get("cue")}, 1, 2); keys = [(s, "cheer", "hop"), (max(t2, s + 1.4), "point", "")]
            b = (f'<div class="a" id="{q}b" style="left:440px;top:500px;width:600px;display:grid;place-items:center"><div class="num fit" data-max="560" style="font-size:210px;line-height:1.15;color:var(--g);text-shadow:0 9px 0 #14204a,0 0 20px rgba(10,14,40,.6)">{E(x.get("big", "FREE"))}</div></div>'
                 + card("c", 450, 780, 580, 360, txt(x["name"], 92, 500, "num") + txt(x.get("sub", ""), 48, 500) + f'<div class="fit" data-max="470" style="font-size:42px;line-height:1.4;margin-top:12px;background:#14204a;color:#fff;border-radius:30px;padding:2px 26px">{E(x.get("badge", ""))}</div>'))
            J.append(f'slam("#{q}b",{t1:.3f},0);pop("#{q}c",{t2},{{x:220,y:0}});'); sfx += [(t1 + .2, "hit"), (t2, "pop")]
        else:
            t1, t2 = round(s + .3, 3), cue({"cue": x.get("tip_cue")}, 1, 2); t2 = min(max(t2, t1 + .5), e - .5); keys = [(s, "up", ""), (t2, "tell", ""), (min(t2 + 1.6, e - .4), "point", "")]
            b = card("c", 450, 540, 580, 330, txt(x.get("title", ""), 56, 500) + txt(x.get("value", ""), 112, 500, "num", "color:#1c49c9;"), extra=tail) + card("t", 450, 930, 580, 200, f'<div class="ti" style="background:var(--g)"><svg viewBox="0 0 24 24"><path fill="currentColor" d="{C.ICONS["check"]}"/></svg></div>{txt(x.get("tip", ""), 56, 390)}', cls="tc tr")
            J.append(f'pop("#{q}c",{t1},{{x:220,y:0}});pop("#{q}t",{t2:.3f},{{x:220,y:0}});'); sfx += [(t1, "pop"), (t2, "notif")]
    talk = [[round(w[0], 2), round(w[1], 2)] for w in words]
    J.append(f'actor("{q}",{s},{e},{json.dumps([[round(k[0], 3), k[1], k[2]] for k in keys])},{json.dumps(talk)});tl.fromTo("#{q}H",{{x:{-500 if hl < 300 else 500}}},{{x:0,duration:.45,ease:"back.out(1.4)",immediateRender:true}},{s});')
    return bg + host(q, p, hl, 505, 395), J, sfx, cov, b
