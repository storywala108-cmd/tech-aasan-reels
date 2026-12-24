"""Facebook Page + Instagram posting (official Graph API, page token that never expires).

Order: FB reel -> IG reel -> FB story -> IG story. Every platform is isolated (one failing never stops the others),
retries only BEFORE the publish call, never after it (no double posts)."""
import json, os, subprocess, time, urllib.error, urllib.parse, urllib.request, uuid

GV = "v26.0"
GRAPH = f"https://graph.facebook.com/{GV}"
IG_SAFE = 44.5   # some IG accounts fail API reels above ~45 s (seen on @infaxinsta): fall back to a sped-up copy


def _env(k):
    v = (os.environ.get(k) or "").replace(chr(0xFEFF), "").strip()
    if not v:
        raise RuntimeError(f"{k} missing")
    return v


def http(url, method="GET", data=None, headers=None, timeout=120, raw=None):
    body = raw
    h = dict(headers or {})
    if data is not None:
        body = json.dumps(data).encode(); h["Content-Type"] = "application/json"
    last = None
    for a in range(4 if method == "GET" else 1):
        try:
            req = urllib.request.Request(url, data=body, method=method, headers=h)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode() or "{}")
        except urllib.error.HTTPError as e:
            txt = e.read().decode(errors="ignore")
            if method == "GET" and e.code in (429, 500, 502, 503, 504) and a < 3:
                time.sleep(10 * (a + 1)); last = txt; continue
            raise RuntimeError(f"HTTP {e.code}: {txt[:400]}")
        except Exception as e:      # network drop
            last = str(e)
            if method == "GET" and a < 3:
                time.sleep(10 * (a + 1)); continue
            raise RuntimeError(f"network: {last}")
    raise RuntimeError(f"failed: {last}")


def _dur(path):
    o = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True).stdout.strip()
    return float(o or 0)


# ---------------------------------------------------------------- Facebook
def fb_reel(file, cover, meta, log):
    page, tok = _env("FB_PAGE_ID"), _env("FB_PAGE_TOKEN")
    st = http(f"{GRAPH}/{page}/video_reels", "POST", {"upload_phase": "start", "access_token": tok})
    vid = st["video_id"]
    up = http(f"https://rupload.facebook.com/video-upload/{GV}/{vid}", "POST", raw=open(file, "rb").read(), timeout=900,
              headers={"Authorization": "OAuth " + tok, "offset": "0", "file_size": str(os.path.getsize(file)),
                       "Content-Type": "application/octet-stream"})
    if not up.get("success"):
        raise RuntimeError(f"FB upload: {up}")
    fin = http(f"{GRAPH}/{page}/video_reels", "POST", {"upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
               "title": meta["title"][:100], "description": meta.get("caption_fb") or meta["caption"], "access_token": tok}, timeout=180)
    if not fin.get("success"):
        raise RuntimeError(f"FB publish answered {fin} (may be posted - not retried)")
    link = None
    for _ in range(60):
        time.sleep(10)
        try:
            s = http(f"{GRAPH}/{vid}?fields=status,permalink_url&access_token={urllib.parse.quote(tok)}")
        except Exception:
            continue
        vs = s.get("status", {})
        if vs.get("video_status") == "error":
            log(f"FB processing error: {vs}"); break
        if vs.get("video_status") == "ready" or (vs.get("publishing_phase") or {}).get("status") == "complete":
            link = s.get("permalink_url"); break
    try:   # custom cover; reel is already public, so only log a failure
        b = "----ta" + uuid.uuid4().hex
        parts = (f"--{b}\r\nContent-Disposition: form-data; name=\"is_preferred\"\r\n\r\ntrue\r\n"
                 f"--{b}\r\nContent-Disposition: form-data; name=\"access_token\"\r\n\r\n{tok}\r\n"
                 f"--{b}\r\nContent-Disposition: form-data; name=\"source\"; filename=\"cover.png\"\r\nContent-Type: image/png\r\n\r\n").encode()
        body = parts + open(cover, "rb").read() + f"\r\n--{b}--\r\n".encode()
        http(f"{GRAPH}/{vid}/thumbnails", "POST", raw=body, headers={"Content-Type": f"multipart/form-data; boundary={b}"})
        log("FB cover set")
    except Exception as e:
        log(f"FB cover failed: {e}")
    if link and not link.startswith("http"):
        link = "https://www.facebook.com" + link
    return link or f"https://www.facebook.com/reel/{vid}"


def fb_story(file, log):
    page, tok = _env("FB_PAGE_ID"), _env("FB_PAGE_TOKEN")
    st = http(f"{GRAPH}/{page}/video_stories", "POST", {"upload_phase": "start", "access_token": tok})
    vid = st["video_id"]
    up = http(f"https://rupload.facebook.com/video-upload/{GV}/{vid}", "POST", raw=open(file, "rb").read(), timeout=900,
              headers={"Authorization": "OAuth " + tok, "offset": "0", "file_size": str(os.path.getsize(file)),
                       "Content-Type": "application/octet-stream"})
    if not up.get("success"):
        raise RuntimeError(f"FB story upload: {up}")
    fin = http(f"{GRAPH}/{page}/video_stories", "POST", {"upload_phase": "finish", "video_id": vid, "access_token": tok})
    return fin.get("post_id") or vid


