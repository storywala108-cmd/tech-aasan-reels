"""AI Influencer Ad mode: Gemini writes 4 lines per language + all on-screen copy -> ready Flow prompts (you paste,
approve and download in Flow) -> clips are found in Downloads and matched by Whisper -> hologram / floating-card
motion graphics in the client's brand colours -> captions, music, SFX -> reel + thumbnail."""
import glob, html, json, os, re, shutil, time
from . import common as C, story as ST

E = html.escape

def write_script(client, brief, langs, log, gender="female", topic="", example=""):
    names = ", ".join(f"{C.LANGS[l][0]} ({l})" for l in langs)
    who = "young male AI influencer (a man)" if gender == "male" else "young female AI influencer (a woman)"
    prompt = f"""You write premium Indian social-media video ads presented by a {who} who speaks to
camera. Write an ORIGINAL ~32-second reel for this business, in these languages: {names}.
Business: {client.get('name')}  | spoken brand name: {client.get('spoken_name') or client.get('name')}
What they offer: {client.get('about','')}
Services/products: {', '.join(client.get('services', []))}
Phone: {client.get('phone','')} | Website: {client.get('website','')}
Focus / offer of this ad: {brief}
THE AD IS ABOUT: {topic or "the business's main service"} (if several services are listed, present them together as
one package: line2 + line3 + the cards cover all of them).
EXAMPLE BUSINESS the viewer should picture: {example or "choose a fitting everyday Indian business (not always a kirana store)"} -
the problem, the chat, chips, cards and the story cutaway fit this kind of business.

The reel is 4 talking shots of 8 seconds. For EACH language write 4 spoken lines (natural, punchy, how a real Indian
creator talks; Hindi in Devanagari, Bhojpuri in Devanagari as natural spoken Bhojpuri ("रउआ", "बा", "हमनी"), Kannada in Kannada script; brand names/AI/WhatsApp may stay Latin):
 line1 = relatable problem hook (max 17 words; Kannada max 13),
 line2 = the solution: brand name + main benefit (max 18 words; Kannada max 14),
 line3 = list 3-4 services/benefits + the offer (max 18 words; Kannada max 14),
 line4 = call to action (WhatsApp/call now) + brand + short tagline (max 15 words; Kannada max 12).
No false claims, no prices unless given. NEVER put phone numbers, URLs or e-mails in the spoken lines (they are shown on screen); say 'WhatsApp us now' / 'call now' instead.
Also for each language the on-screen copy (in that language, short!):
 hook1 (2-4 words) + hook2 (2-5 words): frame-0 headline, hook2 is the punch;
 pain_title (2-3 words) + pain_sub (2-3 words): notification shown 3 times (the problem);
 pain_icon: one of [{C.ICON_NAMES}];
 ring (2-4 words: problem happening) and missed (2-4 words: problem result); lost (2-3 words red stamp);
 cust (customer chat message, max 9 words) and bot (business AI reply, max 11 words, may include one emoji);
 chips: 4 x {{"icon":..., "text": 2-4 words}} benefits floating around the chat;
 cards: 4 x {{"icon":..., "title": 1-3 words, "sub": 2-4 words}} services/products cards;
 badge (offer, 2-5 words), live (2-5 words extra benefit), cta (2-4 words button text), slogan (3-7 words),
 demo (2-6 words end-card button), thumb1 (2-4 words), thumb2 (2-3 words punch), caption (1-2 lines), hashtags (8);
 insert: a 2-3 second cartoon cutaway that shows the problem in line1 like a story, in this language:
   {{"type":"sleep" (owner asleep at night, phone silent) or "busy" (owner busy at the counter, phone ringing unanswered),
   "name":"owner's role or a common Indian first name","label":"2-4 words"}};
 cues: words copied EXACTLY from the lines: {{"pain": word in line1 where the problem starts, "missed": later word in
 line1, "lost": word near end of line1, "chips": 4 words from line2 in order, "cards": 4 words from line3 in order
 (one per card), "badge": word in line3 where the offer is said, "cta": word in line4, "prof": word in line4 where the
 brand name is said}}.
Also (English): outfit (one stylish, decent, professional outfit using the brand colour, described in plain words like 'emerald green',
never a hex code; no full stop), settings: 4 PLACES only (a short noun phrase each, no camera/shot words, no full stop)
that fit this business, for [S1 talking shot, S2 holding a phone, S3 beside a desk/counter, S4 walking toward camera], profile_desc (5-7 words), profile_grid (4 x 1-2 words).
Return JSON: {{"outfit":"","settings":["","","",""],"profile_desc":"","profile_grid":[],"langs":{{"<code>":{{"lines":[4],
"hook1":"","hook2":"","pain_title":"","pain_sub":"","pain_icon":"","ring":"","missed":"","lost":"","cust":"","bot":"",
"chips":[],"cards":[],"badge":"","live":"","cta":"","slogan":"","demo":"","thumb1":"","thumb2":"","caption":"",
"hashtags":[],"insert":{{}},"cues":{{}}}}}}}}"""
    s = C.gemini_json(prompt, log)
    for l in langs:
        x = s.get("langs", {}).get(l)
        if not x or len(x.get("lines", [])) < 4:
            raise RuntimeError(f"AI script for {l} incomplete; try again")
        x["lines"] = [str(t).strip() for t in x["lines"][:4]]
        x.setdefault("chips", []); x.setdefault("cards", []); x.setdefault("cues", {})
        x["chips"] = (x["chips"] + [{"icon": "bolt", "text": ""}] * 4)[:4]
        x["cards"] = (x["cards"] + [{"icon": "star", "title": "", "sub": ""}] * 4)[:4]
    s.setdefault("settings", ["bright modern office"] * 4)
    return s

