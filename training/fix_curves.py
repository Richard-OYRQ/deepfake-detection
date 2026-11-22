# -*- coding: utf-8 -*-
"""用中文字体重绘两个训练曲线 PNG（修复 DejaVu Sans 缺中文字形导致的方框）。"""
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

BASE = r"E:\deepfake"
JOBS = [
    (os.path.join(BASE, "training", "m2_output"),
     "M2 基线训练曲线（EfficientNet-B0 全解冻）", "融合规则基线 67.5%"),
    (os.path.join(BASE, "training", "m2_frozen_output"),
     "对照实验 B 臂：只训输出层（EfficientNet-B0 特征冻结）", "融合规则基线 67.5%"),
]

for outdir, title, hline_label in JOBS:
    log_path = os.path.join(outdir, "train_log.csv")
    rows = list(csv.DictReader(open(log_path, encoding="utf-8-sig")))
    ep = [int(r["epoch"]) for r in rows]
    tr = [float(r["train_acc"]) for r in rows]
    va = [float(r["val_acc"]) for r in rows]
    plt.figure(figsize=(8, 5))
    plt.plot(ep, tr, label="训练正确率")
    plt.plot(ep, va, label="验证正确率")
    plt.axhline(0.675, color="red", linestyle="--", label=hline_label)
    plt.xlabel("轮次"); plt.ylabel("正确率"); plt.legend(); plt.grid(alpha=0.3)
    plt.title(title)
    plt.savefig(os.path.join(outdir, "train_curves.png"), dpi=150)
    plt.close()
    print("已重绘:", os.path.join(outdir, "train_curves.png"), flush=True)
