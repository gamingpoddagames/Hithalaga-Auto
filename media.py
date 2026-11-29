import hashlib, random, math, subprocess
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

def render(post, video=False):
    rng = random.Random(int(hashlib.sha256(post.encode()).hexdigest(),16))
    w,h = (1080,1920) if video else (1080,1350)
    palettes = [((31,24,67),(232,136,153)),((18,47,68),(239,174,135)),((58,22,49),(180,103,164)),((22,62,61),(211,166,130))]
    a,b = rng.choice(palettes)
    im=Image.new("RGB",(w,h))
    d=ImageDraw.Draw(im)
    for y in range(h):
        t=y/(h-1)
        d.line((0,y,w,y),fill=tuple(int(x*(1-t)+z*t) for x,z in zip(a,b)))
    for _ in range(55):
        x,y=rng.randrange(w),rng.randrange(h)
        s=rng.randrange(2,9)
        d.ellipse((x,y,x+s,y+s),fill=(255,222,206))
    d.ellipse((750,110,910,270),fill=(255,218,190))
    for x in range(-100,1200,100):
        y=int(h*.87+rng.randrange(-65,65))
        d.polygon([(x,h),(x+130,y),(x+300,h)],fill=a)
    fontpath="/usr/share/fonts/truetype/noto/NotoSansSinhala-Regular.ttf"
    font=ImageFont.truetype(fontpath,58)
    small=ImageFont.truetype(fontpath,42)
    lines=[]; line=""
    for word in post.split():
        candidate=(line+" "+word).strip()
        if d.textlength(candidate,font=font)>850 and line:
            lines.append(line);line=word
        else: line=candidate
    if line: lines.append(line)
    top=h//2-len(lines)*48
    d.rounded_rectangle((75,top-65,1005,top+len(lines)*96+45),radius=48,fill=a)
    for i,line in enumerate(lines):
        d.text((w//2,top+i*96),line,font=font,anchor="mt",fill="white")
    d.text((w//2,h-155),"හිත ළඟ",font=small,anchor="mm",fill="white")
    im.save("post.jpg",quality=94)
    if video:
        subprocess.run(["ffmpeg","-y","-loop","1","-i","post.jpg","-vf","zoompan=z='min(zoom+0.0005,1.08)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=300:s=1080x1920:fps=25,fade=t=in:d=0.6,fade=t=out:st=11.4:d=0.6","-t","12","-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart","reel.mp4"],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        return Path("reel.mp4")
    return Path("post.jpg")
