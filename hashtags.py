"""Trending hashtags for the topic of each reel (owner 2026-12-24), found at posting time.
Counts the hashtags on the most viewed recent Indian YouTube videos about the same topic; a tag counts only when
2+ different channels use it and it fits the topic. Any problem = the topic's fixed list. Never stops a post."""
import collections, datetime, math, re

AI = r"^ai$|^ai(tool|agent|update|news|tutorial|hindi|tips|hack|auto|workflow|forbeginners)|tools?$|artificialintelligence|chatgpt|gemini|claude|generativeai"
# name: (matches title/tool/caption, YouTube search, tags that fit, fixed list best first)
TOPICS = [
    ("job", r"\bjobs?\b|resume|\bcv\b|interview|नौकरी", "AI job resume interview hindi", r"job|resume|cv$|interview|career|fresher|hiring|placement",
     "jobsearch resumetips interviewtips jobs career freshers aitools ai"),
    ("ppt", r"\bppt|powerpoint|presentation|slides?\b|\bdecks?\b", "AI PPT presentation hindi", r"ppt|powerpoint|presentation|slides|gamma",
     "ppt powerpoint presentation aippt presentationskills students productivity aitools ai"),
    ("office", r"excel|\bword\b|document|office|\bpdf|\bnotes?\b", "AI Excel office work hindi", r"excel|office|pdf|notes|productiv|student|study|spreadsheet",
     "excel msoffice office productivity exceltips students aitools ai"),
    ("voice", r"voice|elevenlabs|text.to.speech|\btts\b|आवाज़", "AI voice generator cloning hindi", r"voice|texttospeech|tts|elevenlabs|dubbing",
     "aivoice voicecloning texttospeech aivoicegenerator aitools ai contentcreator"),
    ("editing", r"shorts|editing|\bedit|capcut", "AI video editing hindi", r"edit|^aivideo$|contentcreat|youtubeshorts|youtubeautomation|viralshorts|reels",
     "videoediting aivideoediting aivideo contentcreator youtubeshorts reelsediting aitools ai"),
    ("animation", r"motion|animation", "AI animation motion graphics hindi", r"animation|motiongraphics|motiondesign|^aivideo",
     "motiongraphics aianimation animation aivideo motiondesign aitools ai"),
    ("video", r"video|reels?\b", "AI video generator hindi", r"aivideo|texttovideo|imagetovideo|faceless|youtubeautomation|contentcreat|videomak|videogen",
     "aivideo aivideogenerator texttovideo facelessyoutube youtubeautomation contentcreator aitools ai"),
    ("image", r"image|photo|thumbnail|design|logo", "AI image photo editing hindi", r"image|photo|thumbnail|design|logo|prompt|nanobanana",
     "aiimage aiphotoediting photoediting aiart graphicdesign prompt aitools ai"),
    ("coding", r"\bapps?\b|website|\bcod(e|ing)\b|developer|software|automation", "AI app website builder coding hindi", r"cod(e|ing)|website|web(dev|design)|appdev|nocode|programming|developer|automation|software",
     "vibecoding aicoding coding websitedesign nocode appdevelopment aitools ai"),
    ("ai", r"", "AI tools hindi", r"^$", "aitools ai artificialintelligence aiagents aiupdate technology"),
]
BRANDS = [(r"claude|opus|sonnet|anthropic", ["ClaudeAI"]), (r"chatgpt|openai|\bgpt", ["ChatGPT"]), (r"gemini|google", ["GeminiAI"]), (r"\bmeta\b|\bmuse\b", ["MetaAI"]), (r"capcut", ["CapCut"])]
CASE = {"ai": "AI", "aitools": "AITools", "freeaitools": "FreeAITools", "aivideo": "AIVideo", "aivideoediting": "AIVideoEditing", "videoediting": "VideoEditing", "aianimation": "AIAnimation",
        "chatgpt": "ChatGPT", "claudeai": "ClaudeAI", "claudecode": "ClaudeCode", "artificialintelligence": "ArtificialIntelligence", "facelessyoutube": "FacelessYouTube", "youtubeautomation": "YouTubeAutomation"}
OTHERS = re.compile(r"chatgpt|openai|claude|anthropic|gemini|copilot|capcut|canva|elevenlabs|googleflow|antigravity|gamma|deepseek|grok|perplexity|midjourney|kling|veo|heygen|nanobanana|muse|aftereffects|premiere|filmora|stickman|3d|2d")
BAD = re.compile(r"\d{4}|sexy|girl|song|status|kahani|story|cartoon|roblox|freefire|bgmi|cricket|movie|bollywood|politic|modi|money|earn|crack|hack(?!s?$)|modapk|jobvacancy|sarkari|govt", re.I)


