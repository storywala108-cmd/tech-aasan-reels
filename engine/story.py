"""Story Explainer mode: AI writes a two-character business story -> Gemini voice -> animated 2D scenes
(our own illustration library) -> captions, music, SFX -> 1080x1920 reel + thumbnail."""
import html, json, os, random, shutil
from . import common as C

E = html.escape

SCENE_DOC = """Scene types you may use (pick the ones that tell the story best, 8-12 scenes total):
- {"type":"clock","mood":"night|day","time":"2:00 AM","label":"short time phrase"}
- {"type":"chat","mood":"night|day","header":"business name shown in chat","messages":[{"from":"customer|business","text":"..."}],"fast":true|false,"stamp":"optional short red stamp like 'Customer gone' or ''"}
- {"type":"sleep","mood":"night","name":"character name"}  (the character asleep in bed, phone silent on the side table)
- {"type":"busy","mood":"day","name":"character name","label":"short: e.g. 'busy with customers'"}  (shopkeeper busy at the counter serving people while the phone keeps ringing, unanswered)
- {"type":"question","mood":"night|day","text":"a short big question"}
- {"type":"reveal","mood":"day","title":"2-3 word reveal e.g. 'AI did it!'"}
- {"type":"channels","mood":"day","title":"product name","subtitle":"one line","items":["3-4 very short channel/feature labels"],"badge":"24x7 or similar"}
- {"type":"checklist","mood":"day","title":"short title","items":["3-4 short benefit lines"]}
- {"type":"table","mood":"day","title":"e.g. Your system (CRM)","columns":["3 short headers"],"rows":[["3 cells"],["3 cells"],["3 cells"]]}
- {"type":"compare","mood":"day","left":{"name":"old-way character","label":"e.g. Sleeping"},"right":{"name":"new-way character","label":"e.g. Awake"},"footer":"punch line"}
- {"type":"stat","mood":"day","value":"big number like '5 sec' or '3x'","label":"what it means"}
- {"type":"cta","mood":"day","question":"engaging question to comment on","options":["4 short business categories"],"footer":"short line"}
Every scene ALSO has: "tag" (2-4 word chapter label, UPPERCASE if Latin script) and "narration" (what the narrator says during this scene, 1-3 short sentences)."""

def write_script(client, brief, lang, seconds, log, topic="", example=""):
    name, native = C.LANGS[lang][0], C.LANGS[lang][1]
    words = int(seconds * (2.3 if lang in ("hi", "mr", "bho", "mwr", "gu", "pa", "bn", "or") else 2.5 if lang == "en" else 2.0))
    prompt = f"""You are a top Indian social-media ad storyteller. Write an ORIGINAL short story-style explainer reel script
for this business. Language of ALL narration and on-screen texts: {name} ({native}), written in its own native script
(Hindi, Marathi, Bhojpuri and Marwari in Devanagari). Write the way shop owners really TALK in that language, not
bookish/formal text (Bhojpuri e.g. "का हाल बा", "हमनी के"; Marwari = natural spoken Marwari of Rajasthan, e.g. "थारो",
"म्हारो", "कांई", "सा"). Brand/product names (WhatsApp, AI, website…) may stay in Latin script.

Business: {client.get('name')}
What they offer: {client.get('about','')}
Services/products: {', '.join(client.get('services', []))}
Contact: phone {client.get('phone','')}, website {client.get('website','')}
This video's focus / offer: {brief}
THE AD IS ABOUT this service: {topic or "the business's main service"}  (if several services are listed, show them together as one package - e.g. the new-way
character got all of them and each one solves a part of the problem).
THE WHOLE REEL IS FOR ONE KIND OF BUSINESS: {example or "an everyday Indian shop"} - both characters run exactly
this kind of business, and every chat message, problem, label, item and CTA option is a real everyday moment of THIS
business (e.g. bakery: birthday-cake order at night; granite/marble: a builder asking rates and photos; kirana: home
delivery list on WhatsApp; hardware: a mistry asking if an item is in stock; salon: booking a bridal slot).
PERSUASION (most important - the owner must feel "this is my problem, I need this"):
- Scene 1 is the HOOK, spoken in the first 2 seconds: call this business owner directly by their business
  (e.g. "बेकरी वाले भाई, ये आपके लिए है…") or hit their exact pain as a sharp question.
- Show the real loss of the old way concretely (the order went to the shop next door, the customer never came back)
  and the relief/pride of the new way. Emotion first, features second, all benefits in the owner's words.
- No invented statistics, prices, client names or guarantees.

Storytelling formula (do NOT copy any existing video): open on a relatable moment with a clock/time hook, two
characters with ordinary Indian names (one does it the old way and loses the customer, one uses this business's
solution and wins), a surprise reveal of the solution, a quick clear explanation of what it does (benefits, not
jargon), a comparison punch line ("same business, same effort, only difference…"), and end with an engagement CTA
(ask viewers to comment their business category / DM). Natural spoken {name}, short punchy sentences, warm and a
little playful, no AI clichés, no false claims, no prices unless given above.
Total narration about {words} words (~{seconds} seconds).
HARD RULES:
1. EVERY on-screen text value (tag, label, header, chat messages, items, titles, subtitle, footer, options, thumb,
   names) is written in {name} using its native script. Only brand names, "AI", "WhatsApp", URLs and numbers may stay
   in Latin script. For English everything is English.
2. Each scene's narration describes what is on screen at that moment and is long enough to show it: a chat scene needs
   at least 8 spoken words per message (narrate the messages), checklist/channels/table/cta need about 6 spoken words per
   item, every other scene at least 8 words.
4. NARRATION STYLE = a gripping storyteller telling a story to a friend, so the audience connects emotionally:
   short sentences; "..." where the narrator should pause for suspense; rhetorical questions ("पर विक्रम भाई?",
   "लेकिन तब तक?"); dialogue of characters in quotes; emotional turns (worry, regret, surprise, relief, pride);
   build suspense before the reveal; talk directly to the viewer now and then ("सोचिए…", "आप भी…"). No flat
   announcer or ad-voice sentences, no lists read out in one breath.
5. The call to action never says "DM": it asks viewers to comment their business category and to WhatsApp on the
   number shown on screen (e.g. "स्क्रीन पर दिख रहे इस नंबर पर अभी WhatsApp करें"); the cta footer is
   "WhatsApp: <phone>".
3. Tell it like an animated story with the characters ON SCREEN: use the sleep scene (character asleep while the customer
   messages at night) and/or the busy scene (character too busy to pick up) for the old-way character, show his lost
   customer (a chat scene where the reply comes late, with a stamp), and before the reveal ask "then who replied?" with a
   question scene (the new-way character may also be shown asleep/busy - yet the reply went out instantly).

{SCENE_DOC}

Return JSON: {{"title":"short video title","thumb":{{"line1":"2-4 words","line2":"2-4 words, the punch"}},
"end_slogan":"the business's promise in 4-7 words, in this language","cta_button":"2-4 words, e.g. 'WhatsApp now', in this language",
"names":{{"old":"...","new":"..."}},"post_caption":"social caption 1-2 lines","hashtags":["8 relevant hashtags"],
"scenes":[...]}}"""
    s = clean_script(C.gemini_json(prompt, log))
    if not any(x["type"] in ("sleep", "busy") for x in s["scenes"]):
        log("Story had no character scene — asking AI to add one…")
        s = clean_script(C.gemini_json(prompt + " IMPORTANT: your last answer had no sleep/busy character scene. Include at least one.", log))
    if lang != "en" and latin_share(s) > .35:
        log("Some screen texts came back in English — converting them to " + name + "…")
        s = translate_script(s, lang, log)
    return s

def latin_share(s):
    """share of on-screen text fields (not narration) written only in Latin letters"""
    vals = []
    def walk(o, key=""):
        if isinstance(o, dict):
            for k, v in o.items():
                if k not in ("type", "mood", "time", "narration", "from", "fast", "hashtags", "post_caption", "title"):
                    walk(v, k)
        elif isinstance(o, list):
            for v in o: walk(v, key)
        elif isinstance(o, str) and o.strip():
            vals.append(o)
    walk(s.get("scenes", [])); walk(s.get("thumb", {}))
    if not vals: return 0
    lat = sum(1 for v in vals if all(ord(ch) < 0x250 for ch in v))
    return lat / len(vals)

