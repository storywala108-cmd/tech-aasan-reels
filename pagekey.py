# clipboard user token -> page token of Tech Aasan only -> .env + GitHub secrets; prints no secret
import subprocess, json, urllib.request, urllib.parse, urllib.error, sys, re
PAGE="1337674346106373"; IG="17841471240082589"; R="storywala108-cmd/tech-aasan-reels"
t=subprocess.run(["powershell","-NoProfile","-Command","Get-Clipboard -Raw"],capture_output=True,text=True).stdout.strip()
if not t.startswith("EAA"): sys.exit("no key in the clipboard")
def g(p,tok,**q):
    q["access_token"]=tok
    try: return json.load(urllib.request.urlopen("https://graph.facebook.com/v26.0/"+p+"?"+urllib.parse.urlencode(q),timeout=40))
    except urllib.error.HTTPError as e: return {"ERR":json.loads(e.read()).get("error",{}).get("message","?")[:200]}
u=g("debug_token",t,input_token=t).get("data",{}); print("user key valid",u.get("is_valid"),"expires",u.get("expires_at"))
r=g(PAGE,t,fields="name,access_token"); k=r.get("access_token") or sys.exit(r.get("ERR","no page key"))
d=g("debug_token",k,input_token=k).get("data",{})
print("page",r["name"],"| type",d.get("type"),"| valid",d.get("is_valid"),"| expires",d.get("expires_at"),"| data until",d.get("data_access_expires_at"))
print("scopes",d.get("scopes")); a=g(PAGE,k,fields="id,name,instagram_business_account{username,id}"); print(a)
print("IG",g(IG,k,fields="username,media_count"),"limit",g(IG+"/content_publishing_limit",k,fields="quota_usage,config"))
assert a["instagram_business_account"]["id"]==IG
env=open(".env",encoding="utf-8-sig").read().splitlines(); env=[l for l in env if not re.match(r"(FB_PAGE_ID|FB_PAGE_TOKEN|IG_USER_ID)=",l)]
open(".env","w",encoding="utf-8",newline="\n").write("\n".join(env+[f"FB_PAGE_ID={PAGE}",f"IG_USER_ID={IG}",f"FB_PAGE_TOKEN={k}"])+"\n")
for n,v in (("FB_PAGE_TOKEN",k),("IG_USER_ID",IG)): subprocess.run(["gh","secret","set",n,"-R",R],input=v.encode(),check=True)
subprocess.run(["powershell","-NoProfile","-Command","Set-Clipboard -Value ' '"]); print("saved, clipboard cleared")
