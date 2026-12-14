import urllib.request
import re
import ssl
import json

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

urls = [
    ("01", "边缘节点", "https://cristyc.edgenovaaff.cc/#/register?code=WWiIvxL9"),
    ("02", "极连云", "https://vipmjj01.jlyvipaff.com/#/?code=Uc4Y2yl5"),
    ("03", "光年梯", "https://gnt001.gntvipaff.cc/#/?code=5bgItxnH"),
    ("04", "速界", "https://wudaogang.speedworldaff.com/#/register?code=HOJbbjuY"),
    ("05", "快狸", "https://yj2081.kuailiaff.com/#/register?code=531W9eSU"),
    ("06", "可信云", "https://shadow_vps.kosingaff.com/#/register?code=R2ekQaIx"),
    ("07", "云界线", "https://youxia01.yunjiexianaff.com/#/?code=XSJTV7XT"),
    ("08", "大佬云", "https://liu01.dalaoyunaff.com/#/?code=LqIwc3Nf"),
    ("09", "环球梯", "https://123pps01.huanqiutiaff.com/#/?code=1T3PsUTF"),
    ("10", "闪电鼠", "https://eothvip01.shandianshuaff.com/#/?code=EfJpujr9"),
    ("11", "榴莲云", "http://853vip01.liulianyunaff.com/#/?code=cFwn3C3v"),
    ("12", "神行加速", "https://fugui0077.shenxingaff.com/#/?code=5L345JjO"),
]

results = []
for idx, name, url in urls:
    base = url.split("#")[0]
    entry = {"id": idx, "name": name, "registerUrl": url, "baseUrl": base}
    try:
        req = urllib.request.Request(base, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
        with urllib.request.urlopen(req, timeout=10, context=ctx) as resp:
            html = resp.read(32768).decode("utf-8", "ignore")
            t = re.search(r"<title>(.*?)</title>", html, re.S | re.I)
            entry["httpStatus"] = resp.status
            entry["finalUrl"] = resp.geturl()
            entry["htmlTitle"] = t.group(1).strip() if t else ""
            entry["isSpa"] = ("app" in html or "root" in html or "v2board" in html.lower() or "xboard" in html.lower())
    except Exception as e:
        entry["httpStatus"] = None
        entry["error"] = str(e)
    results.append(entry)
    print(f"{idx} {name}: status={entry.get('httpStatus')} title={entry.get('htmlTitle', entry.get('error'))}")

import os
os.makedirs("research", exist_ok=True)
with open("research/brand-url-check.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
