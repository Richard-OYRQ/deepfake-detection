# -*- coding: utf-8 -*-
"""第四考卷（CHN-DF低清中文压力卷 400 条）建卷脚本（2026-12-27）。
设计：真 200（2000 条官方真实中随机抽）+ 伪 200（4 个纯视觉方法各 50：
fomm/fsgan/simswap/motion-cos；tts 与纯音频篡改按官方元数据排除，与 M14 入池同口径）。
冻结原则：抽定即冻结，不参与任何训练；将来 CHN-DF 若再入池，本卷 400 条必须排除。
seed=202612274（与入池 seed 20261227 区分，避免抽样重叠）。
输出：data/第四考试卷清单.csv（列同第三考试卷清单）；防污染校验打印。"""
import csv
import os
import random

import cv2

BASE = r"E:\DeepFake"
CHN = os.path.join(BASE, "data_ingest", "CHN-DF")
OUT = os.path.join(BASE, "data", "第四考试卷清单.csv")
SEED = 202612274
rng = random.Random(SEED)

METHODS = ["fomm", "fsgan", "simswap", "motion-cos"]


def probe_wh(sub, fname):
    cap = cv2.VideoCapture(os.path.join(CHN, sub, fname))
    if not cap.isOpened():
        cap.release()
        return None
    ok, frame = cap.read()
    cap.release()
    if not ok:
        return None
    h, w = frame.shape[:2]
    return w, h


def tier_of(h, w):
    return "1080p+" if h >= 1080 else "720p" if h >= 720 else "480p" if h >= 480 else "低清"


def mbsize(sub, fname):
    return round(os.path.getsize(os.path.join(CHN, sub, fname)) / 1048576, 2)


# ---------------- 1) 选样 ----------------
real_all = sorted(os.listdir(os.path.join(CHN, "real")))
fake_all = sorted(os.listdir(os.path.join(CHN, "fake")))
assert len(real_all) == 2000
by_method = {m: [f for f in fake_all if m in f] for m in METHODS}
for m, fs in by_method.items():
    assert len(fs) >= 50, f"{m} 仅 {len(fs)} 条，不足50"
real_picks = rng.sample(real_all, 200)
fake_picks = []
for m in METHODS:
    fake_picks += [(f, m) for f in rng.sample(by_method[m], 50)]

rows = []
for fname in real_picks:
    wh = probe_wh("real", fname)
    assert wh is not None, f"打不开 real/{fname}"
    w, h = wh
    rows.append({"来源": "CHN-DF", "文件名": fname, "标签": "real", "家族": "CHN-DF真实",
                 "宽": str(w), "高": str(h), "分辨率档": tier_of(h, w),
                 "大小MB": str(mbsize("real", fname))})
for fname, m in fake_picks:
    wh = probe_wh("fake", fname)
    assert wh is not None, f"打不开 fake/{fname}"
    w, h = wh
    rows.append({"来源": "CHN-DF", "文件名": fname, "标签": "fake", "家族": "CHN-DF伪造",
                 "宽": str(w), "高": str(h), "分辨率档": tier_of(h, w),
                 "大小MB": str(mbsize("fake", fname))})

# ---------------- 2) 防污染校验 ----------------
import collections
keys = [(r["来源"], r["文件名"]) for r in rows]
assert len(keys) == len(set(keys)), "考卷4内部撞号"

def overlap(path):
    from csv import DictReader
    try:
        rs = list(DictReader(open(path, encoding="utf-8-sig")))
    except FileNotFoundError:
        return None
    s = {(r["来源"], r["文件名"]) for r in rs}
    return len(set(keys) & s)

ov_active = overlap(os.path.join(BASE, "data", "划分结果.csv"))
ov_m14 = overlap(os.path.join(BASE, "data", "划分结果_M14_含CHNDF.csv"))
assert ov_active == 0, f"考卷4 与现行划分结果重叠 {ov_active} 条，违规！"
print(f"防污染：与划分结果.csv 重叠 {ov_active} 条；与 M14 备查账本重叠 {ov_m14} 条（仅记录，M14 已退出）", flush=True)

# ---------------- 3) 写清单 ----------------
with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["来源", "文件名", "标签", "家族", "宽", "高", "分辨率档", "大小MB"])
    w.writeheader()
    w.writerows(rows)
print(f"第四考试卷清单已写入：{len(rows)} 条（真{len(real_picks)}/伪{len(fake_picks)}）", flush=True)
from collections import Counter
print("伪造侧方法分布:", Counter(m for _, m in fake_picks), flush=True)
print("分辨率档分布:", Counter(r["分辨率档"] for r in rows), flush=True)
