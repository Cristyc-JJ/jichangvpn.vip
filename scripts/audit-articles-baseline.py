import os
import re
import csv
import glob
import json

os.makedirs("reports", exist_ok=True)

def parse_frontmatter(text):
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", text, re.S)
    if not m:
        return {}, text
    fm_raw, body = m.group(1), m.group(2)
    fm = {}
    for line in fm_raw.splitlines():
        if ":" in line and not line.startswith(" ") and not line.startswith("-"):
            k, v = line.split(":", 1)
            fm[k.strip()] = v.strip().strip('"').strip("'")
    return fm, body

def count_cjk(text):
    # Strip code blocks and markdown links URLs
    clean = re.sub(r"```[\s\S]*?```", "", text)
    clean = re.sub(r"`[^`]*`", "", clean)
    clean = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", clean)
    return len(re.findall(r"[\u4e00-\u9fff]", clean))

files = sorted(glob.glob("content/articles/*.md"))
rows = []
para_map = {}

for f in files:
    slug = os.path.splitext(os.path.basename(f))[0]
    raw = open(f, "r", encoding="utf-8").read()
    fm, body = parse_frontmatter(raw)
    cjk_count = count_cjk(body)
    h2_count = len(re.findall(r"^##\s+", body, re.M))
    h3_count = len(re.findall(r"^###\s+", body, re.M))
    faq_count = len(re.findall(r"^###\s+.*[？?]", body, re.M))
    links = len(re.findall(r"\[[^\]]+\]\(/[^)]+\)", body))
    cat = fm.get("category", "")
    target_min = 8000 if slug == "2026-2027-airport-guide" else (4000 if cat == "客户端教程" else 3000)
    status = "达标" if cjk_count >= target_min else f"不足(需>={target_min})"

    for p in [x.strip() for x in body.split("\n\n") if len(x.strip()) > 40 and not x.strip().startswith("#") and not x.strip().startswith("|")]:
        para_map.setdefault(p, []).append(slug)

    rows.append({
        "slug": slug,
        "url": f"/articles/{slug}/",
        "title": fm.get("title", ""),
        "category": cat,
        "primary_keyword": fm.get("primaryKeyword", ""),
        "cjk_chars": cjk_count,
        "target_min": target_min,
        "status": status,
        "h2_count": h2_count,
        "h3_count": h3_count,
        "faq_count": faq_count,
        "internal_links": links
    })

with open("reports/article-inventory.csv", "w", encoding="utf-8-sig", newline="") as fp:
    w = csv.DictWriter(fp, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

with open("reports/article-length-audit.csv", "w", encoding="utf-8-sig", newline="") as fp:
    w = csv.DictWriter(fp, fieldnames=["slug", "category", "cjk_chars", "target_min", "status"])
    w.writeheader()
    for r in rows:
        w.writerow({k: r[k] for k in ["slug", "category", "cjk_chars", "target_min", "status"]})

dups = [(p[:80], slugs) for p, slugs in para_map.items() if len(slugs) > 1]
with open("reports/duplicate-content-audit.csv", "w", encoding="utf-8-sig", newline="") as fp:
    w = csv.writer(fp)
    w.writerow(["snippet", "occurrences", "slugs"])
    for snip, slugs in dups:
        w.writerow([snip, len(slugs), ";".join(slugs)])

with open("reports/keyword-mapping.csv", "w", encoding="utf-8-sig", newline="") as fp:
    w = csv.writer(fp)
    w.writerow(["url", "title", "primary_keyword", "category"])
    for r in rows:
        w.writerow([r["url"], r["title"], r["primary_keyword"], r["category"]])

short_list = [r for r in rows if "不足" in r["status"]]
print(f"Total articles: {len(rows)}, Under-length: {len(short_list)}, Duplicate paragraphs: {len(dups)}")
for r in rows[:10]:
    print(f"  {r['slug']}: {r['cjk_chars']} CJK chars ({r['status']})")
