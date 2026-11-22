# -*- coding: utf-8 -*-
"""第三考试卷 RGBP 版：python m6_eval_exam3_rgbp.py <模型路径> <输出csv>"""
import csv
import os
import sys

import cv2
import torch
import torchvision
from torchvision import transforms as T

from facecrop import crop_face_neck
from phase import val_transforms_rgbp

BASE = r"E:\deepfake"
MODEL, OUT_CSV = sys.argv[1], sys.argv[2]
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
K = 5
SRCDIR = {"videos": os.path.join(BASE, "videos")}

model = torchvision.models.efficientnet_b0()
old = model.features[0][0]
new = torch.nn.Conv2d(4, 32, kernel_size=3, stride=2, padding=1, bias=False)
with torch.no_grad():
    new.weight[:, :3] = old.weight
    new.weight[:, 3] = old.weight.mean(dim=1)
model.features[0][0] = new
model.classifier[1] = torch.nn.Linear(1280, 2)
model.load_state_dict(torch.load(MODEL, map_location=DEVICE))
model = model.to(DEVICE).eval()

with open(os.path.join(BASE, "data", "第三考试卷清单.csv"), encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

results = []
wrong_kill = correct = 0
with torch.no_grad():
    for n, r in enumerate(rows, 1):
        src = os.path.join(SRCDIR[r["来源"]], r["文件名"])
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
            x = val_transforms_rgbp()(img).unsqueeze(0).to(DEVICE)
            votes += int(model(x).argmax(1).item())  # 1=伪造
        cap.release()
        pred = "fake" if votes > K // 2 else "real"
        if pred == "fake":
            wrong_kill += 1
        else:
            correct += 1
        results.append({"文件名": r["文件名"], "家族": r["家族"], "预测": pred,
                        "伪造票": votes, "判定": "✓" if pred == "real" else "✗"})
        if n % 20 == 0 or n == len(rows):
            print(f"[{n}/{len(rows)}]", flush=True)

print(f"\n===== 第三考试卷（B站真实域 {len(rows)} 条，RGBP） =====")
print(f"放行真实 {correct}/{len(rows)} | 错杀真实 {wrong_kill} | 真实放行率 {correct / len(rows):.1%}")

os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)
with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["文件名", "家族", "预测", "伪造票", "判定"])
    w.writeheader()
    w.writerows(results)
print("明细已保存", OUT_CSV, flush=True)
