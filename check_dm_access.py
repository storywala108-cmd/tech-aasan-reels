"""Before switching a comment->DM bot on: can our key really READ the chat of an outside commenter? Prints no names, ids or texts.
Needs one comment from an account with no role on the Meta app. Run: python check_dm_access.py   (exit 0 = ready)"""
import json, sys, urllib.error, urllib.parse, urllib.request
env = dict(l.strip().split("=", 1) for l in open(".env", encoding="utf-8-sig") if "=" in l)
KEY, PAGE, IG = env.get("DM_PAGE_TOKEN") or env["FB_PAGE_TOKEN"], env["FB_PAGE_ID"], env["IG_USER_ID"]


def get(path, **q):
    req = urllib.request.Request(f"https://graph.facebook.com/v26.0/{path}?{urllib.parse.urlencode(q)}", headers={"authorization": f"Bearer {KEY}"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=40))
    except urllib.error.HTTPError as e:
        x = json.load(e).get("error", {})
        return {"err": (x.get("code"), x.get("error_subcode"))}


people = set()
for m in get(f"{IG}/media", fields="id", limit=10).get("data", []):
    for c in get(f"{m['id']}/comments", fields="from", limit=25).get("data", []):
        people.add((c.get("from") or {}).get("id"))
people -= {None, IG}
if not people:
    sys.exit("No outside comment yet: comment once from another account, then run again.")
bad = 0
for p in list(people)[:5]:
    chat, follow = get(f"{PAGE}/conversations", platform="instagram", user_id=p, fields="id"), get(p, fields="is_user_follow_business")
    # 230 = the person has not written to us yet: normal. 200 = the app may not see outsiders: the bot would go silent after YES.
    blocked = "err" in chat or (follow.get("err") or (0,))[0] == 200
    bad += blocked
    print("BLOCKED" if blocked else "ok", "chat:", chat.get("err") or "readable", "follow:", follow.get("err") or "readable")
print("NOT READY: Meta hides outsiders' chats from this app (see the DM bot process in the my-video-editing skill)" if bad else "READY")
sys.exit(1 if bad else 0)
