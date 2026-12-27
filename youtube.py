"""YouTube for Tech आसान: upload a finished long video, and answer comments with the tool's link.

  python youtube.py upload --dir out/long/<id>        (privacy from YT_PRIVACY, default private)
  python youtube.py replies                           (answers new comments once, never twice)
  python youtube.py check                             (shows the channel name only)

YouTube has no DMs and the API cannot pin comments, so the link goes in the first line of the
description and as a reply to every new comment. Public repo = public logs: never log comment
texts, names or ids of people; only counts.
"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(ROOT, "state")
API = "https://www.googleapis.com/youtube/v3"


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def env(k, d=""):
    v = os.environ.get(k)
    if v is None and os.path.exists(os.path.join(ROOT, ".env")):
        for line in open(os.path.join(ROOT, ".env"), encoding="utf-8-sig"):
            if line.startswith(k + "="):
                v = line.split("=", 1)[1]
    return (v or d).replace(chr(0xFEFF), "").strip()


def jl(name, default):
    p = os.path.join(STATE, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


def js(name, data):
    os.makedirs(STATE, exist_ok=True)
    json.dump(data, open(os.path.join(STATE, name), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


_tok = {}
def token():
    if _tok.get("exp", 0) > time.time() + 60:
        return _tok["t"]
    body = urllib.parse.urlencode({"client_id": env("YT_CLIENT_ID"), "client_secret": env("YT_CLIENT_SECRET"),
                                   "refresh_token": env("YT_REFRESH_TOKEN"), "grant_type": "refresh_token"}).encode()
    r = json.load(urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token", data=body), timeout=60))
    _tok.update(t=r["access_token"], exp=time.time() + int(r.get("expires_in", 3000)))
    return _tok["t"]


def call(method, path, params=None, body=None, raw=None, ctype="application/json", base=API, headers=None):
    url = base + path + ("?" + urllib.parse.urlencode(params) if params else "")
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    h = {"Authorization": "Bearer " + token(), **({"Content-Type": ctype} if data is not None else {}), **(headers or {})}
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            txt = r.read()
            return (json.loads(txt) if txt else {}), dict(r.headers)
    except urllib.error.HTTPError as e:
        msg = e.read().decode("utf-8", "replace")
        try:
            msg = json.loads(msg)["error"]["message"]
        except Exception:
            msg = msg[:200]
        raise RuntimeError(f"YouTube {method} {path}: HTTP {e.code} {msg}") from None


def channel():
    r, _ = call("GET", "/channels", {"part": "snippet,contentDetails", "mine": "true"})
    it = (r.get("items") or [None])[0]
    if not it:
        raise SystemExit("no channel on this account")
    return it


# ---------------- upload ----------------
def upload(d, privacy=None):
    meta = json.load(open(os.path.join(d, "meta.json"), encoding="utf-8"))
    import hashtags
    meta = hashtags.apply(meta, call, log)
    if meta.get("tags"): meta["description"] = hashtags.in_caption(meta["description"], meta["tags"][:8] + ["HindiTutorial", "TechAasan"])
    return send(os.path.join(d, "video.mp4"), os.path.join(d, "thumb.png"), meta, meta["title"], meta["description"], privacy)


def short_text(meta):
    """Reel -> Short. The reel promises a DM; YouTube has none, so the description says where the link is instead."""
    tool, url = meta.get("tool", ""), meta.get("url", ""); guide = meta.get("guide", "")
    yt = meta.get("yt") or {}; title = (yt.get("title") or meta["title"]).replace("#Shorts", "").strip()      # researched texts (research.py), else the reel's own
    import hashtags
    tags = meta.get("tags") or hashtags.pick(meta, None, lambda *_: None); title = hashtags.in_title(title, tags)
    skip = ("DM", "follow", "Follow", "Official page", "🤖", "#", "🔗", "@techaasan")   # IG-only lines and repeats stay out
    cap = "\n".join(l for l in meta.get("caption", "").splitlines() if not any(s in l for s in skip)).strip()
    cap = "\n".join(x for i, x in enumerate(cap.split("\n")) if x.strip() or (i and cap.split("\n")[i - 1].strip()))
    note = "\n".join(l for l in cap.splitlines() if l.startswith("ℹ️"))          # what it needs (plan, app, computer) always stays
    cap = f"{yt['description']}\n\n{note}".strip() if yt.get("description") else cap
    desc = "\n".join([f"📘 पूरी guide (steps + prompts): {guide}" if guide else "", f"🔗 {tool} का official link: {url}" if tool and url else "", "YouTube पर DM नहीं होता, इसलिए link यहीं है, और आपके comment के reply में भी मिलेगा 🙏", "", cap,
                      "", "🤖 Voice और script AI से बनी है।", " ".join("#" + t for t in tags[:3] + ["Shorts"] + tags[3:9] + ["viral", "TechAasan"])]).strip()
    return title, desc


def upload_short(reel, cover, meta, privacy=None):
    if env("YT_SHORTS", "off") != "on":
        return log("YT_SHORTS is off: no Short uploaded")
    title, desc = short_text(meta)
    return send(reel, cover, meta, title, desc, privacy, short=True)


def tag_field(meta):
    """search tags: the researched phrases first, then the hashtags; YouTube refuses more than 500 characters in all"""
    out, seen, size = [], set(), 0
    for t in ["Tech Aasan", meta.get("tool", "")[:60], "AI tools hindi", *((meta.get("yt") or {}).get("tags") or []), *(meta.get("tags") or [])]:
        k = t.lower().replace(" ", ""); n = len(t) + 3
        if k and k not in seen and size + n <= 450 and len(out) < 22: out.append(t); seen.add(k); size += n
    return out


def send(video, thumb, meta, title, description, privacy=None, short=False):
    done = jl("yt_videos.json", {})
    if meta["id"] in [v.get("rid") for v in done.values()]:
        return log("already uploaded, skipping (never upload twice)")
    privacy = privacy or env("YT_PRIVACY", "private")
    snippet = {"title": title[:100], "description": description[:4900], "categoryId": "28",   # Science & Technology
               "defaultLanguage": "hi", "defaultAudioLanguage": "hi",
               "tags": tag_field(meta)}
    status = {"privacyStatus": privacy, "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True,   # AI voice: honest label
              "embeddable": True, "license": "youtube"}
    size = os.path.getsize(video)
    _, h = call("POST", "/videos", {"uploadType": "resumable", "part": "snippet,status"}, body={"snippet": snippet, "status": status},
                base="https://www.googleapis.com/upload/youtube/v3", headers={"X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)})
    loc = h.get("Location") or h.get("location")
    log(f"uploading {size / 1e6:.0f} MB as {privacy}")
    req = urllib.request.Request(loc, data=open(video, "rb").read(), method="PUT",
                                 headers={"Authorization": "Bearer " + token(), "Content-Type": "video/mp4"})
    r = json.load(urllib.request.urlopen(req, timeout=3600))      # one try only: never post twice
    vid = r["id"]
    done[vid] = {"rid": meta["id"], "url": meta.get("guide") or meta.get("url", ""), "tool": meta.get("tool", ""), "short": short, "at": time.strftime("%Y-%m-%d %H:%M")}
    js("yt_videos.json", done)
    log(f"uploaded: https://youtu.be/{vid} ({r['status'].get('uploadStatus')}, {r['status'].get('privacyStatus')})")
    th = thumb
    if th and os.path.exists(th) and not short:
        try:
            call("POST", "/thumbnails/set", {"videoId": vid}, raw=open(th, "rb").read(), ctype="image/png",
                 base="https://www.googleapis.com/upload/youtube/v3")
            log("thumbnail set")
        except RuntimeError as e:   # custom thumbnails need a phone-verified channel
            log(f"thumbnail not set: {e}")
    return vid


# ---------------- comment replies ----------------
REPLY = "{tool} की पूरी जानकारी: {url}\nपूरा तरीका video में step by step है। कोई सवाल हो तो यहीं पूछो 🙏"
GENERIC = "इस video में दिखाए tool का link description की पहली line में है 🙏"


def replies(max_new=40):
    if env("YT_REPLY", "off") != "on":
        return log("YT_REPLY is off: nothing sent")
    me = channel()["id"]
    vids, answered = jl("yt_videos.json", {}), set(jl("yt_answered.json", []))
    sent = seen = 0
    page = None
    while sent < max_new:
        p = {"part": "snippet,replies", "allThreadsRelatedToChannelId": me, "maxResults": 100, "order": "time", "textFormat": "plainText"}
        if page:
            p["pageToken"] = page
        r, _ = call("GET", "/commentThreads", p)
        for th in r.get("items", []):
            top = th["snippet"]["topLevelComment"]
            cid, vid = top["id"], th["snippet"].get("videoId", "")
            seen += 1
            if cid in answered:
                continue
            author = (top["snippet"].get("authorChannelId") or {}).get("value")
            ours = [c for c in (th.get("replies") or {}).get("comments", []) if (c["snippet"].get("authorChannelId") or {}).get("value") == me]
            if author == me or ours or th["snippet"].get("canReply") is False:
                answered.add(cid); continue
            v = vids.get(vid) or {}
            text = REPLY.format(tool=v["tool"], url=v["url"]) if v.get("url") and v.get("tool") else GENERIC
            try:
                call("POST", "/comments", {"part": "snippet"}, body={"snippet": {"parentId": cid, "textOriginal": text}})
                sent += 1
            except RuntimeError as e:
                log(f"one reply failed: {str(e).split(':', 2)[-1][:80]}")
            answered.add(cid)       # never twice, even after a failure
            if sent >= max_new:
                break
        page = r.get("nextPageToken")
        if not page:
            break
    js("yt_answered.json", sorted(answered)[-5000:])
    log(f"comments looked at: {seen}, replies sent: {sent}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "check":
        c = channel(); log("connected to channel:", c["snippet"]["title"])
    elif cmd == "upload":
        d = sys.argv[sys.argv.index("--dir") + 1]
        upload(d, sys.argv[sys.argv.index("--privacy") + 1] if "--privacy" in sys.argv else None)
    elif cmd == "replies":
        replies()
