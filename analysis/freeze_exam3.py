# -*- coding: utf-8 -*-
"""冻结第三考试卷：从 402 条新 B站真实中随机抽 100 条（seed 固定可复现），
逐条可读性检查（5 帧解码，坏文件替换），输出 data/第三考试卷清单.csv。
其余 302 条进训练池（写入 data/bili训练入库清单.csv）。"""
import csv
import os
import random

import cv2

BASE = r"E:\deepfake"
VIDEOS = os.path.join(BASE, "videos")
MAN = os.path.join(BASE, "data", "bili新增清单.csv")
EXAM3_N = 100
SEED = 42

rows = list(csv.DictReader(open(MAN, encoding="utf-8-sig")))
random.seed(SEED)
idx = list(range(len(rows)))
random.shuffle(idx)

exam, train = [], []
for i in idx:
    r = rows[i]
    path = os.path.join(VIDEOS, r["文件名"])
    ok = True
    cap = cv2.VideoCapture(path)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    frames_ok = 0
    for j in range(5):
        if total > 5:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(total * (0.15 + 0.15 * j)))
        ret, _ = cap.read()
        if ret:
            frames_ok += 1
    cap.release()
    if frames_ok < 4:
        print(f"可读性差，剔除: {r['文件名']} ({frames_ok}/5)", flush=True)
        ok = False
    if ok and len(exam) < EXAM3_N:
        exam.append(r)
    elif ok:
        train.append(r)
    # 不可读的既不进考卷也不进训练

exam_fields = ["来源", "文件名", "标签", "家族", "宽", "高", "分辨率档", "大小MB"]
with open(os.path.join(BASE, "data", "第三考试卷清单.csv"), "w", newline="",
          encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=exam_fields)
    w.writeheader()
    w.writerows([{k: r[k] for k in exam_fields} for r in exam])

with open(os.path.join(BASE, "data", "bili训练入库清单.csv"), "w", newline="",
          encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=exam_fields)
    w.writeheader()
    w.writerows([{k: r[k] for k in exam_fields} for r in train])

print(f"第三考试卷冻结: {len(exam)} 条 -> data/第三考试卷清单.csv")
print(f"训练入库: {len(train)} 条 -> data/bili训练入库清单.csv")
