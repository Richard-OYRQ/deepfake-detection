# -*- coding: utf-8 -*-
"""剧集清洗：①训练池剔除《雍正王朝》段(555-654)97条（划分结果剔除，编号缓存不动）
②考卷3换血：21条剧集剔除，从干净池随机补21条(seed=42)
③扫描records标题，报告其他疑似剧集（供人工复核，不自动删）"""
import csv
import json
import os
import random

BASE = r"E:\deepfake"
DATA = os.path.join(BASE, "data")
RECORDS = os.path.join(BASE, "videos_bilibili_new", "records")

DRAMA_RANGE = {f"{n}.mp4" for n in range(555, 655)}   # 用户抽查确认：雍正王朝精讲合集
SEED = 42

pool = list(csv.DictReader(open(os.path.join(DATA, "训练池清单.csv"), encoding="utf-8-sig")))
e3 = list(csv.DictReader(open(os.path.join(DATA, "第三考试卷清单.csv"), encoding="utf-8-sig")))

# 1) 考卷3换血
e3_names = {r["文件名"] for r in e3}
e3_drama = e3_names & DRAMA_RANGE
e3_clean = [r for r in e3 if r["文件名"] not in DRAMA_RANGE]
cn_pool = [r for r in pool if r["家族"] == "真实(中文)"]
clean_cn = [r for r in cn_pool
            if r["文件名"] not in DRAMA_RANGE and r["文件名"] not in e3_names]
random.seed(SEED)
replacements = random.sample(clean_cn, len(e3_drama))
new_e3 = e3_clean + replacements
with open(os.path.join(DATA, "第三考试卷清单.csv"), "w", newline="",
          encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(e3[0].keys()))
    w.writeheader()
    w.writerows(new_e3)
print(f"考卷3: 剔除剧集 {len(e3_drama)} 条, 补入 {len(replacements)} 条 -> {len(new_e3)} 条",
      flush=True)
print(f"  补入样本: {[r['文件名'] for r in replacements]}", flush=True)

# 2) 待剔除集合（划分结果用）：池内剧集 + 新进考卷3的21条（不再参与训练）
pool_drama = {r["文件名"] for r in pool if r["文件名"] in DRAMA_RANGE}
drop_set = pool_drama | {r["文件名"] for r in replacements}
print(f"划分结果待剔除: {len(drop_set)} 条（池内剧集 {len(pool_drama)} + 考卷3新成员 {len(replacements)}）",
      flush=True)
with open(os.path.join(DATA, "清洗剔除清单.csv"), "w", newline="",
          encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["文件名", "原因"])
    w.writeheader()
    w.writerows([{"文件名": n, "原因": "剧集(雍正王朝精讲)"} for n in sorted(pool_drama)])
    w.writerows([{"文件名": n, "原因": "转入考卷3"} for n in sorted(r["文件名"] for r in replacements)])

# 3) 其他疑似剧集扫描（仅报告）
SUS = ["精讲", "说剧", "剧集", "连续剧", "电视剧", "全剧", "解说", "剧透"]
suspects = []
if os.path.isdir(RECORDS):
    for fn in os.listdir(RECORDS):
        if not fn.endswith(".info.json"):
            continue
        try:
            j = json.load(open(os.path.join(RECORDS, fn), encoding="utf-8"))
        except Exception:
            continue
        t = (j.get("title") or "") + "|" + (j.get("uploader") or "")
        if any(k in t for k in SUS):
            suspects.append((fn.replace(".info.json", ""), t[:80]))
print(f"其他疑似剧集类（标题命中）: {len(suspects)} 条", flush=True)
for s in sorted(suspects):
    print(f"  {s[0]}  {s[1]}", flush=True)
