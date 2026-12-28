# -*- coding: utf-8 -*-
"""M18 B0+Xception 集成评估：python m9_eval_ensemble.py <exam> <输出csv>
融合方式：逐帧两模型伪造影概率平均 → 帧级判决(p≥0.5) → 视频级多数投票。
exam: holdout | exam2 | exam3 | exam4"""
import csv
import os
import sys

import cv2
import timm
import torch
import torchvision
from torchvision import transforms as T

from augment import val_transforms
from facecrop import crop_face_neck

BASE = r"E:\deepfake"
EXAM, OUT_CSV = sys.argv[1], sys.argv[2]
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
K = 5
B0_PATH = os.path.join(BASE, "training", "m16_d1_output", "best_model.pth")
XC_PATH = os.path.join(BASE, "training", "m12_xception_output", "best_model.pth")

CONFIG = {
    "holdout": ("留出集清单.csv", {"_self160": os.path.join(BASE, "_self160")}),
    "exam2": ("第二考试卷清单.csv",
              {"外部_fake": os.path.join(BASE, "外部评测集100", "fake"),
               "外部_real": os.path.join(BASE, "外部评测集100", "real")}),
    "exam3": ("第三考试卷清单.csv", {"videos": os.path.join(BASE, "videos")}),
    "exam4": ("第四考试卷清单.csv", None),
}
LIST, SRCDIR = CONFIG[EXAM]
CHN = os.path.join(BASE, "data_ingest", "CHN-DF")


def src_path(r):
    if EXAM == "exam4":
        sub = "real" if r["标签"] == "real" else "fake"
        return os.path.join(CHN, sub, r["文件名"])
    return os.path.join(SRCDIR[r["来源"]], r["文件名"])


b0 = torchvision.models.efficientnet_b0()
b0.classifier[1] = torch.nn.Linear(1280, 2)
b0.load_state_dict(torch.load(B0_PATH, map_location=DEVICE))
b0 = b0.to(DEVICE).eval()
xc = timm.create_model("xception", pretrained=False, num_classes=2)
xc.load_state_dict(torch.load(XC_PATH, map_location=DEVICE))
xc = xc.to(DEVICE).eval()
print(f"两模型已加载: B0(D1) + Xception(M12)", flush=True)

with open(os.path.join(BASE, "data", LIST), encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

results = []
sm = torch.nn.Softmax(dim=1)
with torch.no_grad():
    for n, r in enumerate(rows, 1):
        cap = cv2.VideoCapture(src_path(r))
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
            p = (sm(b0(x))[0, 1] + sm(xc(x))[0, 1]) / 2   # 两模型概率平均
            votes += int(p >= 0.5)
        cap.release()
        pred = "fake" if votes > K // 2 else "real"
        label = r.get("标签") or r.get("真实") or ("real" if EXAM == "exam3" else None)
        ok = (pred == label)
        results.append({"文件名": r["文件名"], "家族": r.get("家族", ""),
                        "标签": label, "预测": pred, "伪造票": votes,
                        "判定": "✓" if ok else "✗"})
        if n % 40 == 0 or n == len(rows):
            print(f"[{n}/{len(rows)}]", flush=True)

with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["文件名", "家族", "标签", "预测", "伪造票", "判定"])
    w.writeheader()
    w.writerows(results)
ok = sum(1 for r in results if r["判定"] == "✓")
print(f"完成: {ok}/{len(results)} = {ok/len(results)*100:.1f}%", flush=True)
