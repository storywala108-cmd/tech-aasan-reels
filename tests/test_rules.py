"""Rules that must never break. Run: python tests/test_rules.py"""
import copy, datetime, inspect, json, os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import autoreel as R; import research as Z0; Z0.add_seo, _seo = (lambda m, *_: m), Z0.add_seo      # no internet and no change of state/ in these tests
SRC = "NAME: VoxCPM LICENSE: Apache-2.0 README: 30-Language Multilingual speech. free for commercial use. Create a brand-new voice from a description. VRAM ~8 GB needed. GITHUB STARS: 44297"
W = lambda t: [[a, b] for a, b in (x.split("|") for x in t.split())]
L = "अपनी|अपनी voice|वॉइस का|का AI|ए free|फ्री clone|क्लोन बनाओ|बनाओ और|और video|वीडियो में|में use|यूज़ करो!|करो! अभी|अभी try|ट्राय करो!|करो!"
def good():
    f = {"hook": dict(card="x", stamp="y"), "shot": dict(note="n"), "reveal": dict(name="VoxCPM2", big="₹0", badge="44K+ stars"), "steps": dict(items=[{"text": "a"}] * 3),
         "number": dict(value="30"), "tip": dict(title="Pro Tip", value="8 GB", tip="z"), "cta": dict(keyword="VOICE")}
    sc = [dict(type=t, head=["अब", "b"], words=W(L), **v) for t, v in f.items()]; sc[4]["words"] = W(L.replace("AI|ए", "guide|गाइड")); sc[-1]["words"] = R.tidy({"scenes": [{"type": "cta"}]})["scenes"][0]["words"]
    return {"scenes": sc,
            "facts": [{"claim": "c", "quote": q} for q in ("30-Language Multilingual", "free for commercial use", "brand-new voice", "VRAM ~8 GB")]}
def bad_promise(fn): s = good(); fn(s); return not R.promise_ok(s)
def bad(fn):
    s = good(); fn(s); return R.check_script(s, SRC)
