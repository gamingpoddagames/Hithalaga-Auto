import hashlib, random, math, subprocess, os
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

def brand_background(im, fontpath, rng, top, bottom):
    w,h=im.size
    layer=Image.new("RGBA",(w,h),(0,0,0,0))
    # Low-opacity diagonal marks are baked into the photograph, not an opaque box.
    font=ImageFont.truetype(fontpath,44)
    mark=Image.new("RGBA",(240,90),(0,0,0,0))
    md=ImageDraw.Draw(mark)
    md.text((120,45),"හිත ළඟ",font=font,anchor="mm",fill=(255,255,255,60),stroke_width=1,stroke_fill=(15,10,25,48))
    mark=mark.rotate(24,resample=Image.Resampling.BICUBIC,expand=True)
    for row,y in enumerate(range(150,h-180,300)):
        for x in range(95+(row%2)*155,w-100,330):
            if top-85 < y < bottom+85:
                continue
            xx=x+rng.randint(-22,22)
            yy=y+rng.randint(-20,20)
            layer.alpha_composite(mark,(xx-mark.width//2,yy-mark.height//2))
    return Image.alpha_composite(im.convert("RGBA"),layer).convert("RGB")

def render(post, video=False, story=False):
    rng = random.Random(int(hashlib.sha256(post.encode()).hexdigest(),16))
    w,h = (1080,1920) if video or story else (1080,1350)
    palettes = [((31,24,67),(232,136,153)),((18,47,68),(239,174,135)),((58,22,49),(180,103,164)),((22,62,61),(211,166,130))]
    a,b = rng.choice(palettes)
    from scenes import scene
    im=scene(post,(w,h),rng,credit_free=story)
    d=ImageDraw.Draw(im)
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
    im=brand_background(im,fontpath,rng,top-65,top+len(lines)*96+45)
    background=im.copy()
    glass=Image.new("RGBA",(w,h))
    gd=ImageDraw.Draw(glass)
    gd.rounded_rectangle((75,top-65,1005,top+len(lines)*96+45),radius=48,fill=(*a,175),outline=(255,211,159,220),width=3)
    im=Image.alpha_composite(im.convert("RGBA"),glass).convert("RGB")
    d=ImageDraw.Draw(im)
    for i,line in enumerate(lines):
        d.text((w//2,top+i*96),line,font=font,anchor="mt",fill=(255,245,205),stroke_width=2,stroke_fill=(30,20,40))
    d.text((w//2,h-290 if story else (h-250 if video else h-155)),"හිත ළඟ",font=small,anchor="mm",fill="white",stroke_width=2,stroke_fill=(30,20,40))
    if story:
        im.save("story.jpg",quality=94)
        return Path("story.jpg")
    im.save("post.jpg",quality=94)
    if video:
        # Keep the words in the centre, independently animated over the scene.
        bd=ImageDraw.Draw(background)
        bd.text((w//2,h-250),"හිත ළඟ",font=small,anchor="mm",fill="white")
        background.save("scene.jpg",quality=94)
        overlay=Image.new("RGBA",(w,h),(0,0,0,0))
        od=ImageDraw.Draw(overlay)
        od.rounded_rectangle((75,top-65,1005,top+len(lines)*96+45),radius=48,fill=(*a,165),outline=(255,211,159,220),width=3)
        for i,line in enumerate(lines):
            od.text((w//2,top+i*96),line,font=font,anchor="mt",fill=(255,248,235,255),stroke_width=1,stroke_fill=(30,20,40,255))
        overlay.save("words.png")
        cmd=["ffmpeg","-y","-filter_complex_threads","1","-loop","1","-framerate","25","-i","scene.jpg","-loop","1","-framerate","25","-i","words.png"]
        from music_source import select_music
        track, music_id, music_credit = select_music(post,rng)
        Path("music-id.txt").write_text(music_id,encoding="utf-8")
        Path("music-credit.txt").write_text(music_credit,encoding="utf-8")
        tracks=[track]
        cmd += ["-stream_loop","-1","-i",str(track)]
        graph="[0:v]scale=2160:3840,zoompan=z=\'1+0.00018*on\':x=\'iw/2-iw/zoom/2\':y=\'ih/2-ih/zoom/2\':d=1:s=1080x1920:fps=25,setsar=1[bg];[1:v]format=rgba,fade=t=in:st=0.5:d=1:alpha=1,fade=t=out:st=10.5:d=1:alpha=1[txt];[bg][txt]overlay=x=0:y='if(lt(t,1.5),80*(1-min(t/1.5,1)),if(gt(t,10.5),-50*(t-10.5),0))':format=auto[v]"
        cmd += ["-filter_complex",graph,"-map","[v]"]
        if tracks:
            cmd += ["-map","2:a:0","-af","volume=0.8,afade=t=in:d=0.5,afade=t=out:st=11:d=1","-c:a","aac","-ar","44100","-b:a","160k"]
        else:
            cmd += ["-an"]
        cmd += ["-t","12","-c:v","libx264","-threads","2","-pix_fmt","yuv420p","-movflags","+faststart","reel.mp4"]
        subprocess.run(cmd,check=True)
        return Path("reel.mp4")
    return Path("post.jpg")
