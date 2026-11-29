# -*- coding: utf-8 -*-
"""剧集清洗·修正版：雍正王朝精讲合集实际为 536~654（119条）。
重建考卷3（彻底剔除剧集后重采样）并生成划分剔除集合。"""
import csv
import os
import random

BASE = r"E:\deepfake"
DATA = os.path.join(BASE, "data")
DRAMA = {f"{n}.mp4" for n in range(536, 655)}   # 536~654 全部为雍正王朝精讲
SEED = 42

# 上一次误补的21条与误删的21条（从运行输出记录还原）
BAD_REPL = ['675.mp4', '553.mp4', '502.mp4', '432.mp4', '503.mp4', '382.mp4',
            '297.mp4', '683.mp4', '467.mp4', '494.mp4', '420.mp4', '321.mp4',
            '324.mp4', '410.mp4', '312.mp4', '372.mp4', '387.mp4', '679.mp4',
            '496.mp4', '659.mp4', '343.mp4']
REMOVED = ['653.mp4', '562.mp4', '563.mp4', '638.mp4', '616.mp4', '640.mp4',
           '631.mp4', '651.mp4', '581.mp4', '625.mp4', '615.mp4', '619.mp4',
           '570.mp4', '566.mp4', '599.mp4', '635.mp4', '575.mp4', '629.mp4',
           '617.mp4', '576.mp4', '605.mp4']

cur = list(csv.DictReader(open(os.path.join(DATA, "第三考试卷清单.csv"),
                                   encoding="utf-8-sig")))
# 还原原始考卷3（100条）
orig = [r for r in cur if r["文件名"] not in BAD_REPL]
orig += [{"来源": "videos", "文件名": n, "标签": "real", "家族": "真实(中文)"}
         for n in REMOVED]
assert len(orig) == 100, f"还原失败: {len(orig)}"

# 剔除全部剧集
e3_clean = [r for r in orig if r["文件名"] not in DRAMA]
n_drama = len(orig) - len(e3_clean)

# 从真·干净池补样
pool = list(csv.DictReader(open(os.path.join(DATA, "训练池清单.csv"),
                                   encoding="utf-8-sig")))
e3_names = {r["文件名"] for r in orig}
clean_pool = [r for r in pool
              if r["家族"] == "真实(中文)"
              and r["文件名"] not in DRAMA
              and r["文件名"] not in e3_names]
random.seed(SEED)
repl = random.sample(clean_pool, n_drama)
new_e3 = e3_clean + repl
with open(os.path.join(DATA, "第三考试卷清单.csv"), "w", newline="",
          encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(orig[0].keys()))
    w.writeheader()
    w.writerows(new_e3)
print(f"考卷3重建: 剔除剧集 {n_drama} 条, 补入 {len(repl)} 条 -> {len(new_e3)} 条", flush=True)
print(f"  补入: {[r['文件名'] for r in repl]}", flush=True)
print(f"  补入中混入剧集: {[r['文件名'] for r in repl if r['文件名'] in DRAMA]}", flush=True)

# 划分剔除集合
pool_drama = {r["文件名"] for r in pool if r["文件名"] in DRAMA}
drop_set = pool_drama | {r["文件名"] for r in repl}
with open(os.path.join(DATA, "清洗剔除清单.csv"), "w", newline="",
          encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["文件名", "原因"])
    w.writeheader()
    for n in sorted(pool_drama):
        w.writerow({"文件名": n, "原因": "剧集(雍正王朝精讲)"})
    for n in sorted(r["文件名"] for r in repl):
        w.writerow({"文件名": n, "原因": "转入考卷3"})
print(f"划分剔除: {len(drop_set)} 条（池内剧集 {len(pool_drama)} + 考卷3新成员 {len(repl)}）",
      flush=True)