assert R.check_script(good(), SRC) == [], R.check_script(good(), SRC)
assert any("bookish" in x for x in bad(lambda s: s["scenes"][1]["words"].extend(W("कमाई|कमाई वाले|वाले"))))
assert any("not in source" in x for x in bad(lambda s: s["facts"][0].update(quote="works on every phone")))
assert any("number 50" in x for x in bad(lambda s: s["scenes"][4].update(value="50")))
assert any("English" in x for x in bad(lambda s: [x.update(words=W("अपनी|अपनी आवाज़|आवाज़ का|का बनाओ|बनाओ और|और देखो|देखो ये|ये सब|सब आज|आज ही|ही करो|करो अभी|अभी यार|यार")) for x in s["scenes"]]))
assert any("Devanagari" in x for x in bad(lambda s: s["scenes"][0]["words"].append(["free", "free"])))
assert any("Devanagari, never" in x for x in bad(lambda s: s["scenes"][0].update(head=["Voice AI ke liye", "paise mat do!"])))
assert any("jargon" in x for x in bad(lambda s: s["scenes"][5].update(value="CC-BY-NC")))
assert any("own voice" in x for x in bad(lambda s: s["scenes"][3]["items"].__setitem__(0, {"text": "Clone any voice"})))
assert any("hype" in x for x in bad(lambda s: s["scenes"][2].update(sub="100% free")))
assert R.tidy({"scenes": [{"words": [["करो", "करो"], ["।", "।"]]}]})["scenes"][0]["words"] == [["करो।", "करो।"]]
assert R.tidy({"scenes": [{"line": "sign~up|साइन~अप करो|करो ।|।"}]})["scenes"][0]["words"] == [["sign-up", "साइन अप"], ["करो।", "करो।"]]
assert any("cut-off" in x for x in bad(lambda s: s["scenes"][0].update(card="Paid Voice Sub")))
assert any("icon phone" in x for x in bad(lambda s: s["scenes"][3]["items"].__setitem__(0, {"text": "Video Dubbing", "icon": "phone"})))
# owner 2026-12-22: no "catch" talk, a helpful tip instead; what is needed goes calmly into the caption and the DM
assert any("scares" in x for x in bad(lambda s: s["scenes"][5].update(title="Important Catch")))
assert any("scares" in x for x in bad(lambda s: s["scenes"][1]["words"].extend(W("पैसे|पैसे देने|देने पड़ेंगे|पड़ेंगे"))))
assert not R.SCARE.search("हर महीने पैसे देना बंद करो!")
assert any("helpful trick" in x for x in bad(lambda s: s["scenes"][5].update(tip="Paid Access")))
assert any("tip missing" in x for x in bad(lambda s: s["scenes"][5].update(type="points", items=[{"text": "a"}])))
AI = R.C.gemini_json; say = lambda **k: setattr(R.C, "gemini_json", lambda *a, **q: k)
say(kind="free", what="code", quote="free for commercial use", note="Laptop पर चलता है"); assert R.access_way(SRC)["note"] == "Laptop पर चलता है"
say(kind="open", what="app", quote="", note=""); assert R.access_way(SRC)["kind"] == "open" and R.access_way(SRC)["note"]
say(kind="free", what="code", quote="totally free for ever", note="")
try: R.access_way(SRC); raise SystemExit("free without proof")
except RuntimeError: pass
# a paid tool: never "free", the plan is told once, at the very end (owner's own words)
def paid(fn=lambda s: None):
    s = good(); s["scenes"] = [x for x in s["scenes"]]; [x.update(words=W("अब|अब ये|ये नया|नया tool|टूल देखो|देखो!")) for x in s["scenes"]]; s["scenes"][2]["big"] = "NEW"
    s["scenes"][5]["words"] = W("और|और इसके|इसके लिए|लिए बस|बस ये|ये एक|एक paid|पेड plan|प्लान लगेगा!|लगेगा!"); fn(s); return R.access_problems(s, "paid")