def flow_prompts(client, s, langs, gender="female"):
    man = gender == "male"
    W = "man" if man else "woman"; she = "he" if man else "she"; her = "his" if man else "her"
    clean = lambda t: re.sub(r"#[0-9a-fA-F]{3,6}", "", str(t)).strip().rstrip(".").strip()
    st = [clean(x) for x in (s.get("settings", []) + ["a bright modern office"] * 4)[:4]]
    s["outfit"] = clean(s.get("outfit", "a tailored blazer over a plain top"))
    stills = (f"Using the attached photo as the face/identity reference (keep this exact young Indian {W}: same face, same eyes, "
              f"same lips, same hair), generate 4 separate photorealistic 9:16 vertical images with Nano Banana, like stills from a "
              f"premium multinational brand TV commercial shot on a cinema camera, natural skin texture, soft daylight, shallow depth "
              f"of field. In ALL images {her} head and neck are perfectly straight and upright (no head tilt), {she} looks directly into "
              f"the camera with a warm confident smile, and {she} wears {s.get('outfit','a tailored blazer over a plain top')}. "
              f"No text, no logos, no watermarks anywhere. Image 1: full-body shot, {she} is walking toward the camera through {st[3]}. "
              f"Image 2: medium close-up from the chest up, standing in {st[0]}, blurred background, hands relaxed in front. "
              f"Image 3: medium shot, {she} holds a smartphone in one hand at chest height (screen facing her, not visible) in {st[1]}. "
              f"Image 4: medium shot, {she} stands beside a desk or counter in {st[2]}.")
    vids = {}
    for l in langs:
        ln = s["langs"][l]["lines"]; nm = C.LANGS[l][0]
        vids[l] = (f"Now make 4 separate 8-second 9:16 vertical videos with Veo 3.1 Fast. Premium brand TV commercial look, "
                   f"photorealistic real human presenter, the SAME {W} and the SAME warm, friendly, energetic young Indian {'male' if man else 'female'} "
                   f"voice in all four, head upright, looking into the camera, clear {nm} lip-sync, natural hand gestures. "
                   f"{she.capitalize()} speaks {nm} like a native speaker. No background music, no subtitles, no on-screen text. "
                   f"{l.upper()}-1: start frame Image 2 (chest-up close-up); subtle slow push-in; {she} says in {nm}: \"{ln[0]}\" "
                   f"{l.upper()}-2: start frame Image 3 (holding the phone); {she} glances at the phone, smiles, looks at the camera and says in {nm}: \"{ln[1]}\" "
                   f"{l.upper()}-3: start frame Image 4 (beside the desk/counter); {she} counts on {her} fingers and says in {nm}: \"{ln[2]}\" "
                   f"{l.upper()}-4: start frame Image 1 (walking); {she} walks toward the camera as it tracks back, stops, points at the camera "
                   f"with a big smile and says in {nm}: \"{ln[3]}\"")
    return {"stills": stills, "videos": vids}

# ---------------- clip import ----------------
def _norm(t):
    t = re.sub(r"[\s\.,!?।…'\"“”‘’\-]+", "", t.lower())
    return t

def _lat(t):
    """script-agnostic consonant skeleton (Devanagari/Kannada/Tamil/Telugu/Latin -> same letters)"""
    import unicodedata
    out = []
    for ch in str(t):
        if ord(ch) < 128:
            out.append(ch.lower()); continue
        try:
            nm = unicodedata.name(ch)
        except ValueError:
            continue
        if " LETTER " in nm and "VOWEL" not in nm:
            out.append(nm.split()[-1].lower())
        elif "SIGN ANUSVARA" in nm:
            out.append("n")
    t = "".join(out).replace("ph", "f").replace("w", "v").replace("q", "k").replace("x", "ks").replace("z", "j")
    t = re.sub(r"(?<=[bcdgjklmnprstv])h", "", t).replace("c", "k")
    return re.sub(r"[^bdfgjklmnprstvy]", "", t)

def _hid(path):
    import hashlib
    return hashlib.md5(path.encode("utf-8")).hexdigest()[:12]

def _skel(t):  # consonant skeleton: robust against matra / spelling differences
    t = _norm(t)
    return re.sub(r"[ा-्ऀ-ःಾ-್ಁ-ಃaeiou]", "", t)

def import_clips(pdir, s, langs, since, log):
    from rapidfuzz import fuzz
    cdir = os.path.join(pdir, "clips"); os.makedirs(cdir, exist_ok=True)
    cache = os.path.join(cdir, "_cache"); os.makedirs(cache, exist_ok=True)
    state = C.jload(os.path.join(pdir, "clips.json"), {}) or {}
    state.setdefault("scores", {}); state.setdefault("map", {})
    cands = []
    for folder in (os.path.join(os.path.expanduser("~"), "Downloads"), os.path.join(pdir, "inbox")):
        for f in glob.glob(os.path.join(folder, "*.mp4")):
            if os.path.getmtime(f) >= since - 5 and f not in state["scores"]:
                cands.append(f)
    changed = False
    for f in sorted(cands, key=os.path.getmtime):
        try:
            if time.time() - os.path.getmtime(f) < 3:
                continue  # still downloading
            sc = {}
            for l in langs:
                ww, _ = C.transcribe_words(f, C.LANGS[l][2])
                C.jsave(os.path.join(cache, f"{_hid(f)}_{l}.json"), ww)
                said = " ".join(w[2] for w in ww)
                for i, line in enumerate(s["langs"][l]["lines"]):
                    sc[f"{l}{i+1}"] = max(fuzz.ratio(_norm(said), _norm(line)), fuzz.ratio(_skel(said), _skel(line)),
                                          fuzz.ratio(_lat(said), _lat(line)) - 5)
            state["scores"][f] = sc; changed = True
            top = max(sc.values()) if sc else 0
            if top < 40:
                log(f"Clip {os.path.basename(f)} did not match any line (best {top:.0f}%) — skipped")
        except Exception as e:
            state["scores"][f] = {}; log(f"Could not read {os.path.basename(f)}: {e}")
    if changed:
        # one clip per slot, one slot per clip: best scores win first (stops 'website/app' lines landing in English)
        pairs = sorted(((v, f, k) for f, d in state["scores"].items() for k, v in d.items() if v >= 40), reverse=True)
        used_f, new_map = set(), {}
        for v, f, k in pairs:
            if k in new_map or f in used_f or not os.path.exists(f):
                continue
            new_map[k] = {"file": os.path.basename(f), "src": f, "score": round(v)}; used_f.add(f)
        for k, m in new_map.items():
            if state["map"].get(k, {}).get("src") != m["src"]:
                l = k[:-1]
                shutil.copy(m["src"], os.path.join(cdir, k + ".mp4"))
                shutil.copy(os.path.join(cache, f"{_hid(m['src'])}_{l}.json"), os.path.join(cdir, k + ".words.json"))
                log(f"Clip {m['file']} → {k} (match {m['score']}%)")
        state["map"] = new_map
    C.jsave(os.path.join(pdir, "clips.json"), state)
    missing = [f"{l}{i}" for l in langs for i in range(1, 5) if f"{l}{i}" not in state["map"]]
    return state["map"], missing