def translate_script(script, lang, log):
    name = C.LANGS[lang][0]
    prompt = f"""Translate every human-readable text value of this video script JSON into natural spoken {name}
(native script; for Hindi Devanagari, for Kannada Kannada script; brand names like WhatsApp/AI stay Latin).
Keep keys, structure, scene types, moods, times, numbers exactly. Adapt idioms naturally. Return only the JSON.
{json.dumps(script, ensure_ascii=False)}"""
    return clean_script(C.gemini_json(prompt, log, temperature=0.4))

def clean_script(s):
    ok = {"clock", "chat", "sleep", "busy", "question", "reveal", "channels", "checklist", "table", "compare", "stat", "cta"}
    sc = [x for x in s.get("scenes", []) if isinstance(x, dict) and x.get("type") in ok and str(x.get("narration", "")).strip()]
    if len(sc) < 4:
        raise RuntimeError("AI returned too few usable scenes; try again")
    for x in sc:
        x.setdefault("mood", "day"); x.setdefault("tag", "")
        if x["type"] == "chat":
            x["messages"] = [m for m in x.get("messages", []) if isinstance(m, dict) and m.get("text")][:5] or [{"from": "customer", "text": "Hi!"}]
    s["scenes"] = sc
    s.setdefault("thumb", {"line1": s.get("title", ""), "line2": ""})
    return s

class CrackleError(RuntimeError):
    pass

# ---------------- voice + timing ----------------
def make_voice(pdir, lang, script, voice, log, align_only=False):
    text = "\n".join(x["narration"].strip() for x in script["scenes"])
    wav = os.path.join(pdir, f"voice_{lang}.wav")
    if not align_only:
        m = C.gemini_tts(text, wav, voice, log)
        C.jsave(os.path.join(pdir, f"voice_{lang}.model.json"), {"model": m})
    log("Timing every word (Whisper)…")
    flat_text = text.replace("\n", " ")
    ww = C.transcribe_words(wav, C.LANGS[lang][2])[0] if C.LANGS[lang][2] else []
    if ww and C.alignment_ok(ww, flat_text, wav):
        allw = C.map_script_words(flat_text, ww, 0, C.duration(wav))
    else:
        log("Whisper missed part of the speech — timing the words from the voice itself instead")
        allw = C.energy_align(flat_text, wav)
    # split back into scenes by word count
    idx, out = 0, []
    for x in script["scenes"]:
        n = len([w for w in x["narration"].replace("...", "… ").split() if w.strip("…")])
        out.append(allw[idx: idx + n]); idx += n
    C.jsave(os.path.join(pdir, f"timing_{lang}.json"), {"words": out, "dur": C.duration(wav)})
    return out

def min_scene_len(x):
    t = x["type"]
    if t == "chat":
        return 1.0 + 1.5 * len(x.get("messages", [])) + (1.0 if x.get("stamp") else 0)
    if t in ("checklist", "channels", "cta"):
        return 1.2 + 1.0 * len(x.get("items", x.get("options", [])))
    if t == "table":
        return 1.2 + 0.9 * len(x.get("rows", []))
    return 2.2

def padded_voice(pdir, lang, script, timing, log):
    """If a scene's narration is too short for its animation, insert silence after it (voice + word times shift)."""
    words, vdur = timing["words"], timing["dur"]
    n = len(script["scenes"]); starts = [ws[0][0] if ws else 0 for ws in words]
    ends = starts[1:] + [vdur]; inserts = []
    for i, x in enumerate(script["scenes"]):
        need = min_scene_len(x) - (ends[i] - (0 if i == 0 else starts[i]))
        if need > 0.15 and i < n - 1:
            inserts.append((ends[i] - 0.05, round(need, 2)))
    raw = os.path.join(pdir, f"voice_{lang}.wav"); out = os.path.join(pdir, f"voice_{lang}_paced.wav")
    # Gemini TTS leaves a short loud noise burst (~0.15 s) AFTER a small silence following the last word; it is loud
    # enough to look like speech, so: drop trailing short regions that come after a gap, and cut right after real speech.
    regs = C.speech_frames(raw)   # mute ONLY real silence measured in the audio, never "between Whisper words"
    bursts = []
    while len(regs) > 1 and regs[-1][1] - regs[-1][0] < 0.35 and regs[-1][0] - regs[-2][1] >= 0.1:
        bursts.append(regs.pop())
    iso = [r for i, r in enumerate(regs) if 0 < i < len(regs) - 1 and r[1] - r[0] < 0.1
           and r[0] - regs[i - 1][1] > .25 and regs[i + 1][0] - r[1] > .25]
    regs = [r for r in regs if r not in iso]
    if bursts or iso:
        log(f"Removed TTS noise bursts at {[round(b[0], 2) for b in bursts + iso]} s")
    last = regs[-1][1] if regs else max((ws[-1][1] for ws in words if ws), default=vdur)
    src = os.path.join(pdir, f"voice_{lang}_clean.wav")
    flat = [w for ws in words for w in ws]
    gaps = [(r0[1] + .05, r1[0] - .05) for r0, r1 in zip(regs, regs[1:]) if r1[0] - r0[1] > .2]
    gaps += [(b[0] - .02, b[1] + .02) for b in iso]
    if regs:
        gaps.insert(0, (0, max(0, regs[0][0] - .05)))
    mute = "".join(f",volume=enable='between(t,{g0:.3f},{g1:.3f})':volume=0" for g0, g1 in gaps if g1 - g0 > .03)
    C.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af",
           f"atrim=0:{last + .12:.3f},afade=t=out:st={last:.3f}:d=0.12,"
           f"agate=threshold=0.012:ratio=4:attack=3:release=220:range=0.06{mute},{C.VOICE_POLISH},aresample=48000", "-ac", "1", src])
    # guard: cleaning must never silence real speech
    raw_sp = sum(b - a for a, b in C.speech_frames(raw) if a < last); cl_sp = sum(b - a for a, b in C.speech_frames(src, db=-45))
    if raw_sp and cl_sp < 0.92 * raw_sp:
        raise RuntimeError(f"Voice cleaning removed speech ({cl_sp:.1f}s of {raw_sp:.1f}s left) — stopped, nothing delivered")
    left = C.static_scan(src, flat); cr = C.crackle_count(src)
    if len(cr) > 2:   # auto-repair, step 1: stronger de-ess/declick + lower cutoff on the whole voice
        log(f"Crackle at {len(cr)} spots — repairing (step 1)…")
        tmp = src + ".r1.wav"
        C.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", "adeclick=w=55:o=75,deesser=i=0.8:m=0.6,lowpass=f=6800", tmp])
        os.replace(tmp, src); cr = C.crackle_count(src)
    if len(cr) > 2:   # step 2: kill the highs only inside each remaining crackle window
        log(f"Crackle at {len(cr)} spots — repairing those spots (step 2)…")
        spots = "".join(f",lowpass=f=3500:enable='between(t,{t - .03:.3f},{t + .08:.3f})'" for t in cr)
        tmp = src + ".r2.wav"
        C.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", "anull" + spots, tmp])
        os.replace(tmp, src); cr = C.crackle_count(src)
    log("Static check on voice: " + ("clean ✓" if len(left) < 3 and len(cr) <= 2 else f"hiss {len(left)} / crackle {len(cr)} spots at {(left + cr)[:6]}"))
    if len(cr) > 2:
        raise CrackleError(f"Voice still has crackle at {cr[:6]} s")
    vdur = C.duration(src)
    if not inserts:
        shutil.copy(src, out); return {"words": words, "dur": vdur}
    log(f"Giving {len(inserts)} short scene(s) a little more screen time…")
    parts, prev, fc = [], 0.0, []
    for k, (t, d) in enumerate(inserts):
        fc.append(f"[0:a]atrim={prev:.3f}:{t:.3f},asetpts=PTS-STARTPTS[a{k}];aevalsrc=0:d={d}:s=48000[z{k}]")
        parts += [f"[a{k}]", f"[z{k}]"]; prev = t
    fc.append(f"[0:a]atrim={prev:.3f},asetpts=PTS-STARTPTS[al]"); parts.append("[al]")
    fc.append("".join(parts) + f"concat=n={len(parts)}:v=0:a=1[o]")
    C.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex", ";".join(fc), "-map", "[o]", "-ar", "48000", "-ac", "1", out])
    def shift(t):
        return t + sum(d for (it, d) in inserts if t >= it)
    nw = [[[round(shift(a), 3), round(shift(b), 3), w] for a, b, w in ws] for ws in words]
    return {"words": nw, "dur": round(vdur + sum(d for _, d in inserts), 3)}

