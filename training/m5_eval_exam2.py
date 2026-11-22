# -*- coding: utf-8 -*-
"""第二考试卷 174 条通用考试脚本。
用法：python m5_eval_exam2.py <模型路径> <rgb|rgbp> <输出明细csv>
与留出集考试同口径：5 帧多数票、人脸+面颈裁剪、val 变换（rgbp 加相位通道）。"""
import csv
import os
import sys

import cv2
import torch
import torchvision
from torchvision import transforms as T

from augment import val_transforms
from phase import val_transforms_rgbp
from facecrop import crop_face_neck

BASE = r"E:\deepfake"
MODEL, MODE, OUT_CSV = sys.argv[1], sys.argv[2], sys.argv[3]
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
K = 5
SRCDIR = {
    "外部_fake": os.path.join(BASE, "外部评测集100", "fake"),
    "外部_real": os.path.join(BASE, "外部评测集100", "real"),
}

assert MODE in ("rgb", "rgbp"), "MODE 必须是 rgb 或 rgbp"

model = torchvision.models.efficientnet_b0()
if MODE == "rgbp":
    old = model.features[0][0]
    new = torch.nn.Conv2d(4, 32, kernel_size=3, stride=2, padding=1, bias=False)
    with torch.no_grad():
        new.weight[:, :3] = old.weight
        new.weight[:, 3] = old.weight.mean(dim=1)
    model.features[0][0] = new
model.classifier[1] = torch.nn.Linear(1280, 2)
model.load_state_dict(torch.load(MODEL, map_location=DEVICE))
model = model.to(DEVICE).eval()

with open(os.path.join(BASE, "data", "第二考试卷清单.csv"), encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

results = []
hit = fp = miss = ok = 0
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
            tf = val_transforms_rgbp() if MODE == "rgbp" else val_transforms()
            x = tf(img).unsqueeze(0).to(DEVICE)
            votes += int(model(x).argmax(1).item())  # 1=伪造
        cap.release()
        pred = "fake" if votes > K // 2 else "real"
        truth = r["标签"]
        if truth == "fake" and pred == "fake":
            hit += 1
        elif truth == "fake":
            miss += 1
        elif pred == "fake":
            fp += 1
        else:
            ok += 1
        results.append({"文件名": r["文件名"], "家族": r["家族"], "真实": truth,
                        "预测": pred, "伪造票": votes,
                        "判定": "✓" if truth == pred else "✗"})
        if n % 20 == 0 or n == len(rows):
            print(f"[{n}/{len(rows)}]", flush=True)

acc = (hit + ok) / len(rows)
n_fake, n_real = 124, 50
print(f"\n===== 第二考试卷 174 条（{MODE.upper()}） =====")
print(f"抓对伪造 {hit}/{n_fake} | 错杀真实 {fp}/{n_real} | 漏掉伪造 {miss} | 总正确率 {acc:.1%}")

os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)
with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["文件名", "家族", "真实", "预测", "伪造票", "判定"])
    w.writeheader()
    w.writerows(results)
print("明细已保存", OUT_CSV, flush=True)
