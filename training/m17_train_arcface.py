# -*- coding: utf-8 -*-
"""M17 ArcFace IR-SE-50 骨干 A/B：
人脸识别预训练（MS1MV2）IR-50 骨干全解冻微调，替换输出层为二分类。
与 M16-d1 同配置（12族等权采样、lr 1e-4 余弦、30轮早停6）。
注意：112 原生输入（ArcFace预训练分辨率）+ batch64——224输入在8GB显存下批32触顶颠簸（首轮实测54分钟），
故改回原生112。与B0对照存在输入分辨率口径差（112 vs 224），已记录。
权重: HF minchul/cvlface_adaface_ir50_ms1mv2（AdaFace作者官方镜像）。"""
import csv
import os
import sys
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, WeightedRandomSampler

from dataset import DeepfakeDataset
from augment import train_transforms, val_transforms

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

BASE = r"E:\deepfake"
OUT = os.path.join(BASE, "training", "m17_arcface_output")
os.makedirs(OUT, exist_ok=True)
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
EPOCHS, BATCH, PATIENCE = 30, 64, 6
LR = 1e-4

print(f"M17 ArcFace IR-50 | 设备: {DEVICE}", flush=True)

sys.path.insert(0, os.path.join(BASE, "_swap_models", "ir50"))
from iresnet_model import IR_50

train_ds = DeepfakeDataset("train", train_transforms(size=112))
val_ds = DeepfakeDataset("val", val_transforms(size=112))
print(f"训练集 {len(train_ds)} 条 / 验证集 {len(val_ds)} 条", flush=True)

# 12族等权采样（= D1 胜出配置）
from collections import Counter
stratum = [f"{r['标签']}_{r['家族']}" for r in train_ds.rows]
counts = Counter(stratum)
fam_mass = {fam: 1 / len(counts) for fam in {s.split("_", 1)[1] for s in counts}}
weights = [fam_mass[s.split("_", 1)[1]] / counts[s] for s in stratum]
sampler = WeightedRandomSampler(weights, num_samples=len(weights), replacement=True)
train_dl = DataLoader(train_ds, batch_size=BATCH, sampler=sampler, num_workers=0)
val_dl = DataLoader(val_ds, batch_size=BATCH, shuffle=False, num_workers=0)

# IR-50(output_dim=2) + 人脸预训练权重（safetensors 键前缀 model.net. 需剥离；输出层512→2 由 strict=False 跳过）
import safetensors.torch as st
model = IR_50(input_size=(112, 112), output_dim=2)  # ArcFace原生112输入，头=25088→2
raw = st.load_file(os.path.join(BASE, "_swap_models", "ir50", "model.safetensors"))
sd = {k[len("model.net."):]: v for k, v in raw.items() if k.startswith("model.net.")}
# 分类层(3)与末尾BN(4)形状512→2，剔除后加载
sd = {k: v for k, v in sd.items()
      if not k.startswith("output_layer.3") and not k.startswith("output_layer.4")}
miss, unexp = model.load_state_dict(sd, strict=False)
print(f"权重加载: 未命中{len(miss)}（输出层） 意外{len(unexp)}", flush=True)
assert not unexp and all("output_layer" in k for k in miss), \
    f"权重加载异常: miss={miss[:3]} unexp={unexp[:3]}"
model = model.to(DEVICE)

criterion = nn.CrossEntropyLoss()
optimizer = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=1e-4)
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