# ---------------- illustrations (our own designs) ----------------
def robot(cls="robot", acc="#5b5bf0"):
    return f'''<svg class="{cls}" viewBox="0 0 200 230"><line x1="100" y1="18" x2="100" y2="44" stroke="#2b2f55" stroke-width="6"/>
<circle class="rb-ant" cx="100" cy="14" r="11" fill="{acc}"/><rect x="34" y="44" width="132" height="104" rx="34" fill="#fff" stroke="#2b2f55" stroke-width="6"/>
<rect x="52" y="64" width="96" height="62" rx="24" fill="#1d2142"/><ellipse class="rb-eye" cx="80" cy="95" rx="11" ry="13" fill="#5ff2ff"/>
<ellipse class="rb-eye" cx="120" cy="95" rx="11" ry="13" fill="#5ff2ff"/><path d="M86 112q14 9 28 0" stroke="#5ff2ff" stroke-width="5" fill="none" stroke-linecap="round"/>
<rect x="58" y="154" width="84" height="62" rx="22" fill="#fff" stroke="#2b2f55" stroke-width="6"/><circle cx="100" cy="185" r="16" fill="{acc}"/>
<text x="100" y="191" text-anchor="middle" font-family="ZPop" font-weight="800" font-size="17" fill="#fff">AI</text>
<rect class="rb-arm" x="140" y="162" width="44" height="18" rx="9" fill="#fff" stroke="#2b2f55" stroke-width="5"/>
<rect x="16" y="162" width="44" height="18" rx="9" fill="#fff" stroke="#2b2f55" stroke-width="5"/></svg>'''

def sleeper(acc):
    return f'''<svg class="sleeper" viewBox="0 0 640 380"><rect x="20" y="120" width="40" height="220" rx="10" fill="#7a4a2a"/>
<rect x="40" y="220" width="560" height="70" rx="14" fill="#8c5631"/><rect x="560" y="200" width="40" height="140" rx="10" fill="#7a4a2a"/>
<rect x="60" y="196" width="160" height="50" rx="25" fill="#f4f1ff"/><circle cx="135" cy="185" r="44" fill="#f1c08d"/>
<path d="M92 176q10-46 64-40 26 6 30 30-30-14-58-8-20 4-36 18z" fill="#2a1b12"/><path d="M118 188q10 7 20 0" stroke="#5a3a26" stroke-width="5" fill="none" stroke-linecap="round"/>
<path d="M190 178q120-40 360 10v52H175z" fill="{acc}"/><path d="M190 178q120-40 360 10" stroke="#ffffff40" stroke-width="6" fill="none"/></svg>'''

def counter_scene(acc):
    """shopkeeper busy serving two customers; phone on the counter keeps ringing"""
    return f'''<svg class="counter" viewBox="0 0 900 760">
<rect x="40" y="40" width="820" height="300" rx="20" fill="#e9dcc4"/><rect x="80" y="80" width="200" height="40" rx="8" fill="#c9b48f"/>
<rect x="320" y="80" width="200" height="40" rx="8" fill="#c9b48f"/><rect x="560" y="80" width="260" height="40" rx="8" fill="#c9b48f"/>
<g class="keeper"><circle cx="450" cy="250" r="62" fill="#f1c08d"/><path d="M388 238q8-70 64-66 56 2 62 66-26-30-62-30-36 0-64 30z" fill="#2a1b12"/>
<circle cx="428" cy="255" r="6" fill="#2a1b12"/><circle cx="472" cy="255" r="6" fill="#2a1b12"/><path d="M432 280q18 12 36 0" stroke="#7a3f22" stroke-width="5" fill="none" stroke-linecap="round"/>
<path d="M360 470q0-150 90-150t90 150z" fill="{acc}"/><rect x="420" y="330" width="60" height="70" fill="#fff"/>
<path d="M370 390q-60 40-30 90" stroke="#f1c08d" stroke-width="26" fill="none" stroke-linecap="round"/><path d="M530 390q60 30 50 80" stroke="#f1c08d" stroke-width="26" fill="none" stroke-linecap="round"/></g>
<rect x="20" y="440" width="860" height="70" rx="12" fill="#8c5631"/><rect x="40" y="510" width="820" height="200" rx="10" fill="#7a4a2a"/>
<rect x="560" y="400" width="90" height="46" rx="8" fill="#ffcf33"/><rect x="250" y="404" width="70" height="42" rx="8" fill="#6ec6ff"/>
<g class="cphone" style="transform-origin:745px 420px"><rect x="712" y="372" width="66" height="96" rx="12" fill="#1d2142"/><rect x="720" y="384" width="50" height="66" rx="6" fill="#5ff2ff"/></g>
<circle cx="140" cy="640" r="56" fill="#3b2a20"/><path d="M60 760q0-110 80-110t80 110z" fill="#6b7cff"/>
<circle cx="260" cy="660" r="50" fill="#5a3a26"/><path d="M190 760q0-96 70-96t70 96z" fill="#ff8a5b"/></svg>'''

def shop(name, lit, acc):
    body = "#fff6e8" if lit else "#3a3f5c"; win = "#fffbe0" if lit else "#262a44"
    return f'''<svg class="shop" viewBox="0 0 360 420"><rect x="20" y="110" width="320" height="300" rx="10" fill="{body}"/>
<g>{"".join(f'<path d="M{20+i*40} 70h40v44a20 20 0 0 1-40 0z" fill="{acc if i%2==0 else "#ffffff"}"/>' for i in range(8))}</g>
<rect x="20" y="40" width="320" height="34" rx="8" fill="#2b2f55"/><text x="180" y="64" text-anchor="middle" font-family="ZPop" font-weight="800" font-size="20" fill="#fff">{E(name)}</text>
<rect x="60" y="170" width="240" height="190" rx="12" fill="{win}" stroke="#2b2f55" stroke-width="6"/></svg>'''

THEME = {
    "neon": dict(acc="#5b5bf0", acc2="#22c55e", night="#0b1236", day="#f6efe2", ink="#1d2142"),
}

# Tamil/Malayalam/Telugu… words are much wider than Hindi: smaller display text so nothing spills (Tamil failed 2026-12-12)
_LONG = (".rtitle{font-size:74px}.ctq{font-size:54px}.opt{font-size:31px}.ctf{font-size:34px}.ctitle b{font-size:62px}.ctitle small{font-size:32px}"
         ".bub{font-size:26px}.blab,.stamp{font-size:42px}.pill{font-size:32px}.bslogan{font-size:46px}")
_MID = ".rtitle{font-size:86px}.ctq{font-size:60px}.opt{font-size:34px}.bub{font-size:28px}"
LONG_SCRIPT_CSS = {"ta": _LONG, "ml": _LONG, "te": _MID, "kn": _MID, "or": _MID, "bn": _MID, "gu": _MID, "pa": _MID}

