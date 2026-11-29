import os, json, math
from pathlib import Path
import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter

PAGE="1371704352702823"
BIO="හිතට දැනෙන ආදරය, අමතක නොවන මතක සහ නොකියූ හැඟීම් වෙනුවෙන් ඔබේම ආදරණීය නවාතැන. ❤️"
ABOUT="ආදරය, විරහව, සුන්දර මතක සහ ජීවිතයට දැනෙන හැඟීම්. ආදරණීය සිංහල වදන්, කෙටි කතා සහ සංගීතමය වීඩියෝ දිනපතා හිත ළඟින්."
font="/usr/share/fonts/truetype/noto/NotoSansSinhala-Bold.ttf"
def design(w,h,profile):
    im=Image.new("RGB",(w,h))
    d=ImageDraw.Draw(im)
    for y in range(h):
        t=y/max(1,h-1)
        d.line((0,y,w,y),fill=(int(65+110*t),int(21+30*t),int(105-20*t)))
    light=Image.new("RGBA",(w,h))
    ld=ImageDraw.Draw(light)
    ld.ellipse((-w*.25,-h*.7,w*.7,h*.9),fill=(255,86,139,170))
    ld.ellipse((w*.55,h*.2,w*1.2,h*1.5),fill=(255,173,81,150))
    im=Image.alpha_composite(im.convert("RGBA"),light.filter(ImageFilter.GaussianBlur(max(35,h//5))))
    d=ImageDraw.Draw(im)
    cx=w/2; cy=h*(.32 if profile else .29); scale=h*(.011 if profile else .009)
    heart=[]
    for i in range(361):
        t=math.radians(i)
        heart.append((cx+scale*16*math.sin(t)**3,cy-scale*(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))))
    d.polygon(heart,fill=(255,170,195),outline=(255,232,190),width=3)
    d.text((cx,h*.56),"හිත ළඟ",font=ImageFont.truetype(font,int(h*(.135 if profile else .19))),fill=(255,249,238),anchor="mm",stroke_width=1)
    if not profile:
        d.text((cx,h*.77),"ආදරය • මතක • හැඟීම්",font=ImageFont.truetype(font,int(h*.065)),fill=(255,224,191),anchor="mm")
    else:
        d.arc((w*.07,h*.07,w*.93,h*.93),0,360,fill=(255,222,183),width=5)
    return im.convert("RGB")
design(1080,1080,True).save("profile.jpg",quality=96)
design(1640,720,False).save("cover.jpg",quality=96)
token=os.environ["FACEBOOK_PAGE_ACCESS_TOKEN"]
base="https://graph.facebook.com/"+os.environ["GRAPH_API_VERSION"]
headers={"Authorization":"Bearer "+token}
def report(label,response):
    data=response.json()
    err=data.get("error",{})
    print(label,response.status_code,{"success":data.get("success"),"id":data.get("id"),"code":err.get("code"),"message":str(err.get("message","")).replace(token,"[redacted]")})
    return data if response.ok else {}
me=requests.get(base+"/me",params={"fields":"id,name"},headers=headers,timeout=30).json()
if me.get("id")!=PAGE: raise SystemExit("Wrong page token; no changes")
url=base+"/"+PAGE
report("BIO",requests.post(url,data={"about":BIO},headers=headers,timeout=45))
report("DESCRIPTION",requests.post(url,data={"description":ABOUT},headers=headers,timeout=45))
with open("profile.jpg","rb") as f:
    report("PROFILE",requests.post(url+"/picture",files={"source":f},headers=headers,timeout=60))
with open("cover.jpg","rb") as f:
    cover=report("COVER UPLOAD",requests.post(url+"/photos",data={"published":"false"},files={"source":f},headers=headers,timeout=60))
if cover.get("id"):
    report("COVER SET",requests.post(url,data={"cover":cover["id"],"no_feed_story":"true"},headers=headers,timeout=45))
result=requests.get(url,params={"fields":"id,name,about,description,category,username,cover,picture"},headers=headers,timeout=30)
print("VERIFY",result.status_code,str(result.json()).replace(token,"[redacted]"))
