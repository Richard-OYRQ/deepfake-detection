# -*- coding: utf-8 -*-
"""从划分结果中剔除缓存不完整的视频（364.mp4），不改变训练池行序（保住编号映射）。"""
import csv
import os

BASE = r"E:\deepfake"
SPLIT = os.path.join(BASE, "data", "划分结果.csv")
BAD = {"364.mp4"}

rows = list(csv.DictReader(open(SPLIT, encoding="utf-8-sig")))
kept = [r for r in rows if r["文件名"] not in BAD]
dropped = len(rows) - len(kept)
with open(SPLIT, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(kept)
print(f"剔除 {dropped} 行（{BAD}），剩余 {len(kept)} 行")
