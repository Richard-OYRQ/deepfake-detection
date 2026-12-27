# -*- coding: utf-8 -*-
"""从 Training.tar.4 抽取目录"19"的图片样本（每20张取1张），
CPU 检脸质检 + 性别/年龄统计，输出入库候选清单。"""
import csv
import os
import sys
import tarfile

import cv2
import numpy as np

BASE = r"E:\deepfake"
sys.path.insert(0, os.path.join(BASE, "training"))
from facecrop import _site  # noqa: E402,F401  （确保 DLL 路径）
from insightface.app import FaceAnalysis  # noqa: E402

TAR = r"E:\DeepFake\_forgerynet\OpenDataLab___ForgeryNet\raw\training\Training.tar.4"
OUTDIR = r"E:\DeepFake\_forgerynet\extract19"
CHUNK = 16 * 1024 * 1024
STRIDE = 20
MAX_KEEP = 500

os.makedirs(OUTDIR, exist_ok=True)
app = FaceAnalysis(name="buffalo_l", root=r"E:\deepfake\_swap_models",
                   providers=["CPUExecutionProvider"])
app.prepare(ctx_id=0, det_size=(640, 640))

rows = []
kept = seen = 0
with open(TAR, "rb") as f:
    buf = f.read(CHUNK)
    idx = buf.find(b"ustar")
    f.seek(idx - 257)
    t = tarfile.open(fileobj=f, mode="r|")
    for m in t:
        if not m.isfile():
            continue
        parts = m.name.split("/")
        if parts[0] != "19":
            continue
        ext = m.name.rsplit(".", 1)[-1].lower()
        if ext != "mp4":
            continue
        if seen % STRIDE != 0:
            seen += 1
            continue
        seen += 1
        data = t.extractfile(m).read()
        name = f"fn19_{kept:04d}.mp4"
        with open(os.path.join(OUTDIR, name), "wb") as fh:
            fh.write(data)
        cap = cv2.VideoCapture(os.path.join(OUTDIR, name))
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        dur = total / fps if fps > 0 else 0
        cap.set(cv2.CAP_PROP_POS_MSEC, dur * 0.5 * 1000)
        ret, img = cap.read()
        cap.release()
        if not ret:
            os.remove(os.path.join(OUTDIR, name))
            continue
        faces = app.get(img)
        if not faces:
            os.remove(os.path.join(OUTDIR, name))
            continue
        f2 = max(faces, key=lambda x: (x.bbox[2] - x.bbox[0]) * (x.bbox[3] - x.bbox[1]))
        g = getattr(f2, "gender", None)
        a = getattr(f2, "age", None)
        rows.append({"文件名": name, "来源目录": "ForgeryNet/19",
                     "宽": img.shape[1], "高": img.shape[0],
                     "性别": "男" if g == 1 else "女" if g == 0 else "?",
                     "年龄": int(a) if a is not None else -1})
        kept += 1
        if kept % 50 == 0:
            print(f"已抽 {kept} 张（已扫 {seen}）", flush=True)
        if kept >= MAX_KEEP:
            break

out = r"E:\DeepFake\_forgerynet\extract19_清单.csv"
with open(out, "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=["文件名", "来源目录", "宽", "高", "性别", "年龄"])
    w.writeheader()
    w.writerows(rows)
m = sum(1 for r in rows if r["性别"] == "男")
f_ = sum(1 for r in rows if r["性别"] == "女")
print(f"抽取完成: {kept} 张（男 {m} 女 {f_}）-> {OUTDIR} + {out}", flush=True)
