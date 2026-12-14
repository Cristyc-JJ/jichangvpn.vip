import urllib.request
import ssl
import os
import json

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

os.makedirs("public/brand/airports", exist_ok=True)

slug_map = {
    "bianyuan-jiedian": "bianyuanjiedian.webp",
    "jilianyun": "jilianyun.webp",
    "guangnianti": "guangnianti.webp",
    "sujie": "sujie.webp",
    "kuaili": "kuaili.webp",
    "kexinyun": "kexinyun.webp",
    "yunjiexian": "yunjiexian.webp",
    "dalaoyun": "dalaoyun.webp",
    "huanqiuti": "huanqiuti.webp",
    "shandianshu": "shandianshu.webp",
    "liulianyun": "liulianyun.webp",
    "shenxingjiasu": "shenxingjiasu.webp",
}

with open("data/airports.json", "r", encoding="utf-8") as f:
    airports = json.load(f)

for b in airports:
    slug = b["slug"]
    remote_file = slug_map[slug]
    url = f"https://fanqiangjichang.cc/images/brands/{remote_file}"
    local_path = f"public/brand/airports/{slug}.webp"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15, context=ctx) as resp:
        data = resp.read()
    with open(local_path, "wb") as out:
        out.write(data)
    b["logoUrl"] = f"/brand/airports/{slug}.webp"
    b["logoType"] = "品牌官方 Logo"
    print(f"Downloaded {slug}.webp ({len(data)} bytes)")

with open("data/airports.json", "w", encoding="utf-8") as f:
    json.dump(airports, f, ensure_ascii=False, indent=2)

print("All 12 official logos downloaded and airports.json updated.")
