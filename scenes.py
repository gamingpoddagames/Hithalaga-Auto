import io, re, html, hashlib, json
import requests
from PIL import Image, ImageOps, ImageEnhance
from pathlib import Path

def scene(post, size, rng, *, credit_free=False):
    history=Path("published.json")
    records=json.loads(history.read_text(encoding="utf-8")) if history.exists() else []
    used_ids={r.get("background_id") for r in records if isinstance(r,dict)}
    used_hashes={r.get("background_sha256") for r in records if isinstance(r,dict)}
    used_sources={r.get("background_source") for r in records if isinstance(r,dict)}
    groups=[
      (("වැස්","කුඩ"),["rain umbrella couple","rain Sri Lanka"]),
      (("මුහුද","හිරු"),["Sri Lanka beach sunset","Mirissa sunset"]),
      (("දුම්රිය","කඳු"),["Nine Arch Bridge Ella","Sri Lanka hill country train"]),
      (("තේ වත්ත",),["Sri Lanka tea plantation Nuwara Eliya"]),
      (("වැව",),["Gregory Lake Nuwara Eliya","Sri Lanka lake sunset"]),
      (("මල්",),["Sri Lanka flowers garden"]),
      (("තනි","සමුගැනී","විරහ"),["Sri Lanka misty road","Horton Plains mist"]),
      (("ලිපි",),["handwritten letter flower"]),
      (("තරු",),["Sri Lanka night sky"])
    ]
    queries=next((q for words,q in groups if any(k in post for k in words)),["couple silhouette sunset","Sri Lanka beach sunset","Ella Sri Lanka landscape"])
    queries=list(dict.fromkeys(queries + ['Sri Lanka romantic landscape', 'Sri Lanka botanical garden', 'Sri Lanka coastal scenery', 'Sri Lanka mountains landscape', 'Sri Lanka waterfall', 'Sri Lanka sunset']))
    # Keep relevant queries first; expand to a much larger fresh-photo pool.
    extra = ["Sri Lanka tropical forest", "Sri Lanka scenic countryside", "Sri Lanka lotus flowers", "Sri Lanka misty mountains", "Sri Lanka sunrise", "Sri Lanka palm beach", "Sri Lanka river landscape", "Sri Lanka railway landscape", "Sri Lanka cloudy sky", "Sri Lanka birds sunset", "romantic flower garden", "roses morning dew", "moonlit landscape", "rain on flowers", "couple silhouette", "sunset ocean waves", "quiet forest path", "misty lake"]
    rng.shuffle(extra)
    queries=list(dict.fromkeys(queries+extra))
    headers={"User-Agent":"HithalagaEditorial/1.0 (https://github.com/gamingpoddagames/Hithalaga-Auto)"}
    def clean(s):
        return html.unescape(re.sub("<[^>]+>","",s)).strip()
    for q, offset in [(q, offset) for offset in (0, 50, 100, 150, 200) for q in queries]:
        try:
            data=requests.get("https://commons.wikimedia.org/w/api.php",params={"action":"query","generator":"search","gsrsearch":q+" filetype:bitmap","gsrnamespace":6,"gsrlimit":50,"gsroffset":offset,"prop":"imageinfo","iiprop":"url|mime|extmetadata","iiurlwidth":1400,"format":"json"},headers=headers,timeout=20)
            data.raise_for_status()
            pages=list(data.json().get("query",{}).get("pages",{}).values())
            rng.shuffle(pages)
            for p in pages:
                try:
                    info=p["imageinfo"][0]; meta=info["extmetadata"]
                    license=meta.get("LicenseShortName",{}).get("value","")
                    if license not in ("CC0","Public domain","CC BY 4.0","CC BY 3.0","CC BY 2.0"): continue
                    if credit_free and license not in ("CC0","Public domain"): continue
                    if info.get("mime") not in ("image/jpeg","image/png"): continue
                    source=info.get("descriptionurl","")
                    background_id="commons:"+str(p["pageid"])
                    if background_id in used_ids or source in used_sources: continue
                    url=info.get("thumburl") or info["url"]
                    response=requests.get(url,headers=headers,timeout=25)
                    response.raise_for_status()
                    if len(response.content)>20000000: continue
                    digest=hashlib.sha256(response.content).hexdigest()
                    if digest in used_hashes: continue
                    img=Image.open(io.BytesIO(response.content)).convert("RGB")
                    if min(img.size)<600: continue
                    img=ImageOps.fit(img,size,method=Image.Resampling.LANCZOS)
                    img=ImageEnhance.Color(img).enhance(1.35)
                    img=ImageEnhance.Contrast(img).enhance(1.10)
                    author=clean(meta.get("Artist",{}).get("value","Unknown"))
                    source=info.get("descriptionurl","")
                    license_url=meta.get("LicenseUrl",{}).get("value","")
                    Path("image-credit.txt").write_text(f"Photo: {author} | {license} | {source} {license_url} | Cropped, colour graded, text overlay.",encoding="utf-8")
                    Path("background-receipt.json").write_text(json.dumps({"background_id":background_id,"background_sha256":digest,"background_source":source}),encoding="utf-8")
                    print("Selected unique photo:",p["title"],background_id)
                    return img
                except Exception: continue
        except Exception: continue
    # Independent web source: Openverse indexes openly licensed photographs.
    for q in queries:
        for page in (1, 2, 3):
            try:
                data=requests.get("https://api.openverse.org/v1/images/",params={"q":q,"page":page,"page_size":20,"license":"cc0,pdm" if credit_free else "cc0,pdm,by","category":"photograph","mature":"false"},headers=headers,timeout=15)
                data.raise_for_status()
                items=data.json().get("results",[])
                rng.shuffle(items)
                for p in items:
                    try:
                        lic=p.get("license","")
                        if lic not in (("cc0","pdm") if credit_free else ("cc0","pdm","by")): continue
                        source=p.get("foreign_landing_url") or p.get("url","")
                        background_id="openverse:"+str(p["id"])
                        if background_id in used_ids or source in used_sources: continue
                        response=requests.get(p["url"],headers=headers,timeout=15)
                        response.raise_for_status()
                        if len(response.content)>20000000: continue
                        digest=hashlib.sha256(response.content).hexdigest()
                        if digest in used_hashes: continue
                        img=Image.open(io.BytesIO(response.content)).convert("RGB")
                        if min(img.size)<600: continue
                        img=ImageOps.fit(img,size,method=Image.Resampling.LANCZOS)
                        img=ImageEnhance.Color(img).enhance(1.35)
                        img=ImageEnhance.Contrast(img).enhance(1.10)
                        Path("image-credit.txt").write_text(f"Photo: {p.get('creator') or 'Unknown'} | {lic} | {source} {p.get('license_url') or ''} | Cropped, colour graded, text overlay.",encoding="utf-8")
                        Path("background-receipt.json").write_text(json.dumps({"background_id":background_id,"background_sha256":digest,"background_source":source}),encoding="utf-8")
                        print("Selected unique Openverse photo:",background_id)
                        return img
                    except Exception: continue
                if not items: break
            except Exception: break
    raise RuntimeError("Fresh web photo sources unavailable or exhausted; next scheduled run will retry")
