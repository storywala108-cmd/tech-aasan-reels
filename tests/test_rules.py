"""Rules that must never break. Run: python tests/test_rules.py"""
import copy, datetime, inspect, json, os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import autoreel as R
SRC = "NAME: VoxCPM LICENSE: Apache-2.0 README: 30-Language Multilingual speech. free for commercial use. Create a brand-new voice from a description. VRAM ~8 GB needed. GITHUB STARS: 44297"
W = lambda t: [[a, b] for a, b in (x.split("|") for x in t.split())]
L = "अपनी|अपनी voice|वॉइस का|का AI|ए free|फ्री clone|क्लोन बनाओ|बनाओ और|और video|वीडियो में|में use|यूज़ करो!|करो! अभी|अभी try|ट्राय करो!|करो!"
def good():
    f = {"hook": dict(card="x", stamp="y"), "shot": dict(note="n"), "reveal": dict(name="VoxCPM2", big="₹0", badge="44K+ stars"), "steps": dict(items=[{"text": "a"}] * 3),
         "number": dict(value="30"), "catch": dict(title="t", value="8 GB", tip="z"), "cta": dict(keyword="VOICE")}
    return {"scenes": [dict(type=t, head=["अब", "b"], words=W(L), **v) for t, v in f.items()],
            "facts": [{"claim": "c", "quote": q} for q in ("30-Language Multilingual", "free for commercial use", "brand-new voice", "VRAM ~8 GB")]}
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
assert R.RISKY.search("uncensored face swap") and not R.RISKY.search("meeting notes app")
assert R.DEAD.search("Chatterbox is retired research and is no longer maintained")
assert not R.caption_ok({"hook": "ElevenLabs ka mehenga subscription band karo!", "body": "Voicebox is totally free and safe"}), "Roman Hindi caption"
assert R.caption_ok({"hook": "ElevenLabs का महंगा subscription बंद करो!", "body": "Voicebox free है और laptop पर चलता है"})
# the ending is always the owner's own line, and the DM fits into one Instagram message
e = R.tidy({"scenes": [{"type": "cta", "line": "x|x", "keyword": "VOICE"}]})["scenes"][0]
assert " ".join(w[0] for w in e["words"]) == "मुझे comment में कुछ भी लिख दो, मैं तुमको DM कर दूँगा! बस पहले follow कर लेना!", e
g = good(); g.update(tool="VoxCPM"); m = R.dm_text(g, "https://github.com/a/b")
assert "https://github.com/a/b" in m and "1. a" in m and len(m.encode()) <= 850
g["scenes"][3]["items"] = [{"text": "क" * 400}] * 3; assert len(R.dm_text(g, "https://github.com/a/b").encode()) <= 850
assert "कुछ भी लिखो" in inspect.getsource(R.caption) and "follow" in inspect.getsource(R.caption)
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
print("all rules hold")