# ---------------- composition ----------------
def scene_markup(x, sid, s0, s1, acc, a, sfx):
    """HTML + timeline lines for one illustrated story scene (used full-screen in Story mode and as a
    floating 'story window' inside Influencer ads)."""
    d = s1 - s0; t = x["type"]; inner = ""

    def appear(sel, tt, frm="{opacity:0,y:40,scale:.9}", to="{opacity:1,y:0,scale:1,duration:.4,ease:'back.out(1.8)'}"):
        a(f'tl.fromTo("{sel}",{frm},{to},{tt:.3f});')

    if t == "clock":
        hh, mm = 2, 0
        try:
            hm = x.get("time", "2:00").split()[0].split(":"); hh, mm = int(hm[0]) % 12, int(hm[1][:2])
        except Exception:
            pass
        ticks = "".join(f'<line x1="150" y1="22" x2="150" y2="{40 if k % 3 == 0 else 32}" stroke="currentColor" stroke-width="{6 if k % 3 == 0 else 3}" transform="rotate({k*30} 150 150)"/>' for k in range(12))
        inner = f'''<div class="clk"><svg viewBox="0 0 300 300"><circle cx="150" cy="150" r="138" fill="none" stroke="currentColor" stroke-width="10"/>{ticks}
<line id="{sid}h" x1="150" y1="150" x2="150" y2="88" stroke="currentColor" stroke-width="12" stroke-linecap="round"/>
<line id="{sid}m" x1="150" y1="150" x2="150" y2="50" stroke="{acc}" stroke-width="8" stroke-linecap="round"/><circle cx="150" cy="150" r="10" fill="{acc}"/></svg>
<div class="clkt">{E(x.get("time",""))}</div><div class="clkl">{E(x.get("label",""))}</div></div>'''
        appear(f"#{sid} .clk", s0 + .05, "{opacity:0,scale:.6}", "{opacity:1,scale:1,duration:.5,ease:'back.out(1.7)'}")
        a(f'tl.fromTo("#{sid}h",{{rotation:0,svgOrigin:"150 150"}},{{rotation:{hh*30+mm*0.5},svgOrigin:"150 150",duration:.9,ease:"power3.out"}},{s0+.2:.3f});')
        a(f'tl.fromTo("#{sid}m",{{rotation:0,svgOrigin:"150 150"}},{{rotation:{360*2+mm*6},svgOrigin:"150 150",duration:.9,ease:"power3.out"}},{s0+.2:.3f});')
        sfx.append((s0 + .2, "tick"))
    elif t == "chat":
        msgs = x["messages"]; k = len(msgs)
        rows = ""
        for j, mg in enumerate(msgs):
            me = mg.get("from") == "business"
            if me:
                rows += f'<div id="{sid}t{j}" class="typing"><i></i><i></i><i></i></div>'
            tm = f'{9 + j // 3}:{(12 + j * 7) % 60:02d}'
            rows += (f'<div id="{sid}m{j}" class="bub {"biz" if me else "cus"}">{E(mg["text"])}'
                     f'<span class="btm">{tm}{" <b>✓✓</b>" if me else ""}</span></div>')
        stamp = f'<div id="{sid}st" class="stamp">{icon_x()} {E(x["stamp"])}</div>' if x.get("stamp") else ""
        fast = f'<div id="{sid}fast" class="fast">{C.icon("bolt")} 2 sec</div>' if x.get("fast") else ""
        inner = f'''<div class="phone"><div class="pnotch"></div><div class="phd"><div class="pav">{E((x.get("header") or "B")[:1])}</div><div><b>{E(x.get("header",""))}</b><small>online</small></div></div>
<div class="pbody"><div class="pdate">TODAY</div>{'<div class="stgap"></div>' if x.get("stamp") else ""}{rows}</div>
<div class="pbar"><div class="pin">Message</div><div class="pmic">{C.icon("chat")}</div></div></div>{stamp}{fast}'''
        appear(f"#{sid} .phone", s0 + .05, "{opacity:0,y:120,rotationX:25}", "{opacity:1,y:0,rotationX:0,duration:.55,ease:'expo.out'}")
        span = max(.6, d - (1.1 if x.get("stamp") else .5))
        for j, mg in enumerate(msgs):
            tj = s0 + .5 + span * j / max(1, k)
            if mg.get("from") == "business":
                td = tj; tj = tj + min(.7, span / k * .45)
                a(f'tl.fromTo("#{sid}t{j}",{{opacity:0,scale:.6}},{{opacity:1,scale:1,duration:.15}},{td:.3f});')
                a(f'tl.to("#{sid}t{j}",{{opacity:0,height:0,margin:0,padding:0,duration:.1}},{tj-.05:.3f});')
                if x.get("fast"):
                    appear(f"#{sid}fast", tj, "{opacity:0,scale:.3}", "{opacity:1,scale:1,duration:.35,ease:'back.out(3)'}")
            appear(f"#{sid}m{j}", tj, "{opacity:0,y:30,scale:.85}", "{opacity:1,y:0,scale:1,duration:.3,ease:'back.out(2)'}")
            sfx.append((tj, "pop" if mg.get("from") == "business" else "notif"))
        if x.get("stamp"):
            a(f'tl.to("#{sid} .pdate",{{opacity:0,duration:.15}},{s1-1.05:.3f});')   # stamp lands where the date pill is
            a(f'tl.fromTo("#{sid}st",{{opacity:0,scale:1.35,rotation:-7}},{{opacity:1,scale:1,rotation:-7,duration:.3,ease:"power4.in"}},{s1-.9:.3f});')
            sfx.append((s1 - .62, "hit"))
    elif t == "busy":
        inner = f'''{counter_scene(acc)}<div class="ringw"><span id="{sid}r0" class="rw">)</span><span id="{sid}r1" class="rw">))</span></div>
<div class="nm bnm">{E(x.get("name",""))}</div>{f'<div class="blab">{E(x["label"])}</div>' if x.get("label") else ""}'''
        appear(f"#{sid} .counter", s0 + .05, "{opacity:0,y:60}", "{opacity:1,y:0,duration:.5,ease:'power3.out'}")
        appear(f"#{sid} .nm", s0 + .3); appear(f"#{sid} .blab", s0 + .55)
        for r in range(max(1, int(d / .9))):
            a(f'tl.fromTo("#{sid} .cphone",{{rotation:-12}},{{rotation:12,duration:.07,yoyo:true,repeat:5}},{s0+.4+r*.9:.3f});')
            a(f'tl.fromTo(["#{sid}r0","#{sid}r1"],{{opacity:0,x:0}},{{opacity:1,x:18,duration:.35,stagger:.12}},{s0+.4+r*.9:.3f});')
            a(f'tl.to(["#{sid}r0","#{sid}r1"],{{opacity:0,duration:.2}},{s0+.85+r*.9:.3f});')
            a(f'tl.fromTo("#{sid} .keeper",{{y:0}},{{y:-10,duration:.22,yoyo:true,repeat:1}},{s0+.5+r*.9:.3f});')
            sfx.append((s0 + .4 + r * .9, "tick"))
    elif t == "sleep":
        inner = f'''<div class="moonbox"><svg viewBox="0 0 24 24" class="moon"><path fill="#ffd76a" d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg></div>
{sleeper(acc)}<div class="zz"><span id="{sid}z0">z</span><span id="{sid}z1">z</span><span id="{sid}z2">Z</span></div>
<div class="nstand"><div class="sphone">{C.icon("phone")}<div class="mute"></div></div></div><div class="nm">{E(x.get("name",""))}</div>'''
        appear(f"#{sid} .sleeper", s0 + .05, "{opacity:0,y:60}", "{opacity:1,y:0,duration:.5,ease:'power3.out'}")
        appear(f"#{sid} .nm", s0 + .3)
        appear(f"#{sid} .moonbox", s0 + .2, "{opacity:0,scale:.4}", "{opacity:1,scale:1,duration:.5,ease:'back.out(2)'}")
        appear(f"#{sid} .nstand", s0 + .5)
        for z in range(3):
            for r in range(max(1, int(d / 1.5))):
                a(f'tl.fromTo("#{sid}z{z}",{{opacity:0,x:0,y:0}},{{opacity:1,x:{40+z*55},y:{-70-z*70},duration:1.2,ease:"sine.out"}},{s0+.4+z*.45+r*1.5:.3f});')
    elif t == "question":
        inner = f'<div class="qwrap"><div class="qm q1">?</div><div class="qm q2">?</div><div class="qm q3">?</div><div class="qtxt">{E(x.get("text",""))}</div></div>'
        appear(f"#{sid} .qtxt", s0 + .1, "{opacity:0,scale:.7}", "{opacity:1,scale:1,duration:.45,ease:'back.out(2)'}")
        for q in range(3):
            appear(f"#{sid} .q{q+1}", s0 + .3 + q * .18, "{opacity:0,y:40,rotation:-30}", "{opacity:1,y:0,rotation:0,duration:.4,ease:'back.out(3)'}")
        sfx.append((s0 + .1, "whoosh"))
    elif t == "reveal":
        inner = f'''<div class="rev">{robot("robot big", acc)}<div class="rtitle">{E(x.get("title",""))}</div>
<div class="spark sp1">✦</div><div class="spark sp2">✦</div><div class="spark sp3">✦</div></div>'''
        appear(f"#{sid} .robot", s0 + .05, "{opacity:0,scale:.2,rotation:-20}", "{opacity:1,scale:1,rotation:0,duration:.7,ease:'elastic.out(1,.5)'}")
        appear(f"#{sid} .rtitle", s0 + .45, "{opacity:0,scale:2}", "{opacity:1,scale:1,duration:.35,ease:'power4.in'}")
        for q in range(3):
            appear(f"#{sid} .sp{q+1}", s0 + .5 + q * .12, "{opacity:0,scale:0}", "{opacity:1,scale:1,duration:.3,ease:'back.out(3)'}")
        sfx += [(s0 + .05, "rise"), (s0 + .78, "hit")]
    elif t == "channels":
        items = x.get("items", [])[:4]; k = len(items)
        pos = [(-300, -110), (300, -110), (-300, 250), (300, 250)][:k]
        lines = "".join(f'<line id="{sid}l{j}" x1="540" y1="760" x2="{540+px}" y2="{760+py}" stroke="{acc}" stroke-width="5" stroke-dasharray="12 10"/>' for j, (px, py) in enumerate(pos))
        pills = "".join(f'<div id="{sid}p{j}" class="pill" style="left:{540+px-150}px;top:{760+py-40}px">{(C.icon("whatsapp","pwa") + " ") if "whatsapp" in it.lower() else ""}{E(it)}</div>' for j, ((px, py), it) in enumerate(zip(pos, items)))
        inner = f'''<div class="ctitle"><b>{E(x.get("title",""))}</b><small>{E(x.get("subtitle",""))}</small></div>
<svg class="wires" viewBox="0 0 1080 1920">{lines}</svg><div class="crob">{robot("robot", acc)}</div>{pills}
{f'<div id="{sid}bd" class="badge24">{E(x["badge"])}</div>' if x.get("badge") else ""}'''
        appear(f"#{sid} .ctitle", s0 + .05)
        appear(f"#{sid} .crob", s0 + .15, "{opacity:0,scale:.3}", "{opacity:1,scale:1,duration:.5,ease:'back.out(2)'}")
        for j in range(k):
            tj = s0 + .5 + (d - 1.2) * j / max(1, k)
            a(f'tl.fromTo("#{sid}l{j}",{{opacity:0}},{{opacity:1,duration:.3}},{tj:.3f});')
            appear(f"#{sid}p{j}", tj + .1, "{opacity:0,scale:.3}", "{opacity:1,scale:1,duration:.35,ease:'back.out(2.5)'}")
            sfx.append((tj + .1, "pop"))
        if x.get("badge"):
            appear(f"#{sid}bd", s1 - .9, "{opacity:0,scale:2,rotation:-20}", "{opacity:1,scale:1,rotation:-8,duration:.35,ease:'power4.in'}")
            sfx.append((s1 - .6, "hit"))
    elif t == "checklist":
        items = x.get("items", [])[:4]; k = len(items)
        rows = "".join(f'<div id="{sid}c{j}" class="chk"><span class="cb">{C.icon("check")}</span>{E(it)}</div>' for j, it in enumerate(items))
        inner = f'<div class="clist"><div class="cltitle">{E(x.get("title",""))}</div>{robot("robot mini", acc)}{rows}</div>'
        appear(f"#{sid} .cltitle", s0 + .05)
        appear(f"#{sid} .mini", s0 + .1, "{opacity:0,scale:.3}", "{opacity:1,scale:1,duration:.4,ease:'back.out(2)'}")
        for j in range(k):
            tj = s0 + .45 + (d - .9) * j / max(1, k)
            appear(f"#{sid}c{j}", tj, "{opacity:0,x:-80}", "{opacity:1,x:0,duration:.35,ease:'back.out(1.6)'}")
            a(f'tl.fromTo("#{sid}c{j} .cb",{{scale:0}},{{scale:1,duration:.3,ease:"back.out(3)"}},{tj+.2:.3f});')
            sfx.append((tj + .2, "pop"))
    elif t == "table":
        cols = x.get("columns", [])[:3]; rows = x.get("rows", [])[:4]
        hdr = "".join(f"<span>{E(c)}</span>" for c in cols)
        body = "".join(f'<div id="{sid}r{j}" class="trow">' + "".join(f"<span>{E(str(c))}</span>" for c in r[:3]) + "</div>" for j, r in enumerate(rows))
        inner = f'<div class="tbl"><div class="tth">{E(x.get("title",""))}</div><div class="thd">{hdr}</div>{body}</div>'
        appear(f"#{sid} .tbl", s0 + .05, "{opacity:0,y:80}", "{opacity:1,y:0,duration:.5,ease:'expo.out'}")
        for j in range(len(rows)):
            tj = s0 + .6 + (d - 1.0) * j / max(1, len(rows))
            a(f'tl.fromTo("#{sid}r{j}",{{opacity:0,x:60,backgroundColor:"{acc}55"}},{{opacity:1,x:0,backgroundColor:"rgba(0,0,0,0)",duration:.6,ease:"power3.out"}},{tj:.3f});')
            sfx.append((tj, "pop"))
    elif t == "compare":
        L, R = x.get("left", {}), x.get("right", {})
        inner = f'''<div class="cmp"><div class="crow"><div class="cside l">{shop(L.get("name",""), False, acc)}<div class="clab dark">{E(L.get("label",""))}</div><div class="czz">z Z</div></div>
<div class="cline"></div><div class="cside r">{shop(R.get("name",""), True, acc)}<div class="cbot">{robot("robot", acc)}</div><div class="clab lite">{E(R.get("label",""))}</div></div>
</div><div class="cfoot">{E(x.get("footer",""))}</div></div>'''
        appear(f"#{sid} .cside.l", s0 + .05, "{opacity:0,x:-120}", "{opacity:1,x:0,duration:.5,ease:'power3.out'}")
        appear(f"#{sid} .cside.r", s0 + .2, "{opacity:0,x:120}", "{opacity:1,x:0,duration:.5,ease:'power3.out'}")
        a(f'tl.fromTo("#{sid} .cline",{{scaleY:0}},{{scaleY:1,duration:.5,ease:"power2.out"}},{s0+.1:.3f});')
        appear(f"#{sid} .cfoot", max(s0 + .8, s1 - 1.4), "{opacity:0,scale:1.8}", "{opacity:1,scale:1,duration:.35,ease:'power4.in'}")
        sfx += [(s0 + .1, "whoosh"), (max(s0 + .8, s1 - 1.4) + .3, "hit")]
    elif t == "stat":
        inner = f'<div class="stat"><div class="sv">{E(x.get("value",""))}</div><div class="sl">{E(x.get("label",""))}</div></div>'
        appear(f"#{sid} .sv", s0 + .05, "{opacity:0,scale:3}", "{opacity:1,scale:1,duration:.4,ease:'power4.in'}")
        appear(f"#{sid} .sl", s0 + .5)
        sfx.append((s0 + .4, "hit"))
    elif t == "cta":
        opts = x.get("options", [])[:4]
        o = "".join(f'<div id="{sid}o{j}" class="opt"><span class="oav">{E(o[:1])}</span>{E(o)}</div>' for j, o in enumerate(opts))
        inner = f'''<div class="cta"><div class="ctq">{E(x.get("question",""))}</div><div class="cbox">{C.icon("chat")}<span>Comment…</span></div>
<div class="opts">{o}</div>{robot("robot mini2", acc)}<div class="ctf">{(C.icon("whatsapp","ctwa") + " ") if "whatsapp" in str(x.get("footer","")).lower() else ""}{E(x.get("footer",""))}</div></div>'''
        appear(f"#{sid} .ctq", s0 + .05)
        appear(f"#{sid} .cbox", s0 + .3)
        for j in range(len(opts)):
            tj = s0 + .6 + (d - 1.2) * j / max(1, len(opts))
            appear(f"#{sid}o{j}", tj, "{opacity:0,y:30}", "{opacity:1,y:0,duration:.3,ease:'back.out(2)'}")
            sfx.append((tj, "pop"))
        appear(f"#{sid} .mini2", s0 + .4, "{opacity:0,scale:.3}", "{opacity:1,scale:1,duration:.4,ease:'back.out(2)'}")
        appear(f"#{sid} .ctf", max(s0 + .8, s1 - 1.3))
    return inner

