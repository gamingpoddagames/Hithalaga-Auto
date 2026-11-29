import hashlib, html, re, json
from pathlib import Path
import requests

def select_music(post, rng):
    history=Path("published.json")
    rows=json.loads(history.read_text()) if history.exists() else []
    recent={x.get("music_id") for x in rows[-90:]}
    local=sorted(p for p in Path("music").glob("*") if p.suffix.lower() in {".mp3",".wav",".m4a",".ogg"})
    for p in rng.sample(local,len(local)):
        ident=hashlib.sha256(p.read_bytes()).hexdigest()
        if ident not in recent:
            return p,ident,""
    queries=["Sinhala pop instrumental","Sri Lankan contemporary pop music","lofi hip hop instrumental","chillhop beat","modern electronic pop instrumental","ambient electronic music","modern acoustic pop instrumental"]
    if any(s in post for s in ("විරහ","තනි","සමුගැනී","කඳුළු")):
        queries=["lofi hip hop instrumental","ambient electronic music","chillhop beat"]+queries
    headers={"User-Agent":"HithalagaEditorial/1.0 (https://github.com/gamingpoddagames/Hithalaga-Auto)"}
    def clean(s):
        return html.unescape(re.sub("<[^>]+>","",s)).strip()
    for q in dict.fromkeys(queries):
        try:
            resp=requests.get("https://commons.wikimedia.org/w/api.php",params={"action":"query","generator":"search","gsrsearch":q+" filetype:audio","gsrnamespace":6,"gsrlimit":25,"prop":"imageinfo","iiprop":"url|mime|extmetadata","format":"json"},headers=headers,timeout=15)
            resp.raise_for_status()
            pages=list(resp.json().get("query",{}).get("pages",{}).values())
            rng.shuffle(pages)
            for page in pages[:20]:
                try:
                    ident="commons:"+str(page["pageid"])
                    if ident in recent: continue
                    info=page["imageinfo"][0]; meta=info["extmetadata"]
                    lic=meta.get("LicenseShortName",{}).get("value","")
                    if lic not in ("CC0","Public domain","CC BY 4.0","CC BY 3.0","CC BY 2.0"): continue
                    if info.get("mime") not in ("audio/ogg","audio/mpeg","audio/wav","audio/flac","application/ogg"): continue
                    desc=clean(meta.get("ImageDescription",{}).get("value",""))
                    title=page["title"]
                    # Avoid spoken recordings and ambiguous nonmusic sound files.
                    combined=(title+" "+desc).lower()
                    if not any(x in combined for x in ("lofi","lo-fi","chillhop","hip hop","hip-hop","electronic","pop music","pop instrumental","synthwave","ambient","modern pop")): continue
                    if any(x in combined for x in ("traditional","classical","folk","antique","historical","wax cylinder","gramophone","78 rpm","orchestra","national anthem")): continue
                    dates=meta.get("DateTimeOriginal",{}).get("value","")
                    years=re.findall(r"\\b(?:19\\d{2}|20\\d{2})\\b",dates)
                    if years and int(years[0])<2015: continue
                    if any(x in combined for x in ("pronunciation","speech","interview","national anthem","copyrighted","fair use")): continue
                    a=requests.get(info["url"],headers=headers,timeout=30)
                    a.raise_for_status()
                    if len(a.content)>25000000 or len(a.content)<10000: continue
                    path=Path("external_music.audio")
                    path.write_bytes(a.content)
                    import subprocess
                    probe=subprocess.run(["ffprobe","-v","error","-select_streams","a:0","-show_entries","format=duration","-of","default=nw=1:nk=1",str(path)],capture_output=True,text=True)
                    if probe.returncode or float(probe.stdout.strip())<12: continue
                    credit=f'Music: {title.removeprefix("File:")} | {clean(meta.get("Artist",{}).get("value","Unknown"))} | {lic} | {info.get("descriptionurl","")} {meta.get("LicenseUrl",{}).get("value","")} | Excerpt.'
                    print("Modern music selected:",title,lic)
                    return path,ident,credit
                except Exception: continue
        except Exception: continue
    raise RuntimeError("No new licensed external music found; skipping reel rather than reusing synthetic backing")