# ---------------- build ----------------
def build_base(pdir, L, script_line, log):
    segs, t0, parts = [], 0.0, []
    for i in range(1, 5):
        f = os.path.join(pdir, "clips", f"{L}{i}.mp4")
        ww = C.jload(f.replace(".mp4", ".words.json")) or C.transcribe_words(f, C.LANGS[L][2])[0]
        vd = C.duration(f)
        regs = C.speech_frames(f)
        while len(regs) > 1 and regs[-1][1] - regs[-1][0] < 0.35 and regs[-1][0] - regs[-2][1] >= 0.1:
            regs.pop()                         # short burst after the last word = noise, not speech
        end = regs[-1][1] if regs else (ww[-1][1] if ww else vd)
        dur = round(min(vd - .05, end + 0.25) * 30) / 30
        words = [[round(a + t0, 3), round(b + t0, 3), w] for a, b, w in C.map_script_words(script_line[i - 1], ww, 0, dur)]
        segs.append({"start": round(t0, 3), "dur": dur, "words": words}); parts.append((f, dur)); t0 += dur
    fc, ins = "", []
    for k, (f, d) in enumerate(parts):
        ins += ["-t", f"{d:.4f}", "-i", f]
        fc += (f"[{k}:v]scale=1080:1920:flags=lanczos,unsharp=5:5:0.6,fps=30,setparams=color_primaries=bt709:"
               f"color_trc=bt709:colorspace=bt709:range=tv,setsar=1[v{k}];[{k}:a]aresample=48000,aformat=channel_layouts=stereo,{C.VOICE_POLISH},afade=t=out:st={max(0, d - .15):.3f}:d=0.15[a{k}];")
    fc += "".join(f"[v{k}][a{k}]" for k in range(4)) + "concat=n=4:v=1:a=1[v][a]"
    hf = os.path.join(pdir, f"hf_{L}"); C.copy_assets(os.path.join(hf, "assets"))
    C.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", fc, "-map", "[v]", "-c:v", "libx264", "-preset", "slow",
           "-crf", "15", "-pix_fmt", "yuv420p", "-g", "30", "-an", os.path.join(hf, "assets", "base.mp4"),
           "-map", "[a]", "-c:a", "pcm_s16le", os.path.join(pdir, f"voice_{L}.wav")])
    left = C.static_scan(os.path.join(pdir, f"voice_{L}.wav"), [w for g in segs for w in g["words"]], end=t0)
    log(f"[{L}] static check on voice: " + ("clean ✓" if len(left) < 3 else f"{len(left)} noisy spots near {left[:5]}"))
    return hf, segs, round(t0, 3)

