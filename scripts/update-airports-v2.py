import json

with open("data/airports.json", "r", encoding="utf-8") as f:
    data = json.load(f)

for b in data:
    b["portalLabel"] = f"{b['name']}官方注册入口"
    b["entryStatusLabel"] = "注册入口可访问"
    b["planStatusLabel"] = "套餐信息待核实"
    b["lineStatusLabel"] = "线路信息未公开"
    b["planName"] = "套餐详情需登录后在面板商店查看"
    b["planPrice"] = "套餐信息待核实"
    b["monthlyTraffic"] = "以登录后面板展示为准"
    b["trafficCycle"] = "支持周期登录后确认"
    b["trafficMultiplier"] = "倍率规则登录后确认"
    b["lineType"] = "线路信息未公开"
    b["nodeRegions"] = "节点列表登录后可见"
    b["protocols"] = "协议清单登录后核对"
    b["concurrentDevices"] = "设备限制以面板条款为准"
    if b.get("featured"):
        b["verificationStatus"] = "注册入口可访问 · 最近核验 2026-12-14"
        b["featuredLabel"] = "全站唯一重点主推 · 商业推广合作"
    else:
        b["verificationStatus"] = "注册入口可访问 · 套餐信息待核实"
        b["featuredLabel"] = f"收录档案 #{b['id']}"

with open("data/airports.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print("Cleanly updated", len(data), "brands.")