assert paid() == [], paid()
assert paid(lambda s: s["scenes"][2].update(big="FREE")) and paid(lambda s: s["scenes"][5].update(words=W("बस|बस करो|करो")))
assert paid(lambda s: s["scenes"][0]["words"].extend(W("paid|पेड plan|प्लान"))) and R.access_problems(good(), "open") and not R.access_problems(good(), "free")
R.C.gemini_json = AI
# owner 2026-12-22: the guide promise (follow + comment -> DM) is in EVERY reel, clearly, never missed
assert R.promise_ok(good()) and bad_promise(lambda s: s["scenes"].pop()) and bad_promise(lambda s: s["scenes"][-1].update(words=W("Bye|बाय"))) and bad_promise(lambda s: s["scenes"][4].update(words=W(L)))
assert any("tease" in x for x in bad(lambda s: s["scenes"][4].update(words=W(L))))
assert "पूरे steps direct DM" in " ".join(w[0] for w in R.tidy({"scenes": [{"type": "cta", "want": "steps"}]})["scenes"][0]["words"])
try: R.produce("x", {"scenes": []}); raise SystemExit("a reel without the promise was made")
except RuntimeError: pass
GD = {"intro": "x", "steps": [{"title": "Site खोलो", "text": "Official site खोलो और app को अपने laptop में install करो"}] * 5, "prompts": [{"use": "Reel", "text": "Make a 30 second reel about [your topic] with captions"}] * 3, "tips": ["a", "b"]}
assert R.guide_problems(GD, SRC) == [] and R.guide_problems({**GD, "steps": GD["steps"][:2]}, SRC) and R.guide_problems({**GD, "tips": ["see https://evil.example/x", "b"]}, SRC) and R.guide_problems({**GD, "tips": ["ये free है", "b"]}, SRC, "open")
assert "/g/1" in R.dm_text({**good(), "tool": "X"}, "https://github.com/a/b", "n", "https://w/g/1") and "https://github.com/a/b" in R.dm_text({**good(), "tool": "X"}, "https://github.com/a/b", "", "https://w/g/1")
# owner 2026-12-22: not every reel the same: cartoon scenes mixed with motion graphics, another host/place/blend each time
from engine import toon as T
assert len(R.Q.HI_NUM) == 100 and R.Q.hindi_numbers("5.6 को 59, 1080 और 4K") == "पाँच पॉइंट छह को उनसठ, 1080 और चारK"
P = [T.plan(good(), n) for n in range(8)]
assert all(2 <= len(p["scenes"]) < len(good()["scenes"]) - 1 for p in P) and len({(p["girl"], p["fit"], tuple(p["scenes"].items())) for p in P}) >= 6
assert all(good()["scenes"][i]["type"] in T.OK for p in P for i in p["scenes"])
assert R.RISKY.search("uncensored face swap") and not R.RISKY.search("meeting notes app")
assert R.DEAD.search("Chatterbox is retired research and is no longer maintained")
assert not R.caption_ok({"hook": "ElevenLabs ka mehenga subscription band karo!", "body": "Voicebox is totally free and safe"}), "Roman Hindi caption"
assert R.caption_ok({"hook": "ElevenLabs का महंगा subscription बंद करो!", "body": "Voicebox free है और laptop पर चलता है"})
# the ending is always the owner's own line, and the DM fits into one Instagram message
e = R.tidy({"scenes": [{"type": "cta", "line": "x|x", "keyword": "VOICE"}]})["scenes"][0]
assert " ".join(w[0] for w in e["words"]) == "अगर पूरी guide चाहिए, तो मुझे follow करके कुछ भी comment कर दो, मैं तुमको पूरी guide direct DM कर दूँगा!", e
g = good(); g.update(tool="VoxCPM"); m = R.dm_text(g, "https://github.com/a/b", "Laptop पर चलता है"); assert "Laptop पर" in m
assert "https://github.com/a/b" in m and "1. a" in m and len(m.encode()) <= 850
g["scenes"][3]["items"] = [{"text": "क" * 400}] * 3; assert len(R.dm_text(g, "https://github.com/a/b").encode()) <= 850
assert "कुछ भी comment करो" in inspect.getsource(R.caption) and "follow" in inspect.getsource(R.caption)
# posting: never when off, one reel per time slot (13:00 and 19:00), never before time
calls = []; store = {"posted.json": []}
sys.modules["publish"] = types.SimpleNamespace(post_everywhere=lambda *a: calls.append(1) or {"fb_reel": "u", "ig_reel": "u"})
R.jl = lambda n, d: store.get(n, d); R.js = lambda n, o: store.__setitem__(n, o); R.log = lambda m: None
R.stock_list = lambda: ["a", "b"]; R.gh = lambda *a, **k: ""; R.preflight = lambda p: 40
R.C.jload = lambda p, d=None: {"title": "t", "keyword": "K", "url": "u"}
clock = [datetime.datetime(2026, 12, 20, 12, 0, tzinfo=R.IST)]; R.now = lambda: clock[0]
for k in ("AUTO_POST", "FORCE_POST", "POST_TIME"): os.environ.pop(k, None)
R.cmd_publish(); assert not calls, "posted while AUTO_POST is off"
os.environ["AUTO_POST"] = "on"; R.cmd_publish(); assert not calls, "posted before time"
clock[0] = clock[0].replace(hour=14); R.cmd_publish(); R.cmd_publish(); assert len(calls) == 1, "one reel for the first slot"
clock[0] = clock[0].replace(hour=21); R.cmd_publish(); R.cmd_publish(); assert len(calls) == 2, "one more for the second slot, never a third"
store["posted.json"].pop(); calls.pop(); R.stock_list = lambda: ["a", "b"]
assert '"day": "2026-12-20"' in json.dumps(store["posted.json"])
clock[0] = clock[0].replace(day=21, hour=14); R.cmd_publish(); assert len(calls) == 2 and store["posted.json"][1]["id"] == "b", "same reel posted twice"
# a reel that promises a DM waits until the bot is live, then goes first
R.stock_list = lambda: ["a", "b", "c", "d"]; store["made.json"] = [{"id": "d", "keyword": "DM"}]; os.environ.pop("DM_BOT", None)
clock[0] = clock[0].replace(day=22, hour=14); R.cmd_publish(); assert store["posted.json"][-1]["id"] == "c"
store["posted.json"].pop(); os.environ["DM_BOT"] = "on"; R.cmd_publish(); assert store["posted.json"][-1]["id"] == "d"
# a fresh launch goes first, then every finished reel in the order of made.json, old style too (owner 2026-12-22)
store["posted.json"] = []; store["made.json"] = [{"id": "a", "keyword": "DM"}, {"id": "c", "keyword": "DM", "style": 3}, {"id": "d", "keyword": "DM", "style": 3, "kind": "news"}]; R.stock_list = lambda: ["a", "c", "d"]
for day, want in ((23, "d"), (24, "a"), (25, "c")): clock[0] = clock[0].replace(day=day, hour=14); R.cmd_publish(); assert store["posted.json"][-1]["id"] == want, want
print("all rules hold")