def build(pdir, client, s, L, log):
    x = s["langs"][L]; font = C.LANGS[L][3]
    hf, segs, talk = build_base(pdir, L, x["lines"], log)
    logo = client.get("logo_path")
    if logo: shutil.copy(logo, os.path.join(hf, "assets", "logo.png"))
    END = 3.8; total = round(talk + END, 3)
    S = [g["start"] for g in segs]
    def kt(si, word, frac):
        w0 = str(word or "").strip(".,!?।").lower()
        if w0:
            for a, b, w in segs[si]["words"]:
                if w0 in w.lower() or w.lower().strip(".,!?।") in w0 and len(w) > 2:
                    return a
        return segs[si]["start"] + segs[si]["dur"] * frac
    cu = x.get("cues", {}); ch = (cu.get("chips") or [None] * 4) + [None] * 4; cd = (cu.get("cards") or [None] * 4) + [None] * 4
    k = {"n1": max(kt(0, cu.get("pain"), .25), 1.55), "lost": kt(0, cu.get("lost"), .78),
         "chips": [kt(1, ch[i], .3 + .15 * i) for i in range(4)], "cards": [kt(2, cd[i], .1 + .18 * i) for i in range(4)],
         "cost": kt(2, cu.get("badge"), .75), "cta": kt(3, cu.get("cta"), .3), "prof": kt(3, cu.get("prof"), .55)}
    k["n2"] = max(kt(0, cu.get("missed"), .45), k["n1"] + 1.0)
    k["lost"] = max(k["lost"], k["n2"] + .6)
    k["chips"] = [min(max(t, S[1] + 1.0), S[2] - 1.2) for t in k["chips"]]
    k["cards"] = sorted(min(max(t, S[2] + .2), S[3] - 1.2) for t in k["cards"])
    k["cost"] = max(k["cost"], k["cards"][-1] + .5)
    J, sfx = [], []
    a = J.append
    for t in S[1:] + [talk]:
        a(f'tl.fromTo("#flash",{{opacity:.55}},{{opacity:0,duration:.28,ease:"power2.out",immediateRender:false}},{t:.3f});')
        if t < talk: sfx.append((t - .12, "whoosh"))
    for t in S[1:]:
        a(f'tl.fromTo("#vwrap",{{scale:1.08}},{{scale:1,duration:.5,ease:"power3.out",immediateRender:false}},{t:.3f});')
    a('tl.fromTo("#chip",{opacity:0,x:-40},{opacity:1,x:0,duration:.5,ease:"power3.out"},.25);')
    a(f'tl.to("#chip",{{opacity:0,duration:.25}},{talk-.3:.3f});')
    # seg 1
    a('tl.fromTo("#hook1",{opacity:1,scale:1.12},{opacity:1,scale:1,duration:.45,ease:"power3.out"},0);')
    a('tl.fromTo("#hook2",{opacity:1,scale:1.18,rotation:-3},{opacity:1,scale:1,rotation:-2,duration:.5,ease:"back.out(2)"},0);')
    a(f'tl.to("#hook",{{opacity:0,y:-60,duration:.3,ease:"power2.in"}},{k["n1"]-.2:.3f});')
    for i in range(3):
        a(f'tl.fromTo("#nt{i}",{{opacity:0,x:-120,rotationY:35}},{{opacity:1,x:0,rotationY:14,duration:.45,ease:"back.out(1.6)"}},{k["n1"]+i*.45:.3f});'); sfx.append((k["n1"] + i * .45, "notif" if i == 0 else "pop"))
    ins = x.get("insert") or {}
    use_ins = ins.get("type") in ("sleep", "busy")
    ins_html = ""
    if use_ins:
        i0, i1 = k["n1"] + .1, min(max(k["lost"] - .1, k["n1"] + 2.4), S[1] - .4)
        mood = "night" if ins["type"] == "sleep" else "day"
        sc = {"type": ins["type"], "mood": mood, "name": ins.get("name", ""), "label": ins.get("label", "")}
        inner = ST.scene_markup(sc, "ins0", i0, i1, client.get("color1") or "#16a34a", a, sfx)
        ins_html = f'<div id="insw" class="{mood}"><div id="ins0" class="iscene {mood}">{inner}</div></div>'
        a(f'tl.fromTo("#insw",{{opacity:0,scale:.5,rotationY:-50}},{{opacity:1,scale:1,rotationY:-12,duration:.45,ease:"back.out(1.6)"}},{i0-.15:.3f});')
        a(f'tl.to("#insw",{{opacity:0,scale:.8,duration:.25}},{i1:.3f});tl.set("#insw",{{opacity:0}},{i1+.26:.3f});')
        sfx.append((i0 - .15, "whoosh"))
    else:
        a(f'tl.fromTo("#ring",{{opacity:0,scale:.6,rotationY:-40}},{{opacity:1,scale:1,rotationY:-14,duration:.5,ease:"back.out(1.6)"}},{k["n1"]:.3f});')
    for j in range(8):
        a(f'tl.to("#ringicon",{{rotation:{-14 if j % 2 == 0 else 14},duration:.07}},{k["n1"]+.2+j*.08:.3f});')
    for r in range(3):
        a(f'tl.fromTo("#pulse{r}",{{scale:.6,opacity:.8}},{{scale:2.2,opacity:0,duration:1.1,ease:"power1.out"}},{k["n1"]+r*.4:.3f});')
    a(f'tl.to("#ringicon",{{rotation:0,duration:.1}},{k["n2"]-.05:.3f});tl.set("#ringtxt",{{opacity:0}},{k["n2"]:.3f});')
    a(f'tl.fromTo("#misstxt",{{opacity:0,y:10}},{{opacity:1,y:0,duration:.2}},{k["n2"]:.3f});')
    a(f'tl.to("#ringcard",{{borderColor:"rgba(255,70,70,.95)",boxShadow:"0 0 46px rgba(255,60,60,.65)",duration:.25}},{k["n2"]:.3f});tl.to("#ringbadge",{{backgroundColor:"#ff3b3b",duration:.2}},{k["n2"]:.3f});')
    if use_ins:
        a('tl.set("#ring",{opacity:0},0);')
    a(f'tl.fromTo("#lost",{{opacity:0,scale:2.4,rotation:-14}},{{opacity:1,scale:1,rotation:-6,duration:.32,ease:"power4.in"}},{k["lost"]:.3f});'); sfx.append((k["lost"] + .3, "hit"))
    a(f'tl.to(["#notes","#ring","#lost"],{{opacity:0,duration:.25}},{S[1]-.28:.3f});tl.set(["#notes","#ring","#lost"],{{opacity:0}},{S[1]:.3f});')
    # seg 2 hologram
    h0 = S[1] + .35
    a(f'tl.fromTo("#beam",{{opacity:0,scaleY:0}},{{opacity:1,scaleY:1,duration:.4,ease:"power2.out"}},{h0:.3f});')
    a(f'tl.fromTo("#holo",{{opacity:0,scaleY:.03,scaleX:.5,y:120}},{{opacity:1,scaleY:1,scaleX:1,y:0,duration:.6,ease:"expo.out"}},{h0+.12:.3f});'); sfx.append((h0, "rise"))
    for dt, op in [(.75, .55), (.8, 1), (.86, .7), (.9, 1)]:
        a(f'tl.set("#holo",{{opacity:{op}}},{h0+dt:.3f});')
    a(f'tl.fromTo("#scan",{{yPercent:-100}},{{yPercent:220,duration:1.4,ease:"none"}},{h0+.2:.3f});')
    a(f'tl.fromTo("#m1",{{opacity:0,y:24,scale:.9}},{{opacity:1,y:0,scale:1,duration:.3,ease:"back.out(2)"}},{h0+.9:.3f});'); sfx.append((h0 + .9, "notif"))
    rep = max(k["chips"][1] - .3, h0 + 2.0)
    a(f'tl.fromTo("#typing",{{opacity:0}},{{opacity:1,duration:.15}},{h0+1.4:.3f});tl.set("#typing",{{opacity:0}},{rep:.3f});')
    for j in range(int((rep - h0 - 1.4) / .3) + 1):
        for dd in range(3):
            a(f'tl.to("#td{dd}",{{y:-7,duration:.12,yoyo:true,repeat:1}},{h0+1.45+j*.3+dd*.08:.3f});')
    a(f'tl.fromTo("#m2",{{opacity:0,y:24,scale:.9}},{{opacity:1,y:0,scale:1,duration:.3,ease:"back.out(2)"}},{rep:.3f});'); sfx.append((rep, "pop"))
    a(f'tl.fromTo("#rt",{{opacity:0,scale:.5}},{{opacity:1,scale:1,duration:.3,ease:"back.out(3)"}},{rep+.35:.3f});')
    for i, frm in enumerate([-1, 1, -1, 1]):
        t = k["chips"][i]
        a(f'tl.fromTo("#ch{i}",{{opacity:0,x:{frm*140},rotationY:{-frm*40}}},{{opacity:1,x:0,rotationY:{-frm*16},duration:.45,ease:"back.out(1.7)"}},{t:.3f});'); sfx.append((t, "pop"))
        a(f'tl.to("#ch{i}",{{y:"-=12",duration:1.1,ease:"sine.inOut",yoyo:true,repeat:{max(1,int((S[2]-t)/1.1)-1)}}},{t+.45:.3f});')
    a(f'tl.to(["#holo","#beam","#ch0","#ch1","#ch2","#ch3"],{{opacity:0,duration:.25}},{S[2]-.28:.3f});tl.set(["#holo","#beam","#ch0","#ch1","#ch2","#ch3"],{{opacity:0}},{S[2]:.3f});')
    # seg 3 cards
    for i, side in enumerate([-1, 1, -1, 1]):
        t = k["cards"][i]
        a(f'tl.fromTo("#cd{i}",{{opacity:0,scale:.4,x:{side*160},rotationY:{-side*60},filter:"brightness(3)"}},{{opacity:1,scale:1,x:0,rotationY:{-side*18},filter:"brightness(1)",duration:.55,ease:"back.out(1.5)"}},{t-.08:.3f});'); sfx.append((t - .05, "pop"))
        a(f'tl.to("#cd{i}",{{y:"-=14",duration:1.2,ease:"sine.inOut",yoyo:true,repeat:{max(1,int((S[3]-t)/1.2)-1)}}},{t+.5:.3f});')
    a(f'tl.fromTo("#badge",{{opacity:0,scale:2.2,rotation:-8}},{{opacity:1,scale:1,rotation:-3,duration:.35,ease:"power4.in"}},{k["cost"]-.12:.3f});'); sfx.append((k["cost"] + .2, "hit"))
    a(f'tl.fromTo("#badgeglint",{{xPercent:-120}},{{xPercent:260,duration:.8,ease:"power2.inOut"}},{k["cost"]+.35:.3f});')
    a(f'tl.fromTo("#live",{{opacity:0,y:16}},{{opacity:1,y:0,duration:.3,ease:"power3.out"}},{k["cost"]+.55:.3f});')
    a(f'tl.to(["#cd0","#cd1","#cd2","#cd3"],{{opacity:0,duration:.25}},{S[3]-.28:.3f});')
    a(f'tl.to(["#badge","#live"],{{opacity:0,y:-30,duration:.25}},{max(S[3]+.9,k["cta"]-.35):.3f});')
    # seg 4
    a(f'tl.fromTo("#cta",{{opacity:0,y:80,scale:.8}},{{opacity:1,y:0,scale:1,duration:.45,ease:"back.out(1.8)"}},{k["cta"]-.1:.3f});'); sfx.append((k["cta"], "pop"))
    a(f'tl.fromTo("#ctaglint",{{xPercent:-120}},{{xPercent:260,duration:.9,ease:"power2.inOut"}},{k["cta"]+.5:.3f});')
    a(f'tl.to("#ctabtn",{{scale:1.05,duration:.35,ease:"sine.inOut",yoyo:true,repeat:5}},{k["cta"]+.5:.3f});')
    pt = max(k["prof"] - .2, k["cta"] + .8)
    a(f'tl.fromTo("#prof",{{opacity:0,x:-260,rotationY:55}},{{opacity:1,x:0,rotationY:16,duration:.6,ease:"expo.out"}},{pt:.3f});'); sfx.append((pt, "whoosh"))
    a(f'tl.to(["#cta","#prof"],{{opacity:0,duration:.25}},{talk-.25:.3f});')
    # end card
    e0 = talk
    a(f'tl.fromTo("#endbg",{{opacity:0}},{{opacity:1,duration:.35}},{e0:.3f});')
    a(f'tl.fromTo("#endlogo",{{opacity:0,scale:.6,filter:"blur(18px)"}},{{opacity:1,scale:1,filter:"blur(0px)",duration:.7,ease:"expo.out"}},{e0+.15:.3f});')
    a(f'tl.fromTo("#endsweep",{{xPercent:-140}},{{xPercent:240,duration:.9,ease:"power2.inOut"}},{e0+.7:.3f});')
    a(f'tl.fromTo("#endslogan",{{opacity:0,y:30}},{{opacity:1,y:0,duration:.45,ease:"power3.out"}},{e0+.75:.3f});')
    for i in range(3):
        a(f'tl.fromTo("#er{i}",{{opacity:0,y:30}},{{opacity:1,y:0,duration:.4,ease:"power3.out"}},{e0+1.0+i*.14:.3f});')
    a(f'tl.fromTo("#enddemo",{{opacity:0,scale:.8}},{{opacity:1,scale:1,duration:.4,ease:"back.out(2)"}},{e0+1.15:.3f});')
    a(f'tl.fromTo("#endglow",{{rotation:0}},{{rotation:40,duration:{END:.2f},ease:"none"}},{e0:.3f});')
    # captions
    allw = [w for g in segs for w in g["words"]]; groups, cur = [], []
    for w in allw:
        cur.append(w)
        if len(cur) >= 3 or w[2][-1:] in "?!।.…,":
            groups.append(cur); cur = []
    if cur: groups.append(cur)
    merged = []
    for g in groups:
        if merged and (len(g) == 1 or len(merged[-1]) == 1) and len(merged[-1]) + len(g) <= 4: merged[-1] += g
        else: merged.append(g)
    caps = []
    for gi, g in enumerate(merged):
        g0 = max(.12, g[0][0] - .05); g1 = merged[gi + 1][0][0] - .05 if gi + 1 < len(merged) else talk - .05
        g1 = min(g1, g[-1][1] + .6); sp = []
        for wi, (ws, we, t) in enumerate(g):
            br = any(t.startswith(b) for b in (client.get("name", "@@"), "WhatsApp")) or t.strip(",.!?") == "AI"
            sp.append(f'<span id="cw{gi}_{wi}" class="w{" brand" if br else ""}">{E(t.replace("…","").rstrip(","))}</span>')
            if not br:
                a(f'tl.set("#cw{gi}_{wi}",{{color:"#ffe34d",scale:1.08}},{ws:.3f});tl.set("#cw{gi}_{wi}",{{color:"#ffffff",scale:1}},{max(we,ws+.12):.3f});')
        caps.append(f'<div id="cg{gi}" class="capg">{" ".join(sp)}</div>')
        a(f'tl.fromTo("#cg{gi}",{{opacity:0,y:22,scale:.9}},{{opacity:1,y:0,scale:1,duration:.16,ease:"back.out(2.2)"}},{g0:.3f});tl.to("#cg{gi}",{{opacity:0,duration:.08}},{g1-.08:.3f});tl.set("#cg{gi}",{{opacity:0}},{g1:.3f});')
    acc = client.get("color1") or "#16a34a"; acc2 = client.get("color2") or acc; dark = client.get("color3") or "#0b1840"
    r, g, b = C.hexrgb(acc2)
    rep_ = {"FONTS": C.fonts_css(), "F": f"{font},ZPop,sans-serif", "TOTAL": str(total), "TALK": str(talk),
            "ACC": acc, "ACC2": acc2, "DARK": dark, "GLOW": f"{r},{g},{b}", "CAPS": "\n".join(caps), "JS": "\n".join(J),
            "NAME": E(client.get("name", "")), "PHONE": E(client.get("phone", "")), "WEB": E(client.get("website", "")),
            "MAIL": E(client.get("email", "")), "DESC": E(s.get("profile_desc", "")),
            "LOGO": '<img src="assets/logo.png">' if logo else f'<b style="font:900 60px ZPop;color:{acc}">{E(client.get("name",""))}</b>',
            "LOGOBIG": '<img src="assets/logo.png">' if logo else f'<b style="font:900 120px ZPop;color:{acc}">{E(client.get("name",""))}</b>',
            "GRID": "".join(f"<div>{E(t)}</div>" for t in (s.get("profile_grid", []) + ["", "", "", ""])[:4]),
            "NOTES": "".join(f'<div id="nt{i}" class="note glass"><div class="nic red">{C.icon(x.get("pain_icon","phone"))}</div><div><b>{E(x.get("pain_title",""))}</b><small>{E(x.get("pain_sub",""))}</small></div></div>' for i in range(3)),
            "PAINICON": C.icon(x.get("pain_icon", "phone")),
            "CHIPS": "".join(f'<div id="ch{i}" class="side glass s{i}"><div class="nic acc">{C.icon(c.get("icon","bolt"), text=c.get("text",""))}</div><b>{E(c.get("text",""))}</b></div>' for i, c in enumerate(x["chips"])),
            "CARDS": "".join(f'<div id="cd{i}" class="svc glass c{i}"><div class="sic">{C.icon(c.get("icon","star"), text=c.get("title","")+" "+c.get("sub",""))}</div><b>{E(c.get("title",""))}</b><small>{E(c.get("sub",""))}</small></div>' for i, c in enumerate(x["cards"])),
            "INSERT": ins_html, "STORYCSS": scoped_story_css("#ins0"),
            "I_X": C.icon("x"), "I_CHAT": C.icon("whatsapp"), "I_PHONE": C.icon("phone"), "I_BOLT": C.icon("bolt"),
            "I_GLOBE": C.icon("globe"), "I_MAIL": C.icon("mail")}
    for key in ("hook1", "hook2", "ring", "missed", "lost", "cust", "bot", "badge", "live", "cta", "slogan", "demo"):
        rep_[key.upper() + "_T"] = E(str(x.get(key, "")))
    page = INF_TEMPLATE
    for kk, v in rep_.items():
        page = page.replace("%%" + kk + "%%", v)
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(page)
    return hf, total, talk, sfx

