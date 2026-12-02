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
hours=(7,8,9,10,11,12,14,15,16,18,19,20)
schedule=os.environ.get("SCHEDULE_CRON","")
if schedule:
    utc_hour=int(schedule.split()[1])
    hour=(utc_hour+6)%24
else:
    hour=now.hour
index=max((i for i,h in enumerate(hours) if h<=hour),default=0)
slot=now.strftime("%Y-%m-%d")+":v2:"+str(index)

manual = os.environ.get("GITHUB_EVENT_NAME") == "push"
force_reel = manual and Path("publish-now.txt").read_text().startswith("REEL:")
story = (manual and Path("publish-now.txt").read_text().startswith("STORY:")) or (not manual and schedule in ("0 4 * * *","0 9 * * *","0 15 * * *"))
if story and not manual:
    slot=now.strftime("%Y-%m-%d")+":story:"+schedule.split()[1]
if manual:
    slot = "manual:" + key(Path("publish-now.txt").read_text())
if any(isinstance(x,dict) and x["slot"] == slot for x in used):
    print("Slot already published")
    sys.exit(0)
seen = {x["hash"] for x in used if isinstance(x,dict)}
post = next((p for p in posts if key(p) not in seen), None)
if not post:
    from editorial import candidates
    post=next((p for p in candidates() if key(p) not in seen),None)
if not post:
    sys.exit("Original content queue exhausted; no repeats published")
if manual and Path("publish-now.txt").read_text().startswith("CHECK:"):
    token=os.environ["FACEBOOK_PAGE_ACCESS_TOKEN"]
    base="https://graph.facebook.com/"+os.environ["GRAPH_API_VERSION"]
    headers={"Authorization":"Bearer "+token}
    for row in used[-6:]:
        resp=requests.get(base+"/"+str(row["id"]),params={"fields":"id,status,published,permalink_url"},headers=headers,timeout=30)
        print("Visibility audit",row["id"],resp.status_code,resp.json())
    sys.exit(0)
from media import render
video = not story and (force_reel if manual else index%2==1)
Path("background-receipt.json").unlink(missing_ok=True)
asset = render(post, video, story=story)
background_receipt=json.loads(Path("background-receipt.json").read_text(encoding="utf-8"))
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
if not story:
    # Batch mentions are not documented as supported by the publishing API.
    # Use a natural follow invitation instead of attempting to bypass mention limits.
    invitations=("තවත් ආදරණීය වදන් සඳහා හිත ළඟ සමඟ එකතු වෙන්න. ❤️","හිතට දැනෙන තවත් මතක වෙනුවෙන් හිත ළඟ Follow කරන්න.","ආදරය ගැන තවත් ලස්සන වදන් හිත ළඟින්. ❤️","හිත ළඟ සමඟ රැඳෙන්න.")
    caption+="\n\n"+invitations[int(key(post),16)%len(invitations)]
    # Optional literal mention trial, at most one per day; no notification guarantee.
    enabled=os.environ.get("ENABLE_HIGHLIGHT_TEXT","false").lower()=="true"
    day=now.strftime("%Y-%m-%d")
    if enabled and not any(x.get("highlight_day")==day for x in used):
        caption+="\n@highlight"
        highlight_day=day
    else:
        highlight_day=None
else:
    highlight_day=None
credit=Path("image-credit.txt")
if credit.exists():
    caption+="\n\n"+credit.read_text(encoding="utf-8")
if video and Path("music-credit.txt").exists():
    caption+="\n\n"+Path("music-credit.txt").read_text(encoding="utf-8")
if story:
    with asset.open("rb") as stream:
        uploaded=check(requests.post(base+"/"+PAGE+"/photos",headers=headers,data={"published":"false"},files={"source":stream},timeout=90))
    result=check(requests.post(base+"/"+PAGE+"/photo_stories",headers=headers,data={"photo_id":uploaded["id"]},timeout=60))
    if not result.get("success") and not result.get("post_id") and not result.get("id"):
        sys.exit("Story submission not confirmed")
    result={"id":result.get("post_id") or result.get("id") or uploaded["id"]}
elif video:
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
record={"hash":key(post),"slot":slot,"id":result["id"],"type":"story" if story else ("reel" if video else "photo")}
if video and Path("music-id.txt").exists():
    record["music_id"]=Path("music-id.txt").read_text().strip()
if highlight_day:
    record["highlight_day"]=highlight_day
record.update(background_receipt)
used.append(record)
state.write_text(json.dumps(used,indent=2),encoding="utf-8")
print("Submitted to Facebook",result["id"])
