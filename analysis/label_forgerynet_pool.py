# -*- coding: utf-8 -*-
"""给 extract19 样本池打 ForgeryNet 官方真伪标签。
1) 解析 train_list.tar 中的视频标签 -> {hash: (binary, triple, cls16, video_name)}
2) 重走 Training.tar.4，按批1(20网格)/批2(4网格offset1)的选取顺序，
   得到与 extract19_清单.csv 行一一对应的成员 hash
3) 把 真伪/三元/16类/hash 写回清单
用法: python label_forgerynet_pool.py <train_list.tar>
"""
import csv
import os
import re
import sys
import tarfile

BASE = r"E:\DeepFake"
TRAIN_LIST = sys.argv[1] if len(sys.argv) > 1 else r"E:\DeepFake\_forgerynet\OpenDataLab___ForgeryNet\raw\training\list\Training.tar"
TAR = r"E:\DeepFake\_forgerynet\OpenDataLab___ForgeryNet\raw\training\Training.tar.4"
CSV_PATH = r"E:\DeepFake\_forgerynet\extract19_清单.csv"

HASH_RE = re.compile(r"[0-9a-f]{32}")

# ---------- 1) 解析标签 ----------
label_map = {}
with tarfile.open(TRAIN_LIST, "r:*") as lt:
    for lm in lt:
        if not lm.isfile():
            continue
        fh = lt.extractfile(lm)
        if fh is None:
            continue
        for raw in fh.read().decode("utf-8", errors="replace").splitlines():
            toks = raw.split()
            if len(toks) < 4:
                continue
            name = toks[1]
            if not name.endswith(".mp4"):
                continue  # 只要视频标签（图像行无 seg_len 前缀）
            seg_len = int(toks[0])
            # 标签在最后 3 个 token
            bin_lbl, tri_lbl, cls16 = toks[-3], toks[-2], toks[-1]
            m = HASH_RE.findall(name)
            if m:
                label_map[m[-1]] = (bin_lbl, tri_lbl, cls16, name)
print(f"解析标签完成: 视频标签 {len(label_map)} 条", flush=True)

# ---------- 2) 重走 tar，取两个网格的成员 hash ----------
CHUNK = 16 * 1024 * 1024
g20, g4 = [], []  # 与清单行一一对应（批1 行序 / 批2 行序）
with open(TAR, "rb") as f:
    buf = f.read(CHUNK)
    idx = buf.find(b"ustar")
    f.seek(idx - 257)
    t = tarfile.open(fileobj=f, mode="r|")
    seen = 0
    for m in t:
        if not m.isfile():
            continue
        ext = m.name.rsplit(".", 1)[-1].lower()
        if ext != "mp4":
            continue
        if seen % 20 == 0 and len(g20) < 500:
            g20.append(HASH_RE.findall(m.name)[-1] if HASH_RE.findall(m.name) else m.name)
        if seen % 4 == 1 and seen % 20 != 0 and len(g4) < 3000:
            g4.append(HASH_RE.findall(m.name)[-1] if HASH_RE.findall(m.name) else m.name)
        seen += 1
        if len(g20) >= 500 and len(g4) >= 3000:
            break
print(f"tar 网格重建: 批1 {len(g20)} / 批2 {len(g4)}", flush=True)
order = g20 + g4

# ---------- 3) 写回清单 ----------
rows = list(csv.DictReader(open(CSV_PATH, encoding="utf-8-sig")))
assert len(rows) == len(order), f"清单 {len(rows)} 行 != 网格 {len(order)} 条"
hit = miss = 0
for r, h in zip(rows, order):
    if h in label_map:
        b, tr, c16, vname = label_map[h]
        r["真伪"] = "伪造" if b == "1" else "真实"
        r["三元标签"] = tr
        r["16类标签"] = c16
        r["官方路径"] = vname
        hit += 1
    else:
        r["真伪"] = "?"
        miss += 1

fields = ["文件名", "来源目录", "宽", "高", "性别", "年龄",
          "真伪", "三元标签", "16类标签", "官方路径"]
with open(CSV_PATH, "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
print(f"打标完成: 命中 {hit} / 未命中 {miss}，清单已更新 -> {CSV_PATH}", flush=True)
