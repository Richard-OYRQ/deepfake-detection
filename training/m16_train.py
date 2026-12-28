# -*- coding: utf-8 -*-
"""M16 三连训练（D1/D2 真实侧消融 + E组 DINOv2-S warmup 复测 + D3 暗光增广）：
python m16_train.py <d1|d2|e|d3>
共用：正式池 8954 条（划分结果.csv）、batch32、30轮早停6、四卷考试。
- d1：B0，真实总权重 20%→25%（12族全等权 1/12）——测"加真实剂量"能否追回留出真实侧
- d2：B0，真实总权重保持 20% 但重配（真实 8.33/ForgeryNet真实 8.33/CHN-DF真实 3.33）——测"低清真实降权"
- e ：DINOv2-S(timm vit_small_patch14_dinov2)，M15 权重（真实20%锁定）+ warmup 5轮 + lr 5e-5 余弦——复测
- d3：B0 + 12族等权（=D1采样）+ 训练随机暗光增广（gamma 1.2~2.8, p=0.5）——直击暗光漏检盲区
输出：training/m16_<mode>_output/"""
import csv
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
import torch.nn as nn
import torchvision
from torch.utils.data import DataLoader, WeightedRandomSampler

from dataset import DeepfakeDataset
from augment import train_transforms, val_transforms

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

MODE = sys.argv[1] if len(sys.argv) > 1 else "d1"
assert MODE in ("d1", "d2", "e", "d3"), MODE
BASE = r"E:\deepfake"
OUT = os.path.join(BASE, "training", f"m16_{MODE}_output")
os.makedirs(OUT, exist_ok=True)
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
EPOCHS, BATCH, PATIENCE = 30, 32, 6
WARMUP = 5
LR = 5e-5 if MODE == "e" else 1e-4

print(f"M16-{MODE} | 设备: {DEVICE} | lr={LR}", flush=True)

from augment import train_transforms_dark
_train_tf = train_transforms_dark() if MODE == "d3" else train_transforms()
train_ds = DeepfakeDataset("train", _train_tf)
val_ds = DeepfakeDataset("val", val_transforms())
print(f"训练集 {len(train_ds)} 条 / 验证集 {len(val_ds)} 条", flush=True)

# ---------------- 采样权重 ----------------
from collections import Counter
REAL_FAMS = {"真实", "ForgeryNet真实", "CHN-DF真实"}
stratum = [f"{r['标签']}_{r['家族']}" for r in train_ds.rows]
counts = Counter(stratum)
if MODE == "d1":
    mass = {fam: 1 / len(counts) for fam in {s.split("_", 1)[1] for s in counts}}  # 12族全等权
elif MODE == "d2":
    mass = {}
    for fam in {s.split("_", 1)[1] for s in counts}:
        if fam == "CHN-DF真实":
            mass[fam] = 0.20 * (1 / 6)          # 3.33%（减半）
        elif fam in REAL_FAMS:
            mass[fam] = 0.20 * (5 / 12)         # 8.33%
        else:
            mass[fam] = 0.80 / 9                # 8.89%
else:
    mass = {fam: (0.20 / 3) if fam in REAL_FAMS else (0.80 / 9)
            for fam in {s.split("_", 1)[1] for s in counts}}
assert abs(sum(mass.values()) - 1.0) < 1e-9, f"权重和 {sum(mass.values())}"
weights = [mass[s.split("_", 1)[1]] / counts[s] for s in stratum]
sampler = WeightedRandomSampler(weights, num_samples=len(weights), replacement=True)
train_dl = DataLoader(train_ds, batch_size=BATCH, sampler=sampler, num_workers=0)
val_dl = DataLoader(val_ds, batch_size=BATCH, shuffle=False, num_workers=0)
print(f"采样: {dict((k, round(v, 4)) for k, v in mass.items())}", flush=True)

# ---------------- 模型 ----------------
if MODE == "e":
    import timm
    model = timm.create_model("vit_small_patch14_dinov2.lvd142m", pretrained=True,
                              num_classes=2, img_size=224)
else:
    model = torchvision.models.efficientnet_b0(
        weights=torchvision.models.EfficientNet_B0_Weights.IMAGENET1K_V1)
    model.classifier[1] = nn.Linear(1280, 2)
model = model.to(DEVICE)

criterion = nn.CrossEntropyLoss()
optimizer = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=1e-4)
if MODE == "e":
    def lr_lambda(epoch):
        if epoch < WARMUP:
            return (epoch + 1) / WARMUP
        return 0.5 * (1 + math.cos(math.pi * (epoch - WARMUP) / (EPOCHS - WARMUP)))
    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lr_lambda)
else:
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=EPOCHS)

log_path = os.path.join(OUT, "train_log.csv")
ckpt_path = os.path.join(OUT, "checkpoint.pth")
start_epoch, best_acc, best_epoch, bad = 1, 0.0, 0, 0
if os.path.exists(ckpt_path):
    ck = torch.load(ckpt_path, map_location=DEVICE)
    model.load_state_dict(ck["model"])
    optimizer.load_state_dict(ck["optimizer"])
    scheduler.load_state_dict(ck["scheduler"])
    start_epoch = ck["epoch"] + 1
    best_acc, best_epoch, bad = ck["best_acc"], ck["best_epoch"], ck["bad"]
else:
    with open(log_path, "w", newline="") as f:
        csv.writer(f).writerow(["epoch", "train_loss", "train_acc", "val_acc", "lr", "seconds"])

for epoch in range(start_epoch, EPOCHS + 1):
    import time
    t0 = time.time()
    model.train()
    total, correct, loss_sum = 0, 0, 0.0
    for imgs, y in train_dl:
        imgs, y = imgs.to(DEVICE), y.to(DEVICE)
        optimizer.zero_grad()
        out = model(imgs)
        loss = criterion(out, y)
        loss.backward()
        optimizer.step()
        loss_sum += loss.item() * len(y)
        total += len(y)
        correct += (out.argmax(1) == y).sum().item()
    model.eval()
    v_total = v_correct = 0
    with torch.no_grad():
        for imgs, y in val_dl:
            imgs, y = imgs.to(DEVICE), y.to(DEVICE)
            out = model(imgs)
            v_total += len(y)
            v_correct += (out.argmax(1) == y).sum().item()
    val_acc = v_correct / v_total
    scheduler.step()
    with open(log_path, "a", newline="") as f:
        csv.writer(f).writerow([epoch, round(loss_sum / total, 4), round(correct / total, 4),
                                round(val_acc, 4), round(scheduler.get_last_lr()[0], 7),
                                round(time.time() - t0, 1)])
    torch.save({"epoch": epoch, "model": model.state_dict(),
                "optimizer": optimizer.state_dict(),
                "scheduler": scheduler.state_dict(),
                "best_acc": best_acc, "best_epoch": best_epoch, "bad": bad}, ckpt_path)
    print(f"[{epoch}/{EPOCHS}] loss {loss_sum/total:.4f} 训练正确率 {correct/total:.3f} "
          f"验证正确率 {val_acc:.3f} 用时 {time.time()-t0:.0f}s", flush=True)
    if val_acc > best_acc:
        best_acc, best_epoch, bad = val_acc, epoch, 0
        torch.save(model.state_dict(), os.path.join(OUT, "best_model.pth"))
    else:
        bad += 1
        if bad >= PATIENCE:
            print(f"早停：验证正确率连续 {PATIENCE} 轮未提升", flush=True)
            break

print(f"训练结束：最优验证正确率 {best_acc:.3f}（第 {best_epoch} 轮）-> {OUT}", flush=True)
