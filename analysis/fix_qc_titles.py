# -*- coding: utf-8 -*-
"""回填质检报告缺失的标题：按 stem 从 staging/rejected 的 info.json 读取。"""
import csv
import json
import os

BASE = r"E:\deepfake"
STAGE = os.path.join(BASE, "videos_bilibili_new")
REJECT = os.path.join(STAGE, "rejected")
CSV = os.path.join(BASE, "data", "bili质检报告.csv")


def title_of(fn):
    stem = fn.rsplit(".", 1)[0]
    for d in (STAGE, REJECT):
        jf = os.path.join(d, stem + ".info.json")
        if os.path.exists(jf):
            try:
                return json.load(open(jf, encoding="utf-8")).get("title", "")
            except Exception:
                return ""
    return ""


rows = list(csv.DictReader(open(CSV, encoding="utf-8-sig")))
for r in rows:
    r["标题"] = title_of(r["文件"])[:40]
with open(CSV, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
print(f"已回填 {len(rows)} 行标题")
