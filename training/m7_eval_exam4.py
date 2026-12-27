# -*- coding: utf-8 -*-
"""第四考试卷（CHN-DF低清中文压力卷400条）考试：
python m7_eval_exam4.py <模型路径> <输出明细csv>
与 m6_eval_exam3 同口径：5帧/视频（20%–80%）、insightface人脸+面颈裁剪（无脸回退原帧）、
多数投票；判定 = 标签(real/fake)与预测一致。CHN-DF 为 224px 口播裁剪，
检测不到脸时按原帧考试——即"低清压力"本意，口径见建卷记录。"""
import csv
import os
import sys

import cv2
import torch
import torchvision
from torchvision import transforms as T

from augment import val_transforms
from facecrop import crop_face_neck

BASE = r"E:\deepfake"
MODEL, OUT_CSV = sys.argv[1], sys.argv[2]
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
K = 5
CHN = os.path.join(BASE, "data_ingest", "CHN-DF")

model = torchvision.models.efficientnet_b0()
model.classifier[1] = torch.nn.Linear(1280, 2)
model.load_state_dict(torch.load(MODEL, map_location=DEVICE))
model = model.to(DEVICE).eval()

with open(os.path.join(BASE, "data", "第四考试卷清单.csv"), encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))


def src_path(r):
    sub = "real" if r["标签"] == "real" else "fake"
    return os.path.join(CHN, sub, r["文件名"])


results = []
with torch.no_grad():
    for n, r in enumerate(rows, 1):
        src = src_path(r)
        cap = cv2.VideoCapture(src)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        dur = total / fps if fps > 0 else 0
        votes = 0
        for i in range(K):
            t = dur * (0.2 + 0.6 * i / (K - 1)) * 1000
            cap.set(cv2.CAP_PROP_POS_MSEC, t)
            ret, frame = cap.read()
            if not ret:
                continue
            frame, _found = crop_face_neck(frame)
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = T.ToPILImage()(frame)
            x = val_transforms()(img).unsqueeze(0).to(DEVICE)
            votes += int(model(x).argmax(1).item())  # 1=伪造
        cap.release()
        pred = "fake" if votes > K // 2 else "real"
        ok = (pred == r["标签"])
        results.append({"文件名": r["文件名"], "家族": r["家族"], "标签": r["标签"],
                        "预测": pred, "伪造票": votes, "判定": "✓" if ok else "✗"})
        if n % 40 == 0 or n == len(rows):
            print(f"[{n}/{len(rows)}]", flush=True)

with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["文件名", "家族", "标签", "预测", "伪造票", "判定"])
    w.writeheader()
    w.writerows(results)

ok = sum(1 for r in results if r["判定"] == "✓")
print(f"考卷4 完成：{ok}/{len(results)} = {ok/len(results)*100:.1f}%", flush=True)
