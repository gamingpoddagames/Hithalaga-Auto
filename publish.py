import json, os, re, sys
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import requests

PAGE = "1371704352702823"
posts = json.loads(Path("posts.json").read_text(encoding="utf-8"))
state = Path("published.json")
used = json.loads(state.read_text()) if state.exists() else []
import hashlib
def key(s):
    return hashlib.sha256(s.strip().encode()).hexdigest()
now = datetime.now(ZoneInfo("Asia/Colombo"))
slot = now.strftime("%Y-%m-%d") + ":" + str(sum(now.hour >= h for h in (7,10,13,17,20)))
force_reel = os.environ.get("GITHUB_EVENT_NAME") == "push" and Path("publish-now.txt").read_text().startswith("REEL:")
if force_reel:
    slot = "manual:" + key(Path("publish-now.txt").read_text())
if any(isinstance(x,dict) and x["slot"] == slot for x in used):
    sys.exit("Slot already published")
seen = {x["hash"] for x in used if isinstance(x,dict)}
post = next((p for p in posts if key(p) not in seen), None)
if not post:
    sys.exit("Queue exhausted; add original content before next run")
from media import render
video = force_reel or slot.endswith((":2",":5"))
asset = render(post, video)
if "--preview" in sys.argv:
    print(post, asset)
    sys.exit(0)
token = os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN","")
version = os.environ.get("GRAPH_API_VERSION","")
if not token or not re.fullmatch(r"v\d+\.\d+",version):
    sys.exit("Missing token or GRAPH_API_VERSION")
base = "https://graph.facebook.com/" + version
headers = {"Authorization":"Bearer " + token}
def check(response):
    if not response.ok:
        sys.exit("Facebook API request failed: HTTP " + str(response.status_code))
    return response.json()
me = check(requests.get(base+"/me",params={"fields":"id"},headers=headers,timeout=30))
if me.get("id") != PAGE:
    sys.exit("Wrong page token; no post sent")
caption = post+"\n\n— හිත ළඟ"
if video:
    start = check(requests.post(base+"/"+PAGE+"/video_reels",headers=headers,data={"upload_phase":"start"},timeout=45))
    video_id = start["video_id"]
    with asset.open("rb") as stream:
        check(requests.post(start["upload_url"],headers={"Authorization":"OAuth "+token,"offset":"0","file_size":str(asset.stat().st_size)},data=stream,timeout=120))
    finish = check(requests.post(base+"/"+PAGE+"/video_reels",headers=headers,data={"upload_phase":"finish","video_id":video_id,"video_state":"PUBLISHED","description":caption},timeout=60))
    if not finish.get("success"):
        sys.exit("Reel submission not confirmed")
    result={"id":video_id}
else:
    with asset.open("rb") as stream:
        result=check(requests.post(base+"/"+PAGE+"/photos",headers=headers,data={"caption":caption},files={"source":stream},timeout=90))
if not result.get("id"):
    sys.exit("No publication ID returned")
used.append({"hash":key(post),"slot":slot,"id":result["id"]})
state.write_text(json.dumps(used,indent=2),encoding="utf-8")
print("Published",result["id"])
