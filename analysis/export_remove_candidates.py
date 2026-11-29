# -*- coding: utf-8 -*-
"""导出多脸扫描的待剔除候选清单：疑似无人脸14条 + 高脸数(≥6)29条。"""
import csv
import os

BASE = r"E:\deepfake"
SRC = os.path.join(BASE, "data", "多脸扫描报告.csv")
OUT = os.path.join(BASE, "data", "待剔除候选清单.csv")

rows = list(csv.DictReader(open(SRC, encoding="utf-8-sig")))
cands = []
for r in rows:
    if r["判定"] == "疑似无人脸":
        cands.append({**r, "建议处置": "剔除（抽帧检不到脸）"})
    elif int(r["最多脸数"]) >= 6:
        cands.append({**r, "建议处置": "剔除（疑似剧集/群像）"})

fields = ["文件名", "分辨率", "多脸帧", "最多脸数", "无人脸帧", "判定", "建议处置"]
with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for c in cands:
        w.writerow({k: c[k] for k in fields})
print(f"已导出 {len(cands)} 条 -> {OUT}")