def build(pdir, client, lang, script, timing, log):
    acc = client.get("color1") or "#5b5bf0"; acc2 = client.get("color2") or "#22c55e"
    font = C.LANGS[lang][3]
    hf = os.path.join(pdir, f"hf_{lang}"); os.makedirs(hf, exist_ok=True)
    C.copy_assets(os.path.join(hf, "assets"))
    logo = client.get("logo_path")
    if logo and os.path.exists(logo):
        shutil.copy(logo, os.path.join(hf, "assets", "logo.png"))
    words = timing["words"]; vdur = timing["dur"]
    sc = script["scenes"]; n = len(sc)
    starts = [0.0] + [max(0.0, (words[i][0][0] if words[i] else 0) - 0.12) for i in range(1, n)]
    for i in range(1, n):  # never shorter than 1.2 s
        starts[i] = max(starts[i], starts[i - 1] + 1.2)
    ends = starts[1:] + [vdur + 0.35]
    BR = 3.8; total = round(ends[-1] + BR, 3)
    J, H, sfx = [], [], []   # timeline lines, scene html, (t, kind)
    a = J.append

    def appear(sel, t, frm="{opacity:0,y:40,scale:.9}", to="{opacity:1,y:0,scale:1,duration:.4,ease:'back.out(1.8)'}"):
        a(f'tl.fromTo("{sel}",{frm},{to},{t:.3f});')

    moods = []
    for i, x in enumerate(sc):
        s0, s1 = starts[i], ends[i]; d = s1 - s0; m = x.get("mood", "day"); moods.append(m)
        sid = f"s{i}"
        inner = scene_markup(x, sid, s0, s1, acc, a, sfx)
        tag = f'<div class="tag">{E(x.get("tag",""))}</div>' if x.get("tag") else ""
        H.append(f'<div id="{sid}" class="scene {m}">{tag}{inner}</div>')
        if i == 0:
            a(f'tl.set("#{sid}",{{opacity:1}},0);')
        else:
            a(f'tl.fromTo("#{sid}",{{opacity:0,scale:1.04}},{{opacity:1,scale:1,duration:.28,ease:"power2.out",immediateRender:false}},{s0:.3f});')
            if moods[i] != moods[i - 1] or x["type"] in ("reveal", "compare"):
                sfx.append((s0, "whoosh"))
        a(f'tl.to("#{sid}",{{opacity:0,duration:.18}},{s1-.2:.3f});')
        a(f'tl.set("#{sid}",{{opacity:0}},{s1:.3f});')
        if i == 0:
            a(f'tl.set("#bgn",{{opacity:{1 if m=="night" else 0}}},0);')
        else:
            a(f'tl.to("#bgn",{{opacity:{1 if m=="night" else 0},duration:.4}},{s0:.3f});')
    # brand scene
    b0 = ends[-1]
    has_logo = logo and os.path.exists(logo)
    H.append(f'''<div id="brand" class="scene day"><div class="blogo">{'<img src="assets/logo.png">' if has_logo else f'<b>{E(client.get("name",""))}</b>'}</div>
<div class="bslogan">{E(script.get("end_slogan") or client.get("slogan_" + lang) or client.get("slogan") or client.get("tagline",""))}</div>
<div class="brows">{f'<div class="brow wa">{C.icon("whatsapp")} {E(client.get("phone",""))}</div>' if client.get("phone") else ""}
{f'<div class="brow">{C.icon("globe")} {E(client.get("website",""))}</div>' if client.get("website") else ""}</div>
<div class="bcta">{E(script.get("cta_button") or C.CTA_WHATSAPP.get(lang, "WhatsApp"))}</div></div>''')
    a(f'tl.to("#bgn",{{opacity:0,duration:.4}},{b0:.3f});')
    a(f'tl.fromTo("#brand",{{opacity:0}},{{opacity:1,duration:.35,immediateRender:false}},{b0:.3f});')
    appear("#brand .blogo", b0 + .1, "{opacity:0,scale:.6,filter:'blur(14px)'}", "{opacity:1,scale:1,filter:'blur(0px)',duration:.7,ease:'expo.out'}")
    appear("#brand .bslogan", b0 + .6); appear("#brand .brows", b0 + .85); appear("#brand .bcta", b0 + 1.1, "{opacity:0,scale:.7}", "{opacity:1,scale:1,duration:.4,ease:'back.out(2)'}")
    # no impact on the end card: its crash body read as static
    # captions (one group visible at a time, current word highlighted)
    cap, flat = [], [w for ws in words for w in ws]
    groups, cur = [], []
    for w in flat:
        cur.append(w)
        if len(cur) >= 4 or w[2][-1:] in "?!।.…,":
            groups.append(cur); cur = []
    if cur: groups.append(cur)
    for gi, g in enumerate(groups):
        g0 = max(.1, g[0][0] - .04); g1 = groups[gi + 1][0][0] - .04 if gi + 1 < len(groups) else min(b0, g[-1][1] + .5)
        sp = "".join(f'<span id="w{gi}_{wi}" class="cw">{E(w[2].replace("…",""))}</span>' for wi, w in enumerate(g))
        cap.append(f'<div id="g{gi}" class="capg"><span class="cbg">{sp}</span></div>')
        a(f'tl.fromTo("#g{gi}",{{opacity:0,y:16}},{{opacity:1,y:0,duration:.14}},{g0:.3f});tl.set("#g{gi}",{{opacity:0}},{g1:.3f});')
        for wi, w in enumerate(g):
            a(f'tl.set("#w{gi}_{wi}",{{backgroundColor:"{acc}",color:"#fff"}},{w[0]:.3f});tl.set("#w{gi}_{wi}",{{backgroundColor:"rgba(0,0,0,0)",color:"#ffffff"}},{max(w[1], w[0]+.12):.3f});')
    a(f'tl.to("#caps",{{opacity:0,duration:.2}},{b0-.1:.3f});')
    page = STORY_TEMPLATE.replace("%%FONTS%%", C.fonts_css()).replace("</style>", LONG_SCRIPT_CSS.get(lang, "") + "</style>", 1).replace("%%F%%", f"{font},ZPop,sans-serif") \
        .replace("%%ACC%%", acc).replace("%%ACC2%%", acc2).replace("%%TOTAL%%", str(total)) \
        .replace("%%SCENES%%", "\n".join(H)).replace("%%CAPS%%", "\n".join(cap)).replace("%%JS%%", "\n".join(J)) \
        .replace("%%HANDLE%%", E(client.get("handle") or client.get("name", ""))) \
        .replace("%%STARS%%", "".join(f'<i style="left:{random.Random(k).randint(0,1080)}px;top:{random.Random(k*7).randint(0,1400)}px"></i>' for k in range(60)))
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(page)
    return hf, total, sfx, b0

