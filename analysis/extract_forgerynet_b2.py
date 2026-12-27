# -*- coding: utf-8 -*-
"""从 Training.tar.4 续抽视频样本（批2，目标 3000 条）。
与批1（stride=20 网格，即 index%20==0 的成员）不重叠：
默认 stride=4 offset=1，取 index%4==1 的成员，与 20 网格无交集。
质检同批1：中帧检脸（insightface CPU）+ 性别/年龄估算。
输出：续写入 extract19/（fn19_0500 起编号），清单追加到 extract19_清单.csv。
用法: python extract_forgerynet_b2.py [stride] [offset] [max_keep]
"""
import csv
import os
import sys
import tarfile

import cv2

BASE = r"E:\deepfake"
sys.path.insert(0, os.path.join(BASE, "training"))
from facecrop import _site  # noqa: E402,F401  （确保 DLL 路径）
from insightface.app import FaceAnalysis  # noqa: E402

TAR = r"E:\DeepFake\_forgerynet\OpenDataLab___ForgeryNet\raw\training\Training.tar.4"
OUTDIR = r"E:\DeepFake\_forgerynet\extract19"
CSV_PATH = r"E:\DeepFake\_forgerynet\extract19_清单.csv"
CHUNK = 16 * 1024 * 1024

STRIDE = int(sys.argv[1]) if len(sys.argv) > 1 else 4
OFFSET = int(sys.argv[2]) if len(sys.argv) > 2 else 1
MAX_KEEP = int(sys.argv[3]) if len(sys.argv) > 3 else 3000
# 批1 已选网格（stride=20）：index % 20 == 0 的成员已入池，跳过防重复
SKIP_MOD = 20
# 批1 用过的输出编号上限
START_SEQ = 500

os.makedirs(OUTDIR, exist_ok=True)
app = FaceAnalysis(name="buffalo_l", root=r"E:\deepfake\_swap_models",
                   providers=["CPUExecutionProvider"])
app.prepare(ctx_id=0, det_size=(640, 640))

# 已有清单（批1 的 500 行）原样保留，批2 追加
old_rows = []
if os.path.exists(CSV_PATH):
    with open(CSV_PATH, encoding="utf-8-sig") as fh:
        old_rows = list(csv.DictReader(fh))

rows = []
kept = 0
seen = 0
with open(TAR, "rb") as f:
    buf = f.read(CHUNK)
    idx = buf.find(b"ustar")
    f.seek(idx - 257)
    t = tarfile.open(fileobj=f, mode="r|")
    for m in t:
        if not m.isfile():
            continue
        parts = m.name.split("/")
        src = parts[0]
        ext = m.name.rsplit(".", 1)[-1].lower()
        if ext != "mp4":
            continue
        # 批2 网格：seen % STRIDE == OFFSET；且避开批1 的 20 网格
        pick = (seen % STRIDE == OFFSET)
        dup = (seen % SKIP_MOD == 0)
        seen += 1
        if not pick or dup:
            continue
        data = t.extractfile(m).read()
        name = f"fn19_{START_SEQ + kept:04d}.mp4"
        path = os.path.join(OUTDIR, name)
        with open(path, "wb") as fh:
            fh.write(data)
        cap = cv2.VideoCapture(path)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        dur = total / fps if fps > 0 else 0
        cap.set(cv2.CAP_PROP_POS_MSEC, dur * 0.5 * 1000)
        ret, img = cap.read()
        cap.release()
        if not ret:
            os.remove(path)
            continue
        faces = app.get(img)
        if not faces:
            os.remove(path)
            continue
        f2 = max(faces, key=lambda x: (x.bbox[2] - x.bbox[0]) * (x.bbox[3] - x.bbox[1]))
        g = getattr(f2, "gender", None)
        a = getattr(f2, "age", None)
        rows.append({"文件名": name, "来源目录": f"ForgeryNet/{src}",
                     "宽": img.shape[1], "高": img.shape[0],
                     "性别": "男" if g == 1 else "女" if g == 0 else "?",
                     "年龄": int(a) if a is not None else -1})
        kept += 1
        if kept % 100 == 0:
            print(f"已抽 {kept} 条（已扫 {seen}）", flush=True)
        if kept >= MAX_KEEP:
            break

# 合并清单：批1 + 批2
with open(CSV_PATH, "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=["文件名", "来源目录", "宽", "高", "性别", "年龄"])
    w.writeheader()
    w.writerows(old_rows + rows)
m = sum(1 for r in rows if r["性别"] == "男")
f_ = sum(1 for r in rows if r["性别"] == "女")
print(f"批2抽取完成: {kept} 条（男 {m} 女 {f_}），已扫 {seen} 个成员 -> {OUTDIR}", flush=True)
print(f"清单已更新: {len(old_rows)} + {len(rows)} = {len(old_rows) + len(rows)} 行", flush=True)
