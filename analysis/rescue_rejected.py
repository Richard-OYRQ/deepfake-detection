# -*- coding: utf-8 -*-
"""捞回误淘汰视频：放宽标准后回迁 staging 并重新质检入库。
规则（2026-11-21 放宽后）：1080p(高度>=1072) + 检脸>=2/4 + 时长<=3600s + 标题过滤。
"""
import csv
import json
import os
import sys

BASE = r"E:\deepfake"
STAGE = os.path.join(BASE, "videos_bilibili_new")
REJECT = os.path.join(STAGE, "rejected")
EXCLUDE_TITLE = ["AI", "人工智能", "数字人", "虚拟人", "动画", "动漫", "游戏",
                 "影视", "剪辑", "混剪", "预告", "二次元", "手书", "翻唱",
                 "鬼畜", "电影", "电视剧", "解说", "动画片", "CG", "3D"]

rows = list(csv.DictReader(open(os.path.join(BASE, "data", "bili质检报告.csv"),
                                   encoding="utf-8-sig")))
rescued = 0
for r in rows:
    if r["结论"] == "通过" or not r["结论"].startswith("淘汰"):
        continue
    fn = r["文件"]
    src = os.path.join(REJECT, fn)
    if not os.path.exists(src):
        continue
    w, h = (int(x) for x in r["分辨率"].split("x"))
    faces = int(r["检脸"].split("/")[0])
    dur = float(r["时长s"])
    title = r["标题"]
    bad = []
    if h < 1072:
        bad.append(f"{w}x{h}")
    if faces < 2:
        bad.append(f"检脸{faces}/4")
    if not (15 <= dur <= 3600):
        bad.append(f"时长{dur:.0f}s")
    if title and any(x.lower() in title.lower() for x in EXCLUDE_TITLE):
        bad.append("标题")
    if bad:
        r["结论"] = "淘汰:" + ";".join(bad)
        continue
    os.replace(src, os.path.join(STAGE, fn))
    r["结论"] = "通过(放宽)"
    rescued += 1
    print(f"捞回: {fn} ({r['标题'][:30]})", flush=True)

with open(os.path.join(BASE, "data", "bili质检报告.csv"), "w", newline="",
          encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
print(f"捞回 {rescued} 条", flush=True)