def icon_x():
    return C.icon("x")

STORY_TEMPLATE = r"""<!doctype html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=1080, height=1920">
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>%%FONTS%%
:root{--acc:%%ACC%%;--acc2:%%ACC2%%;--f:%%F%%;--cap:#1d2142}
*{margin:0;padding:0;box-sizing:border-box}html,body{width:1080px;height:1920px;overflow:hidden;background:#f6efe2}
#root{position:relative;width:1080px;height:1920px;overflow:hidden;font-family:var(--f);color:#1d2142}
#bgd{position:absolute;inset:0;background:radial-gradient(circle at 50% 35%,#fffaf0,#f3ead8 60%,#eadfc8)}
#bgn{position:absolute;inset:0;opacity:0;background:radial-gradient(circle at 50% 35%,#1b2560,#0b1236 60%,#070b24)}
#bgn i{position:absolute;width:4px;height:4px;border-radius:50%;background:#fff;opacity:.55}
.scene{position:absolute;inset:0;opacity:0}
.scene.night{color:#fff}
.tag{position:absolute;left:0;right:0;top:230px;margin:auto;width:max-content;font:800 26px var(--f);padding:8px 22px;border-radius:30px;background:#1d2142;color:#fff;letter-spacing:.5px}
.scene.night .tag{background:#fff;color:#1d2142}
/* clock */
.clk{position:absolute;left:0;right:0;top:470px;text-align:center}.clk svg{width:440px;height:440px;color:currentColor}
.clkt{font:900 92px ZPop;margin-top:10px}.clkl{font:800 56px var(--f);margin-top:8px;color:var(--acc)}
.scene.night .clkl{color:#ffd76a}
/* phone chat */
.phone{position:absolute;left:300px;top:380px;width:480px;height:860px;border-radius:64px;background:#fff;border:12px solid #1d2142;overflow:hidden;box-shadow:0 30px 80px rgba(0,0,0,.35)}
.pnotch{position:absolute;left:50%;top:10px;width:120px;height:26px;margin-left:-60px;border-radius:14px;background:#1d2142}
.phd{display:flex;gap:14px;align-items:center;padding:52px 22px 18px;background:var(--acc);color:#fff}
.pav{flex:0 0 62px;width:62px;height:62px;border-radius:50%;background:#fff;color:var(--acc);display:grid;place-items:center;font:900 30px var(--f)}
.phd>div:last-child{min-width:0}.phd b{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;display:block;font:800 28px var(--f)}.phd small{font:600 18px ZPop;opacity:.85}
.phone{display:flex;flex-direction:column}
.pbody{flex:1;padding:22px 18px;display:flex;flex-direction:column;justify-content:flex-end;gap:16px;color:#1d2142;
background-color:#efe7dc;background-image:radial-gradient(circle at 20px 20px,rgba(29,33,66,.07) 6px,transparent 7px),radial-gradient(circle at 60px 64px,rgba(29,33,66,.05) 10px,transparent 11px);background-size:80px 90px}
.pdate{align-self:center;margin-bottom:auto;font:700 18px ZPop;color:#5c6280;background:#dfe7f7;padding:6px 16px;border-radius:10px;letter-spacing:1px}
.stgap{flex:0 0 96px}.tight .pbar{display:none}.tight .stgap{flex-basis:84px}.tight .pbody{gap:7px;padding:14px 14px}.tight .bub{max-width:95%;padding:8px 14px}.tight .btm{margin-top:0;font-size:14px}.tight .typing{padding:10px 16px}
.btm{display:block;text-align:right;font:600 16px ZPop;opacity:.6;margin-top:4px}.btm b{color:#34b7f1;opacity:1}
.biz .btm{color:#eafff1;opacity:.85}.biz .btm b{color:#bff3ff}
.pbar{display:flex;gap:12px;align-items:center;padding:14px 16px 26px;background:#efe7dc}
.pin{flex:1;background:#fff;border-radius:30px;padding:14px 22px;font:600 22px ZPop;color:#9aa0b8}
.pmic{width:60px;height:60px;border-radius:50%;background:var(--acc2);display:grid;place-items:center;color:#fff}.pmic svg{width:30px;height:30px}
.bub{max-width:86%;padding:14px 18px;border-radius:24px;font:800 30px var(--f);line-height:1.3}
.cus{align-self:flex-start;background:#fff;border-bottom-left-radius:6px}.biz{align-self:flex-end;background:var(--acc2);color:#fff;border-bottom-right-radius:6px}
.typing{align-self:flex-end;background:#eef0f7;padding:16px 20px;border-radius:24px;display:flex;gap:8px}.typing i{width:12px;height:12px;border-radius:50%;background:#8a90b0;display:block}
.stamp{position:absolute;left:0;right:0;top:572px;margin:auto;width:max-content;display:flex;align-items:center;gap:12px;font:900 54px var(--f);color:#fff;background:#e5262c;padding:10px 32px 16px;border-radius:16px;border:6px solid #fff;box-shadow:0 16px 40px rgba(0,0,0,.4)}
.stamp svg{width:48px;height:48px}
.fast{position:absolute;left:760px;top:520px;display:flex;align-items:center;gap:8px;font:900 40px ZPop;color:#1d2142;background:#ffe34d;padding:10px 22px;border-radius:40px;box-shadow:0 10px 30px rgba(0,0,0,.25)}
.fast svg{width:36px;height:36px}
/* busy */
.nm.bnm{top:1080px}
.counter{position:absolute;left:130px;top:360px;width:820px}.ringw{position:absolute;left:810px;top:700px;font:900 60px ZPop;color:#e5262c}.rw{display:inline-block;margin-right:6px}
.blab{position:absolute;left:0;right:0;top:1170px;margin:auto;width:max-content;font:800 40px var(--f);background:#1d2142;color:#fff;padding:8px 24px 12px;border-radius:14px}
/* sleep */
.sleeper{position:absolute;left:180px;top:640px;width:720px}
.moonbox{position:absolute;left:720px;top:360px;width:220px;height:220px;border-radius:28px;background:#121a4a;display:grid;place-items:center;border:6px solid #2b356e}
.moon{width:120px;height:120px}
.zz{position:absolute;left:330px;top:640px;font:900 64px ZPop;color:#cfd6ff}.zz span{position:absolute}
.nstand{position:absolute;left:820px;top:820px;width:120px;height:110px;border-radius:14px;background:#7a4a2a}
.sphone{position:absolute;left:30px;top:-74px;width:60px;height:100px;border-radius:14px;background:#1d2142;border:4px solid #444b7a;color:#8a90b0;display:grid;place-items:center}
.sphone svg{width:30px;height:30px}.mute{position:absolute;width:44px;height:6px;background:#e5262c;transform:rotate(-45deg);border-radius:3px}
.nm{position:absolute;left:0;right:0;top:1065px;text-align:center;font:800 54px var(--f)}
/* question */
.qwrap{position:absolute;left:0;right:0;top:560px;text-align:center}.qtxt{font:900 86px var(--f);line-height:1.2;padding:0 70px}
.qm{position:absolute;font:900 120px ZPop;color:var(--acc)}.q1{left:150px;top:-160px}.q2{left:480px;top:-230px;color:#ffb020}.q3{left:820px;top:-150px;color:#ef4444}
/* reveal */
.rev{position:absolute;left:0;right:0;top:400px;text-align:center}.robot.big{width:420px;height:483px}
.rtitle{font:900 100px var(--f);line-height:1.15;color:var(--acc);margin-top:10px;padding:0 50px}.spark{position:absolute;font:900 70px ZPop;color:#ffb020}
.sp1{left:220px;top:60px}.sp2{left:800px;top:140px}.sp3{left:260px;top:400px;color:var(--acc)}
/* channels */
.ctitle{position:absolute;left:0;right:0;top:300px;text-align:center}.ctitle b{display:block;font:900 84px var(--f);color:var(--acc)}.ctitle small{display:block;font:800 40px var(--f);margin-top:6px}
.wires{position:absolute;inset:0}.crob{position:absolute;left:410px;top:620px}.crob .robot{width:260px;height:300px}
.pill .pwa{width:40px;height:40px;vertical-align:-8px}.pill{position:absolute;width:300px;text-align:center;font:800 38px var(--f);color:#fff;background:var(--acc);padding:16px 10px 20px;border-radius:50px;box-shadow:0 12px 30px rgba(0,0,0,.2)}
.badge24{position:absolute;left:700px;top:1128px;font:900 56px ZPop;background:#ffe34d;color:#1d2142;padding:8px 28px 12px;border-radius:18px;border:5px solid #1d2142}
/* checklist */
.clist{position:absolute;left:90px;right:90px;top:380px}.cltitle{font:900 76px var(--f);color:var(--acc);text-align:center;margin-bottom:24px}
.clist .mini{display:block;width:200px;height:230px;margin:0 auto 26px}
.chk{display:flex;align-items:center;gap:22px;font:800 44px var(--f);background:#fff;border-radius:26px;padding:22px 26px;margin-bottom:22px;box-shadow:0 12px 30px rgba(0,0,0,.08)}
.cb{flex:0 0 64px;height:64px;border-radius:50%;background:var(--acc2);color:#fff;display:grid;place-items:center}.cb svg{width:40px;height:40px}
/* table */
.tbl{position:absolute;left:70px;right:70px;top:470px;background:#fff;border-radius:30px;overflow:hidden;box-shadow:0 20px 60px rgba(0,0,0,.12)}
.tth{background:var(--acc);color:#fff;font:900 46px var(--f);text-align:center;padding:24px}
.thd,.trow{display:grid;grid-template-columns:1.3fr 1.3fr 1fr;padding:22px 30px;font:800 38px var(--f)}.thd{color:#8a90b0;font-size:32px;border-bottom:2px solid #eef0f7}
.trow{border-bottom:2px solid #f3f4f9}
/* compare */
.cmp{position:absolute;left:30px;right:30px;top:440px;display:flex;flex-direction:column;align-items:center}.crow{position:relative;display:flex;gap:60px;justify-content:center;align-items:flex-start;width:100%}.cside{position:relative;width:440px;text-align:center}.cside .shop{width:400px;height:466px}.cline{position:absolute;left:50%;top:-20px;width:4px;height:640px;margin-left:-2px;background:#1d2142;transform-origin:50% 0}
.clab{display:inline-block;margin-top:6px;max-width:430px;font:900 38px var(--f);line-height:1.2;padding:8px 22px 12px;border-radius:16px}.clab.dark{background:#1d2142;color:#fff}.clab.lite{background:#ffe34d;color:#1d2142}
.czz{position:absolute;left:165px;top:255px;font:900 60px ZPop;color:#9aa3d6}.cbot{position:absolute;left:135px;top:210px}.cbot .robot{width:150px;height:173px}
.cfoot{position:relative;margin-top:26px;max-width:960px;text-align:center;font:900 40px var(--f);line-height:1.25;color:#fff;background:var(--acc);padding:10px 30px 14px;border-radius:20px}
/* stat */
.stat{position:absolute;left:0;right:0;top:600px;text-align:center}.sv{font:900 230px ZPop;color:var(--acc);line-height:1}.sl{font:800 60px var(--f);margin-top:20px;padding:0 80px}
/* cta */
.cta{position:absolute;left:80px;right:80px;top:330px;text-align:center}.ctq{font:900 68px var(--f);line-height:1.2;padding:0 60px}
.cbox{display:flex;align-items:center;gap:16px;margin:36px 0 22px;padding:22px 28px;border-radius:40px;background:#fff;font:600 36px ZPop;color:#8a90b0;box-shadow:0 10px 30px rgba(0,0,0,.08)}.cbox svg{width:44px;height:44px;color:var(--acc)}
.opt{display:flex;align-items:center;gap:18px;text-align:left;font:800 38px var(--f);background:#fff;padding:12px 22px;border-radius:30px;margin-bottom:12px;box-shadow:0 8px 24px rgba(0,0,0,.07)}
.oav{width:56px;height:56px;border-radius:50%;background:var(--acc);color:#fff;display:grid;place-items:center;font:900 28px var(--f)}
.cta .mini2{position:absolute;right:-40px;top:-150px;width:130px;height:150px}.ctf{position:static;margin-top:26px;font:800 40px var(--f);color:var(--acc)}.ctf .ctwa{width:44px;height:44px;color:#25D366;vertical-align:-9px}
/* brand */
#brand{background:radial-gradient(circle at 50% 35%,#fff,#f4f6ff 60%,#e8ecff)}
.blogo{position:absolute;left:90px;right:90px;top:470px;text-align:center}.blogo img{max-width:900px;max-height:330px}.blogo b{font:900 110px ZPop;color:var(--acc)}
.bslogan{position:absolute;left:80px;right:80px;bottom:955px;text-align:center;font:800 54px var(--f)}
.brows{position:absolute;left:0;right:0;top:990px;display:flex;flex-direction:column;align-items:center;gap:18px}
.brow{display:flex;align-items:center;gap:16px;font:800 50px ZPop}.brow svg{width:56px;height:56px;color:var(--acc)}.brow.wa svg{color:#25D366}
.bcta{position:absolute;left:0;right:0;top:1200px;margin:auto;width:max-content;font:900 50px var(--f);color:#fff;background:var(--acc);padding:16px 44px 22px;border-radius:60px;box-shadow:0 16px 40px rgba(0,0,0,.2)}
/* captions */
#caps{position:absolute;left:0;right:0;top:1250px;height:110px}
.capg{position:absolute;left:30px;right:30px;top:0;text-align:center;opacity:0;font:800 60px var(--f);line-height:1.3}
.cbg{display:inline-block;background:rgba(20,24,52,.9);padding:10px 12px 14px;border-radius:26px;box-shadow:0 10px 30px rgba(0,0,0,.25)}
.cw{display:inline-block;padding:2px 12px 8px;margin:0 2px;border-radius:14px;color:#fff}
.hand{position:absolute;left:40px;top:1480px;font:600 26px ZPop;color:#8a90b0;opacity:.7}
</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="%%TOTAL%%" data-width="1080" data-height="1920">
<div id="bgd"></div><div id="bgn">%%STARS%%</div>
%%SCENES%%
<div id="caps">%%CAPS%%</div>
<div class="hand">%%HANDLE%%</div>
</div>
<script>
const tl = gsap.timeline({ paused: true });
%%JS%%
window.__timelines["main"] = tl;
tl.seek(0);
// Long words (Malayalam, Tamil...) make blocks taller: shrink each block until it ends above the captions (2026-12-16)
function fitAll() {
  const bottom = (el) => {            // real layout bottom, without the animation transforms
    const sc = el.closest(".scene"), a = sc.style.transform, b = el.style.transform;
    sc.style.transform = "none"; el.style.transform = "none";
    const v = el.getBoundingClientRect().bottom; sc.style.transform = a; el.style.transform = b; return v;
  };
  const LIMIT = { ctitle: 600 };
  document.querySelectorAll(".clist,.cta,.cmp,.tbl,.rev,.qwrap,.stat,.ctitle").forEach((el) => {
    const max = LIMIT[el.classList[0]] || 1228, top = parseFloat(getComputedStyle(el).top);
    for (let z = 1; z > 0.56 && bottom(el) > max; ) {
      z -= 0.03; el.style.zoom = z; el.style.top = top / z + "px";
    }
  });
  document.querySelectorAll(".phone").forEach((ph) => {
    const bubs = ph.querySelectorAll(".bub");
    if (ph.scrollHeight > ph.clientHeight + 1) ph.classList.add("tight");
    for (let s = 28; s > 17 && ph.scrollHeight > ph.clientHeight + 1; s--) bubs.forEach((b) => (b.style.fontSize = s + "px"));
  });
  document.querySelectorAll(".pill").forEach((p) => {
    for (let s = 36; s > 20 && p.scrollWidth > p.clientWidth; s--) p.style.fontSize = s + "px";
  });
  const sl = document.querySelector(".bslogan");
  for (let s = 54; s > 30 && sl.offsetHeight > 150; s -= 2) sl.style.fontSize = s + "px";
}
fitAll();
document.fonts.ready.then(fitAll);
</script></body></html>"""


