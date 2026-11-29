# -*- coding: utf-8 -*-
"""剧集清洗·终版：剔除键 = (来源=videos, 文件名∈536-654) + 考卷3新成员(25条)。
外部_real 的同名文件不受影响。随后重划分并从划分结果剔除，不碰训练池行序。"""
import csv
import os
import subprocess
import sys

BASE = r"E:\deepfake"
DATA = os.path.join(BASE, "data")
DRAMA = {f"{n}.mp4" for n in range(536, 655)}

pool = list(csv.DictReader(open(os.path.join(DATA, "训练池清单.csv"),
                                   encoding="utf-8-sig")))
e3 = list(csv.DictReader(open(os.path.join(DATA, "第三考试卷清单.csv"),
                                  encoding="utf-8-sig")))

cn_videos_drama = [r for r in pool
                   if r["家族"] == "真实(中文)" and r["来源"] == "videos"
                   and r["文件名"] in DRAMA]
e3_new_members = [r["文件名"] for r in e3 if r["来源"] == "videos"]
drop_keys = {(r["来源"], r["文件名"]) for r in cn_videos_drama} | \
            {("videos", n) for n in e3_new_members}
print(f"剔除键: 池内CN剧集 {len(cn_videos_drama)} + 考卷3新成员 {len(e3_new_members)} "
      f"= {len(drop_keys)}", flush=True)

with open(os.path.join(DATA, "清洗剔除清单.csv"), "w", newline="",
          encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["来源", "文件名", "原因"])
    w.writeheader()
    for r in sorted(cn_videos_drama, key=lambda x: x["文件名"]):
        w.writerow({"来源": "videos", "文件名": r["文件名"], "原因": "剧集(雍正王朝精讲)"})
    for n in sorted(e3_new_members):
        w.writerow({"来源": "videos", "文件名": n, "原因": "转入考卷3"})

# 重划分（编号按训练池行序，池未改行序 → 缓存全部有效）
subprocess.run([sys.executable, os.path.join(BASE, "training", "m1_split.py")],
               check=True)

# 从划分结果剔除
split = list(csv.DictReader(open(os.path.join(DATA, "划分结果.csv"),
                                    encoding="utf-8-sig")))
kept = [r for r in split if (r["来源"], r["文件名"]) not in drop_keys]
print(f"划分结果剔除 {len(split) - len(kept)} 行 -> 剩余 {len(kept)} 行", flush=True)
with open(os.path.join(DATA, "划分结果.csv"), "w", newline="",
          encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(split[0].keys()))
    w.writeheader()
    w.writerows(kept)

# 核对：真实(中文)在各划分中的数量
from collections import Counter
c = Counter(r["划分"] for r in kept if r["家族"] == "真实(中文)")
print(f"真实(中文)划分后: train {c.get('train', 0)} / val {c.get('val', 0)} / "
      f"test {c.get('test', 0)}", flush=True)