def topic_of(meta):
    head = f"{meta.get('title', '')} {meta.get('tool', '')}".lower()
    body = " ".join(l for l in str(meta.get("caption") or meta.get("description") or "").splitlines() if "#" not in l and "http" not in l and "@" not in l).lower()
    return next((t for text in (head, body) for t in TOPICS[:-1] if re.search(t[1], text)), TOPICS[-1])


def trending(query, call, days=45):
    """[(tag, channels, views)] best first"""
    since = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)).strftime("%Y-%m-%dT00:00:00Z")
    r, _ = call("GET", "/search", {"part": "id", "q": query, "type": "video", "order": "viewCount", "publishedAfter": since, "regionCode": "IN", "relevanceLanguage": "hi", "maxResults": 50})
    ids = [i["id"]["videoId"] for i in r.get("items", [])]
    if not ids: return []
    v, _ = call("GET", "/videos", {"part": "snippet,statistics", "id": ",".join(ids)})
    who, views = collections.defaultdict(set), collections.Counter()
    for x in v.get("items", []):
        s = x["snippet"]; text = re.sub(r"[\u200b-\u200f\ufeff]", "", s["title"] + " " + s.get("description", ""))
        for t in {t.lower() for t in re.findall(r"#([A-Za-z][A-Za-z0-9]{1,24})\b", text)}:
            who[t].add(s["channelId"]); views[t] += int(x.get("statistics", {}).get("viewCount", 0))
    return sorted(((t, len(c), views[t]) for t, c in who.items() if len(c) > 1), key=lambda x: -x[1] * math.log10(10 + x[2]))


def pick(meta, call=None, log=print):
    """best first, without #; topic tags first, then general AI tags, never 'free' on a tool that is not free"""
    name, _, query, fits, fixed = topic_of(meta); found = []
    if call:
        try: found = [t for t, _, _ in trending(query, call) if not BAD.search(t)]
        except Exception as e: log(f"trending hashtags not available ({str(e)[:100]}), using the fixed list")
    head = f"{meta.get('title', '')} {meta.get('tool', '')}"
    brand = [b for rx, bs in BRANDS if re.search(rx, head, re.I) for b in bs][:1]
    text = re.sub(r"\W", "", head.lower()); found = [t for t in found if not (OTHERS.search(t) and OTHERS.search(t).group(0) not in text)]      # another product's name only when the reel is about it
    own, general = [t for t in found if re.search(fits, t)], [t for t in found if re.search(AI, t) and not re.search(fits, t)]
    fixed = fixed.split(); base = [t for t in fixed if t not in ("aitools", "ai")]
    order = brand + own[:3] + ["aitools"] + general[:1] + own[3:7] + base + general[1:4] + ["ai"]
    out, seen = [], set()
    for t in order:
        k = t.lower()
        if k in seen or k in ("shorts", "viral") or ("free" in k and meta.get("access") != "free"): continue
        seen.add(k); out.append(CASE.get(k, t))
    log(f"hashtags for topic '{name}' ({'trending' if own or general else 'fixed list'}): " + " ".join("#" + t for t in out[:10]))
    return out[:12]


def in_caption(text, tags):
    """same caption, its hashtag line replaced"""
    lines = [l for l in str(text).rstrip().splitlines() if not re.fullmatch(r"\s*(#\S+\s*)+", l)]
    return "\n".join(lines).rstrip() + "\n\n" + " ".join("#" + t for t in tags)


def in_title(title, tags, limit=100):
    """YouTube title: #Shorts, the 2 best tags and #viral, as long as they fit"""
    out = re.sub(r"\s*#\S+", "", title).strip()[:limit - 8].rstrip() + " #Shorts"
    for t in tags[:2] + ["viral"]:
        if len(out) + len(t) + 2 <= limit: out += " #" + t
    return out


def apply(meta, call=None, log=print):
    """Instagram takes 5 hashtags per reel, so its caption gets the best 5; Facebook 8; YouTube uses meta['tags']"""
    try:
        tags = pick(meta, call, log); m = {**meta, "tags": tags}
        if meta.get("caption"): m.update(caption=in_caption(meta["caption"], tags[:5]), caption_fb=in_caption(meta["caption"], tags[:7] + ["TechAasan"]))
        return m
    except Exception as e:
        log(f"hashtags left as they were: {str(e)[:120]}"); return meta