def scoped_story_css(scope):
    css = ST.STORY_TEMPLATE
    css = css[css.index("/* clock */"):css.index("/* captions */")]
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out = []
    for rule in css.split("}"):
        if "{" not in rule:
            continue
        sel, body = rule.split("{", 1)
        sels = ",".join(f"{scope} {x.strip()}" for x in sel.split(",") if x.strip())
        out.append(sels + "{" + body + "}")
    return "\n".join(out)

def thumb(pdir, client, s, L):
    x = s["langs"][L]; font = C.LANGS[L][3]; acc = client.get("color1") or "#16a34a"
    fr = os.path.join(pdir, f"thumbframe_{L}.png"); f2 = os.path.join(pdir, "clips", f"{L}2.mp4")
    C.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0, C.duration(f2) - .6):.2f}", "-i", f2, "-frames:v", "1",
           "-vf", "scale=1080:1920:flags=lanczos,unsharp=5:5:0.5", fr])
    a = C.ASSETS.replace("\\", "/")
    logo = f'<img src="{C.furl(client["logo_path"])}">' if client.get("logo_path") else f'<b style="font:900 50px ZPop;color:{acc}">{E(client.get("name",""))}</b>'
    c0 = x["chips"][0] if x["chips"] else {"icon": "bolt", "text": ""}
    page = f"""<!doctype html><html><head><meta charset="utf-8"><style>{C.fonts_css(C.furl(C.ASSETS) + "/fonts")}
*{{margin:0;padding:0;box-sizing:border-box}}body{{width:1080px;height:1920px;overflow:hidden;position:relative;font-family:{font},ZPop}}
.bg{{position:absolute;inset:0;background:url('{C.furl(fr)}') center/cover}}
.sh{{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.35) 0,rgba(0,0,0,0) 22%,rgba(0,0,0,0) 52%,rgba(4,12,34,.85) 72%,rgba(4,12,34,.96) 100%)}}
.lg{{position:absolute;left:40px;top:300px;background:#fff;border-radius:24px;padding:12px 20px}}.lg img{{height:78px;display:block}}
.ch{{position:absolute;left:34px;top:760px;display:flex;gap:14px;align-items:center;padding:16px 22px;font:800 34px {font},ZPop;color:#fff;
background:linear-gradient(155deg,rgba(16,34,78,.9),rgba(6,14,36,.82));border:3px solid {acc};border-radius:28px;box-shadow:0 0 40px {acc}99}}
.ch svg{{width:44px;height:44px;color:{acc}}}
.t{{position:absolute;left:0;right:0;top:1190px;text-align:center}}.l1{{font:800 92px {font},ZPop;color:#fff;line-height:1.2;text-shadow:0 6px 0 rgba(0,0,0,.5)}}
.l2{{display:inline-block;margin-top:6px;font:800 118px {font},ZPop;color:#ffe600;line-height:1.15;-webkit-text-stroke:3px #1a1200;text-shadow:0 8px 0 #7a3b00}}
.p{{display:inline-flex;margin-top:24px;font:800 46px {font},ZPop;color:#fff;padding:12px 36px 18px;border-radius:60px;background:linear-gradient(100deg,#ff2d2d,#ff6a2b);border:4px solid #fff}}
</style></head><body><div class="bg"></div><div class="sh"></div><div class="lg">{logo}</div>
<div class="ch">{C.icon(c0.get("icon","bolt"), text=c0.get("text",""))}{E(c0.get("text",""))}</div>
<div class="t"><div class="l1">{E(x.get("thumb1",""))}</div><div class="l2">{E(x.get("thumb2",""))}</div><br><div class="p">{E(x.get("badge",""))}</div></div></body></html>"""
    hp = os.path.join(pdir, f"thumb_{L}.html"); open(hp, "w", encoding="utf-8").write(page)
    out = os.path.join(pdir, f"{L}_THUMBNAIL.png"); C.chrome_shot(hp, out)
    return out