# ---------------------------------------------------------------- Instagram
def _ig_once(file, kind, caption, tok, ig, log):
    body = {"media_type": kind, "upload_type": "resumable", "access_token": tok}
    if kind == "REELS":
        body.update({"caption": caption[:2200], "share_to_feed": True, "thumb_offset": 250})
    c = http(f"{GRAPH}/{ig}/media", "POST", body)
    cid = c["id"]
    # 2026-12-12: IG started returning a v27.0 "uri" for v26.0 containers and that upload fails (ProcessingFailedError);
    # the upload must use the SAME API version as the container -> our GV path first, IG's uri only as a fallback
    hdr = {"Authorization": "OAuth " + tok, "offset": "0", "file_size": str(os.path.getsize(file))}
    urls = [f"https://rupload.facebook.com/ig-api-upload/{GV}/{cid}"] + ([c["uri"]] if c.get("uri") and GV not in c["uri"] else [])
    up = {}
    for u in urls:
        try:
            up = http(u, "POST", raw=open(file, "rb").read(), timeout=900, headers=hdr)
            if up.get("success"):
                break
        except Exception as e:
            up = {"error": str(e)[:200]}
    if not up.get("success"):
        raise RuntimeError(f"IG upload: {up}")
    stc = ""
    for _ in range(48):
        time.sleep(15)
        try:
            stc = http(f"{GRAPH}/{cid}?fields=status_code,status&access_token={urllib.parse.quote(tok)}").get("status_code", "")
        except Exception:
            continue
        if stc in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"IG processing {stc}")
        if stc == "FINISHED":
            break
    if stc != "FINISHED":
        raise RuntimeError("IG processing did not finish in 12 min")
    pub = http(f"{GRAPH}/{ig}/media_publish", "POST", {"creation_id": cid, "access_token": tok}, timeout=180)
    if not pub.get("id"):
        raise PermissionError(f"IG publish answered {pub} (may be posted - not retried)")
    try:
        return http(f"{GRAPH}/{pub['id']}?fields=permalink&access_token={urllib.parse.quote(tok)}").get("permalink") or pub["id"]
    except Exception:
        return pub["id"]


def ig_short_copy(file):
    """sped-up copy (pitch kept, max 1.2x) for IG accounts that refuse long API reels"""
    d = _dur(file)
    if d <= IG_SAFE:
        return file
    sp = min(1.2, d / (IG_SAFE - 0.3))
    out = file.replace(".mp4", "_ig.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", file, "-filter_complex",
                    f"[0:v]setpts=PTS/{sp:.4f}[v];[0:a]atempo={sp:.4f}[a]", "-map", "[v]", "-map", "[a]", "-t", f"{IG_SAFE - 0.2}",
                    "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", out], check=True)
    return out


def ig_media(file, kind, caption, log):
    tok, ig = _env("FB_PAGE_TOKEN"), _env("IG_USER_ID")
    files = [file] + ([ig_short_copy(file)] if _dur(file) > IG_SAFE else [])
    last = None
    for f in files:
        for a in range(3):
            try:
                return _ig_once(f, kind, caption, tok, ig, log)
            except PermissionError:
                raise
            except Exception as e:
                last = e
                log(f"IG {kind} try {a + 1} ({os.path.basename(f)}) failed: {str(e)[:160]}")
                if "processing" not in str(e) and "upload" not in str(e) and "network" not in str(e):
                    break
                time.sleep(45 * (a + 1))
    raise RuntimeError(f"IG {kind} failed: {last}")


# ---------------------------------------------------------------- all
def post_everywhere(reel, cover, meta, log):
    res = {}
    on = lambda k: (os.environ.get(k, "true").strip().lower() != "false")
    steps = [("fb_reel", on("FB_ENABLED"), lambda: fb_reel(reel, cover, meta, log)),
             ("ig_reel", on("IG_ENABLED"), lambda: ig_media(reel, "REELS", meta["caption"], log))]
    for name, enabled, fn in steps:
        if not enabled:
            continue
        try:
            res[name] = fn(); log(f"{name}: {res[name]}")
        except Exception as e:
            res[name + "_error"] = str(e)[:300]; log(f"{name} FAILED: {e}")
    if on("STORIES"):
        if res.get("fb_reel"):
            try:
                res["fb_story"] = fb_story(reel, log); log("fb_story posted")
            except Exception as e:
                res["fb_story_error"] = str(e)[:200]; log(f"fb_story FAILED: {e}")
        if res.get("ig_reel"):
            try:
                res["ig_story"] = ig_media(reel if _dur(reel) <= 60 else ig_short_copy(reel), "STORIES", "", log)
                log("ig_story posted")
            except Exception as e:
                res["ig_story_error"] = str(e)[:200]; log(f"ig_story FAILED: {e}")
    return res
