# -*- coding: utf-8 -*-
"""M2+ 数据入库：把 bili训练入库清单.csv（新 B站真实）追加到训练池清单.csv 末尾。
必须追加在末尾——m1_split 按行序编号，旧行编号不变则旧缓存全部有效。"""
import csv
import os

BASE = r"E:\deepfake"
DATA = os.path.join(BASE, "data")
POOL = os.path.join(DATA, "训练池清单.csv")
NEW = os.path.join(DATA, "bili训练入库清单.csv")

pool = list(csv.DictReader(open(POOL, encoding="utf-8-sig")))
existing = {(r["来源"], r["文件名"]) for r in pool}   # 跨目录同名不视为重复
n_add = 0
for r in csv.DictReader(open(NEW, encoding="utf-8-sig")):
    if (r["来源"], r["文件名"]) in existing:
        print(f"已在池中，跳过: {r['文件名']}")
        continue
    pool.append(r)
    n_add += 1

with open(POOL, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(pool[0].keys()))
    w.writeheader()
    w.writerows(pool)
print(f"训练池: {len(pool)} 条（新增 {n_add}）")