INF_TEMPLATE = r"""<!doctype html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=1080, height=1920">
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>%%FONTS%%
:root{--acc:%%ACC%%;--acc2:%%ACC2%%;--dark:%%DARK%%;--g:%%GLOW%%;--f:%%F%%}
*{margin:0;padding:0;box-sizing:border-box}html,body{width:1080px;height:1920px;overflow:hidden;background:#000}
#root{position:relative;width:100%;height:100%;overflow:hidden;font-family:var(--f);color:#fff}
#vwrap{position:absolute;inset:0;transform-origin:50% 38%}#base{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover}
#flash{position:absolute;inset:0;background:#fff;opacity:0}.stage{position:absolute;inset:0;perspective:1500px}
.glass{background:linear-gradient(155deg,rgba(16,26,60,.86),rgba(6,12,32,.78));border:2.5px solid rgba(var(--g),.95);border-radius:26px;
 box-shadow:0 0 34px rgba(var(--g),.45),0 18px 50px rgba(0,0,0,.45),inset 0 0 24px rgba(var(--g),.16);backdrop-filter:blur(14px)}
#chip{position:absolute;left:34px;top:178px;background:rgba(255,255,255,.96);border-radius:22px;padding:10px 18px;box-shadow:0 10px 30px rgba(0,0,0,.35)}#chip img{height:62px;display:block}
#hook{position:absolute;left:0;right:0;top:770px;text-align:center}
#hook1{font-size:84px;font-weight:800;line-height:1.15;text-shadow:0 6px 24px rgba(0,0,0,.85),0 0 2px #000}
#hook2{display:inline-block;margin-top:14px;font-size:76px;font-weight:800;padding:6px 34px 14px;background:linear-gradient(100deg,#ff2d2d,#ff6a2b);border-radius:16px;box-shadow:0 12px 34px rgba(255,40,40,.45)}
#notes{position:absolute;left:30px;top:760px;width:350px}.note{display:flex;gap:16px;align-items:center;padding:18px;margin-bottom:22px;transform-origin:0 50%}
.note b{display:block;font-size:32px;font-weight:800;line-height:1.15}.note small{display:block;font-size:25px;font-weight:600;opacity:.8;margin-top:4px}
.nic{flex:0 0 62px;height:62px;border-radius:50%;display:grid;place-items:center;color:#fff}.nic svg{width:34px;height:34px}.red{background:#ff3b3b}.acc{background:var(--acc)}
#ring{position:absolute;left:715px;top:760px;width:330px;height:390px;transform-origin:100% 50%}
#ringcard{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:22px}
#ringwrap{position:relative;width:140px;height:140px;display:grid;place-items:center}.pulse{position:absolute;inset:0;border-radius:50%;border:4px solid var(--acc2)}
#ringbadge{position:relative;width:120px;height:120px;border-radius:50%;background:var(--acc);display:grid;place-items:center}#ringicon{width:62px;height:62px;color:#fff}
#ringtxt,#misstxt{font-size:34px;font-weight:800;text-align:center;padding:0 14px}#misstxt{position:absolute;bottom:64px;left:0;right:0;color:#ff6b6b;opacity:0}
#lost{position:absolute;left:0;right:0;top:1030px;text-align:center}#lost span{display:inline-flex;gap:14px;align-items:center;font-size:62px;font-weight:800;background:#e01b1b;padding:6px 34px 12px;border-radius:14px;border:5px solid #fff;box-shadow:0 14px 40px rgba(0,0,0,.5)}#lost svg{width:52px;height:52px}
#insw{position:absolute;left:700px;top:600px;width:350px;height:622px;border-radius:30px;overflow:hidden;transform-origin:100% 50%;
 border:3px solid rgba(var(--g),.95);box-shadow:0 0 40px rgba(var(--g),.5),0 18px 50px rgba(0,0,0,.5);opacity:0}
#insw.night{background:radial-gradient(circle at 50% 35%,#1b2560,#0b1236 60%,#070b24)}#insw.day{background:radial-gradient(circle at 50% 35%,#fffaf0,#f3ead8 60%,#eadfc8)}
#ins0{position:absolute;left:0;top:0;width:1080px;height:1920px;transform:scale(.324);transform-origin:0 0;color:#1d2142;--f:%%F%%}#ins0.night{color:#fff}
%%STORYCSS%%
#ins0 .sleeper{top:600px;left:40px;width:1000px}#ins0 .moonbox{top:260px}#ins0 .nstand{top:740px}#ins0 .zz{top:560px}#ins0 .nm{top:990px;font-size:64px}
#ins0 .counter{top:380px}#ins0 .ringw{top:660px}#ins0 .blab{top:1240px;font-size:52px}
#beam{position:absolute;left:390px;top:960px;width:300px;height:300px;transform-origin:50% 100%;background:radial-gradient(ellipse at 50% 100%,rgba(var(--g),.55),rgba(var(--g),0) 70%);clip-path:polygon(44% 100%,56% 100%,100% 0,0 0);filter:blur(3px)}
#holo{position:absolute;left:372px;top:730px;width:336px;height:430px;transform-origin:50% 100%;overflow:hidden;border-radius:34px}
#holo .hd{display:flex;align-items:center;gap:12px;padding:16px;background:rgba(var(--g),.22);border-bottom:1.5px solid rgba(var(--g),.6)}
#holo .av{width:54px;height:54px;border-radius:50%;background:#fff;display:grid;place-items:center;overflow:hidden}#holo .av img{width:50px}
#holo .hd b{font:700 23px ZPop;display:block}#holo .hd small{font:500 18px ZPop;color:#d7ff3a}
#holo .body{padding:16px 14px;display:flex;flex-direction:column;gap:14px}.msg{max-width:88%;padding:12px 16px;border-radius:20px;font-size:23px;font-weight:700;line-height:1.3}
#m1{align-self:flex-end;background:rgba(255,255,255,.95);color:#0b1840;border-bottom-right-radius:6px}#m2{align-self:flex-start;background:var(--acc);color:#fff;border-bottom-left-radius:6px}
#typing{align-self:flex-start;background:rgba(255,255,255,.18);padding:14px 18px;border-radius:20px;display:flex;gap:7px}#typing i{width:11px;height:11px;border-radius:50%;background:#fff;display:block}
#rt{align-self:flex-start;display:flex;gap:8px;align-items:center;font:800 21px ZPop;color:#0b1840;background:#d7ff3a;padding:7px 14px;border-radius:30px}#rt svg{width:22px;height:22px}
#scan{position:absolute;left:0;right:0;top:0;height:90px;background:linear-gradient(180deg,rgba(255,255,255,0),rgba(var(--g),.35),rgba(255,255,255,0))}
#holo:after{content:"";position:absolute;inset:0;background:repeating-linear-gradient(0deg,rgba(255,255,255,.05) 0 2px,transparent 2px 5px)}
.side{position:absolute;display:flex;gap:14px;align-items:center;padding:16px 20px;width:330px}.side b{font-size:29px;font-weight:800;line-height:1.2}
.s0{left:30px;top:770px;transform-origin:0 50%}.s1{left:720px;top:800px;transform-origin:100% 50%}.s2{left:30px;top:1010px;transform-origin:0 50%}.s3{left:720px;top:1040px;transform-origin:100% 50%}
.svc{position:absolute;width:320px;padding:24px 20px;text-align:center}.c0{left:30px;top:480px;transform-origin:0 50%}.c1{left:730px;top:480px;transform-origin:100% 50%}
.c2{left:30px;top:800px;transform-origin:0 50%}.c3{left:730px;top:830px;transform-origin:100% 50%}
.sic{width:110px;height:110px;margin:0 auto 14px;border-radius:30px;display:grid;place-items:center;background:linear-gradient(135deg,var(--acc),var(--acc2));box-shadow:0 0 30px rgba(var(--g),.6)}
.sic svg{width:64px;height:64px;color:#fff}.svc b{display:block;font-size:34px;font-weight:800;line-height:1.2}.svc small{display:block;font-size:24px;font-weight:600;opacity:.8;margin-top:6px}
#badge{position:absolute;left:0;right:0;top:1040px;text-align:center}#badge .in{position:relative;display:inline-block;overflow:hidden;font-size:72px;font-weight:800;color:#13213f;background:linear-gradient(100deg,#ffe600,#d7ff3a);padding:8px 40px 16px;border-radius:18px;border:5px solid #fff;box-shadow:0 16px 44px rgba(0,0,0,.5)}
#badgeglint,#ctaglint,#endsweep{position:absolute;top:-20%;bottom:-20%;width:30%;background:linear-gradient(90deg,transparent,rgba(255,255,255,.85),transparent);transform:skewX(-20deg)}
#live{position:absolute;left:0;right:0;top:948px;text-align:center;white-space:nowrap}#live span{display:inline-flex;align-items:center;gap:10px;font-size:34px;font-weight:800;background:rgba(11,24,64,.88);padding:6px 24px 10px;border-radius:40px;border:2px solid rgba(var(--g),.9)}#live svg{width:30px;height:30px}
#cta{position:absolute;left:0;right:0;top:1015px;text-align:center}
#ctabtn{position:relative;display:inline-flex;align-items:center;gap:20px;overflow:hidden;background:linear-gradient(135deg,#2be06a,#119b45);padding:20px 40px;border-radius:70px;border:4px solid #fff;box-shadow:0 0 50px rgba(43,224,106,.7),0 16px 40px rgba(0,0,0,.45)}
#ctabtn svg{width:76px;height:76px;color:#fff}#ctabtn b{display:block;font-size:40px;font-weight:800;text-align:left;line-height:1.2}#ctabtn small{display:block;font:800 50px ZPop;letter-spacing:1px}
#prof{position:absolute;left:30px;top:420px;width:350px;padding:22px 20px;transform-origin:0 50%}#prof .top{display:flex;flex-direction:column;align-items:center;gap:10px;text-align:center}
#prof .pav{width:120px;height:120px;border-radius:50%;background:#fff;display:grid;place-items:center;box-shadow:0 0 0 5px var(--acc);overflow:hidden}#prof .pav img{width:110px}
#prof h3{font:800 34px ZPop}#prof .ver{font:600 19px ZPop;color:#d7ff3a}#prof .desc{font:600 21px ZPop;opacity:.85;line-height:1.35}
#prof .btns{display:flex;gap:10px;margin:16px 0}#prof .btns span{flex:1;display:flex;gap:8px;justify-content:center;align-items:center;font:700 20px ZPop;padding:10px;border-radius:14px;background:rgba(255,255,255,.12)}
#prof .btns span:first-child{background:var(--acc)}#prof .btns svg{width:24px;height:24px}
#prof .grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}#prof .grid div{font:700 18px ZPop;padding:14px 10px;border-radius:14px;background:rgba(255,255,255,.1);text-align:center;border:1px solid rgba(var(--g),.35)}
#caps{position:absolute;left:0;right:0;top:1186px;height:120px}.capg{position:absolute;left:0;right:0;top:0;text-align:center;opacity:0;white-space:nowrap;font-size:66px;font-weight:800;line-height:1.25}
.capg .w{display:inline-block;margin:0 .1em;color:#fff;-webkit-text-stroke:2px rgba(0,0,0,.55);text-shadow:0 5px 0 rgba(0,0,0,.55),0 8px 26px rgba(0,0,0,.6)}.capg .brand{color:#3dff7c}
#endbg{position:absolute;inset:0;opacity:0;background:radial-gradient(circle at 50% 36%,#fff 0,#f5f8ff 45%,#dde6ff 100%);overflow:hidden}
#endglow{position:absolute;left:-30%;top:-10%;width:160%;height:80%;background:conic-gradient(from 0deg,rgba(var(--g),0),rgba(var(--g),.28),rgba(215,255,58,.2),rgba(var(--g),0) 60%);filter:blur(60px)}
#endlogo{position:absolute;left:90px;right:90px;top:420px;text-align:center;overflow:hidden}#endlogo img{max-width:900px;max-height:330px}
#endslogan{position:absolute;left:90px;right:90px;top:780px;text-align:center;font-size:52px;font-weight:800;color:var(--dark);line-height:1.3}
#endrows{position:absolute;left:0;right:0;top:930px;display:flex;flex-direction:column;align-items:center;gap:18px}
.er{display:flex;align-items:center;gap:16px;font:700 40px ZPop;color:var(--dark)}.er .ic{width:64px;height:64px;border-radius:50%;display:grid;place-items:center;color:#fff;background:var(--dark)}
.er .ic svg{width:36px;height:36px}.er:first-child .ic{background:#25c75b}.er:first-child{font-size:54px;font-weight:800}
#enddemo{position:absolute;left:0;right:0;top:1200px;text-align:center}#enddemo span{display:inline-block;font-size:40px;font-weight:800;color:#fff;background:linear-gradient(100deg,#ff2d2d,#ff6a2b);padding:10px 34px 16px;border-radius:50px}
</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="%%TOTAL%%" data-width="1080" data-height="1920">
<div id="vwrap"><video id="base" class="clip" data-start="0" data-duration="%%TALK%%" data-track-index="0" muted playsinline src="assets/base.mp4"></video></div>
<div id="flash"></div>
<div class="stage" data-layout-allow-overlap data-layout-allow-overflow>
<div id="chip">%%LOGO%%</div>
<div id="hook"><div id="hook1">%%HOOK1_T%%</div><div id="hook2">%%HOOK2_T%%</div></div>
<div id="notes">%%NOTES%%</div>
<div id="ring"><div id="ringcard" class="glass"><div id="ringwrap"><div id="pulse0" class="pulse"></div><div id="pulse1" class="pulse"></div><div id="pulse2" class="pulse"></div>
<div id="ringbadge"><div id="ringicon">%%PAINICON%%</div></div></div><div id="ringtxt">%%RING_T%%</div><div id="misstxt">%%MISSED_T%%</div></div></div>
%%INSERT%%
<div id="lost"><span>%%I_X%% %%LOST_T%%</span></div>
<div id="beam"></div>
<div id="holo" class="glass"><div class="hd"><div class="av">%%LOGO%%</div><div><b>%%NAME%%</b><small>● online</small></div></div>
<div class="body"><div id="m1" class="msg">%%CUST_T%%</div><div id="typing"><i id="td0"></i><i id="td1"></i><i id="td2"></i></div><div id="m2" class="msg">%%BOT_T%%</div><div id="rt">%%I_BOLT%% 3 sec</div></div><div id="scan"></div></div>
%%CHIPS%%
%%CARDS%%
<div id="badge"><div class="in">%%BADGE_T%%<div id="badgeglint"></div></div></div>
<div id="live"><span>%%I_BOLT%% %%LIVE_T%%</span></div>
<div id="prof" class="glass"><div class="top"><div class="pav">%%LOGO%%</div><h3>%%NAME%%</h3><div class="ver">✓ Business Account</div><div class="desc">%%DESC%%</div></div>
<div class="btns"><span>%%I_CHAT%% Message</span><span>%%I_PHONE%% Call</span></div><div class="grid">%%GRID%%</div></div>
<div id="cta"><div id="ctabtn">%%I_CHAT%%<div><b>%%CTA_T%%</b><small>%%PHONE%%</small></div><div id="ctaglint"></div></div></div>
<div id="caps">%%CAPS%%</div>
</div>
<div id="endbg"><div id="endglow"></div><div id="endlogo">%%LOGOBIG%%<div id="endsweep"></div></div><div id="endslogan">%%SLOGAN_T%%</div>
<div id="endrows"><div id="er0" class="er"><div class="ic">%%I_CHAT%%</div>%%PHONE%%</div><div id="er1" class="er"><div class="ic">%%I_GLOBE%%</div>%%WEB%%</div><div id="er2" class="er"><div class="ic">%%I_MAIL%%</div>%%MAIL%%</div></div>
<div id="enddemo"><span>%%DEMO_T%%</span></div></div>
</div>
<script>
const tl = gsap.timeline({ paused: true });
%%JS%%
window.__timelines["main"] = tl;
tl.seek(0);
</script></body></html>"""