# hashtags: topic tags first, 5 on Instagram, no "free" on paid tools, and a dead YouTube API never stops a post (owner 2026-12-24)
import re, hashtags as H, youtube as Y
def dead(*a, **k): raise RuntimeError("quota")
M = {"id": "x", "title": "AI से Job ढूँढो, CV बनवाओ", "tool": "AI Job Search", "access": "paid", "url": "https://e.x", "caption": "hook\n\nbody\n\n#Old #Tags"}
m = H.apply(M, dead, lambda *_: None); assert re.findall(r"#\w+", m["caption"]) == ["#" + t for t in m["tags"][:5]] and "#Old" not in m["caption_fb"] and m["caption"].startswith("hook\n\nbody")
assert "jobsearch" in m["tags"] and not any("free" in t.lower() for t in m["tags"]); t, d = Y.short_text(m); assert "#Shorts" in t and len(t) <= 100 and "#jobsearch" in d
assert len(Y.short_text({**M, "title": "क" * 120})[0]) <= 100
print("hashtags hold")

# research + SEO (owner 2026-12-28): never stops anything, no "free" on paid tools, no invented numbers, tag field within YouTube's limit
import research as Z
Z.add_seo = _seo; Z.store = lambda r: None; Z.suggest = lambda q: {"youtube": ["ai job search", "free ai job search", "chatgpt job"], "google": []}; Z.find = dead; Z.saved = lambda: None
answers = [{"titles": ["AI से free में Job ढूँढो आज ही", "AI से 500 Jobs ढूँढो आज ही"], "description": "क" * 150, "tags": []}, {"titles": ["AI से Job ढूँढना हुआ आसान"], "description": "AI से job ढूँढना " * 9, "tags": ["ai job search", "free ai job search"]}]
Z.ask = lambda p, check, log, name, t=.4: check(answers[0])
assert Z.add_seo(m, lambda *_: None) == m
Z.ask = lambda p, check, log, name, t=.4: check(answers[1]); y = Z.add_seo(m, lambda *_: None)
assert y["yt"]["title"] == "AI से Job ढूँढना हुआ आसान" and y["yt"]["tags"] == ["ai job search"]; t, d = Y.short_text(y); assert t.startswith(y["yt"]["title"] + " #Shorts") and "https://e.x" in d and "body" not in d
assert sum(len(x) + 3 for x in Y.tag_field({**y, "tags": ["x" * 25 + str(i) for i in range(40)]})) <= 450 and Z.for_choice(None) == ("", [])
print("research holds")
