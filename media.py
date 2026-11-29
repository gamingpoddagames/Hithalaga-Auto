import hashlib, random, math, subprocess, os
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
    background=im.copy()
    top=h//2-len(lines)*48
    d.rounded_rectangle((75,top-65,1005,top+len(lines)*96+45),radius=48,fill=a)
    for i,line in enumerate(lines):
        d.text((w//2,top+i*96),line,font=font,anchor="mt",fill="white")
    d.text((w//2,h-250 if video else h-155),"හිත ළඟ",font=small,anchor="mm",fill="white")
    im.save("post.jpg",quality=94)
    if video:
        # Keep the words in the centre, independently animated over the scene.
        bd=ImageDraw.Draw(background)
        bd.text((w//2,h-250),"හිත ළඟ",font=small,anchor="mm",fill="white")
        background.save("scene.jpg",quality=94)
        overlay=Image.new("RGBA",(w,h),(0,0,0,0))
        od=ImageDraw.Draw(overlay)
        od.rounded_rectangle((75,top-65,1005,top+len(lines)*96+45),radius=48,fill=(*a,185))
        for i,line in enumerate(lines):
            od.text((w//2,top+i*96),line,font=font,anchor="mt",fill=(255,248,235,255),stroke_width=1,stroke_fill=(30,20,40,255))
        overlay.save("words.png")
        cmd=["ffmpeg","-y","-filter_complex_threads","1","-loop","1","-framerate","25","-i","scene.jpg","-loop","1","-framerate","25","-i","words.png"]
        tracks=sorted(p for p in Path("music").glob("*") if p.suffix.lower() in {".mp3",".wav",".m4a"})
        # Prefer cleared tracks; otherwise synthesize an original instrumental.
        if not tracks:
            from original_music import make_music
            tracks=[make_music(Path("original_backing.wav"),post)]
        if tracks:
            cmd += ["-stream_loop","-1","-i",str(rng.choice(tracks))]
        graph="[0:v]scale=1080:1920,setsar=1[bg];[1:v]format=rgba,fade=t=in:st=0.5:d=1:alpha=1,fade=t=out:st=10.5:d=1:alpha=1[txt];[bg][txt]overlay=x=0:y='if(lt(t,1.5),80*(1-min(t/1.5,1)),if(gt(t,10.5),-50*(t-10.5),0))':format=auto[v]"
        cmd += ["-filter_complex",graph,"-map","[v]"]
        if tracks:
            cmd += ["-map","2:a:0","-af","volume=0.8,afade=t=in:d=0.5,afade=t=out:st=11:d=1","-c:a","aac","-b:a","160k"]
        else:
            cmd += ["-an"]
        cmd += ["-t","12","-c:v","libx264","-threads","2","-pix_fmt","yuv420p","-movflags","+faststart","reel.mp4"]
        subprocess.run(cmd,check=True)
        return Path("reel.mp4")
    return Path("post.jpg")