def _gap_near(regs, t, before=0.7, after=0.4):
    """middle of the widest silence near time t (a safe place to cut between two scenes)"""
    best = None
    for r0, r1 in zip(regs, regs[1:]):
        g0, g1 = r0[1], r1[0]
        if g1 >= t - before and g0 <= t + after and (best is None or g1 - g0 > best[1] - best[0]):
            best = (g0, g1)
    return (best[0] + best[1]) / 2 if best else t

def revoice_changed(pdir, lang, script, voice, old_narr, timing, log):
    """Re-make only the scenes whose narration changed, with the SAME TTS model, and splice them into the approved
    voice-over (owner: keep the approved take). Returns True when done, False when a full re-make is better."""
    new_narr = [x["narration"] for x in script["scenes"]]
    if len(new_narr) != len(old_narr):
        return False
    changed = [i for i, (a, b) in enumerate(zip(old_narr, new_narr)) if a.strip() != b.strip()]
    if not changed or len(changed) > max(2, len(new_narr) // 3):
        return False
    model = (C.jload(os.path.join(pdir, f"voice_{lang}.model.json"), {}) or {}).get("model")
    wav = os.path.join(pdir, f"voice_{lang}.wav"); regs = C.speech_frames(wav); dur = C.duration(wav)
    starts = [ws[0][0] if ws else None for ws in timing["words"]]
    for i in sorted(changed, reverse=True):          # last first, so earlier cut times stay valid
        if starts[i] is None:
            return False
        a = 0.0 if i == 0 else _gap_near(regs, starts[i])
        b = dur if i == len(starts) - 1 or starts[i + 1] is None else _gap_near(regs, starts[i + 1])
        seg = os.path.join(pdir, f"revoice_{lang}_{i}.wav")
        log(f"[{lang}] re-voicing only scene {i + 1} (same model {model or 'default'})…")
        C.gemini_tts(new_narr[i], seg, voice, log, models=[model] if model else None)
        tmp = wav + ".splice.wav"
        C.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-i", seg, "-filter_complex",
               f"[0:a]atrim=0:{a:.3f},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=mono[x];"
               f"aevalsrc=0:d=0.2:s=48000[z1];[1:a]aformat=sample_rates=48000:channel_layouts=mono[y];aevalsrc=0:d=0.2:s=48000[z2];"
               f"[0:a]atrim={b:.3f},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=mono[w];"
               "[x][z1][y][z2][w]concat=n=5:v=0:a=1[o]", "-map", "[o]", tmp])
        os.replace(tmp, wav); regs = C.speech_frames(wav); dur = C.duration(wav)
    return True
