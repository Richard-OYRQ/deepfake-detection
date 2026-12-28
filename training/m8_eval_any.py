# -*- coding: utf-8 -*-
"""骨干通用四卷考试：python m8_eval_any.py <exam> <骨干key> <模型路径> <输出csv>
exam: holdout | exam2 | exam3 | exam4
骨干key: b0 | xception | convnext_t | dinov2s | arcface"""
import csv
import os
import sys

import cv2
import torch
from torchvision import transforms as T

from augment import val_transforms
from facecrop import crop_face_neck

BASE = r"E:\deepfake"
EXAM, KEY, MODEL, OUT_CSV = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
K = 5

CONFIG = {
    "holdout": ("留出集清单.csv", {"_self160": os.path.join(BASE, "_self160")}),
    "exam2": ("第二考试卷清单.csv",
              {"外部_fake": os.path.join(BASE, "外部评测集100", "fake"),
               "外部_real": os.path.join(BASE, "外部评测集100", "real")}),
    "exam3": ("第三考试卷清单.csv", {"videos": os.path.join(BASE, "videos")}),
    "exam4": ("第四考试卷清单.csv", None),  # CHN-DF 按标签分目录，特殊处理
}
assert EXAM in CONFIG, "exam 必须是 holdout|exam2|exam3|exam4"
LIST, SRCDIR = CONFIG[EXAM]
CHN = os.path.join(BASE, "data_ingest", "CHN-DF")


def src_path(r):
    if EXAM == "exam4":
        sub = "real" if r["标签"] == "real" else "fake"
        return os.path.join(CHN, sub, r["文件名"])
    return os.path.join(SRCDIR[r["来源"]], r["文件名"])


# ---------------- 模型加载 ----------------
if KEY == "b0":
    import torchvision
    model = torchvision.models.efficientnet_b0()
    model.classifier[1] = torch.nn.Linear(1280, 2)
elif KEY == "arcface":
    sys.path.insert(0, os.path.join(BASE, "_swap_models", "ir50"))
    from iresnet_model import IR_50
    model = IR_50(input_size=(112, 112), output_dim=2)  # 112原生口径，默认头
else:
    import timm
    MODELS = {"xception": "xception", "convnext_t": "convnext_tiny",
              "dinov2s": "vit_small_patch14_dinov2.lvd142m"}
    model = timm.create_model(MODELS[KEY], pretrained=False, num_classes=2,
                              **({"img_size": 224} if KEY == "dinov2s" else {}))
model.load_state_dict(torch.load(MODEL, map_location=DEVICE))
model = model.to(DEVICE).eval()

with open(os.path.join(BASE, "data", LIST), encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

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
            size = 112 if KEY == "arcface" else 224
            x = val_transforms(size)(img).unsqueeze(0).to(DEVICE)
            votes += int(model(x).argmax(1).item())
        cap.release()
        pred = "fake" if votes > K // 2 else "real"
        label = r.get("标签") or r.get("真实")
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
