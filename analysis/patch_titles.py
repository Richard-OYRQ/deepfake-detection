# -*- coding: utf-8 -*-
"""回填本轮（318+）入库清单的标题：按质检报告"通过"行顺序与入库顺序一一对应。"""
import csv
import json
import os

BASE = r"E:\deepfake"
STAGE = os.path.join(BASE, "videos_bilibili_new")
DUPES = {f.rsplit(".", 1)[0] for f in os.listdir(os.path.join(STAGE, "duplicates"))
         if f.lower().endswith(".mp4")}
REJECT = {f.rsplit(".", 1)[0] for f in os.listdir(os.path.join(STAGE, "rejected"))
          if f.lower().endswith(".mp4")}

report = list(csv.DictReader(open(os.path.join(BASE, "data", "bili质检报告.csv"),
                                      encoding="utf-8-sig")))
passed = [r for r in report if r["结论"] == "通过"
          and r["文件"].rsplit(".", 1)[0] not in DUPES]
print(f"质检通过(去重后): {len(passed)}")

man = list(csv.DictReader(open(os.path.join(BASE, "data", "bili新增清单.csv"),
                                    encoding="utf-8-sig")))
new_rows = [r for r in man if int(r["文件名"].rsplit(".", 1)[0]) >= 449]
print(f"新入库行: {len(new_rows)}")

n = min(len(passed), len(new_rows))
for i in range(n):
    new_rows[i]["原标题"] = passed[i]["标题"]
    # URL 从 staging 的 info.json 找回
    stem = passed[i]["文件"].rsplit(".", 1)[0]
    jf = os.path.join(STAGE, stem + ".info.json")
    if os.path.exists(jf):
        try:
            new_rows[i]["URL"] = json.load(open(jf, encoding="utf-8")).get(
                "webpage_url", "")
        except Exception:
            pass

with open(os.path.join(BASE, "data", "bili新增清单.csv"), "w", newline="",
          encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(man[0].keys()))
    w.writeheader()
    w.writerows(man)
print(f"已回填 {n} 行标题+URL")
