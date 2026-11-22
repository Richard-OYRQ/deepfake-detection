# -*- coding: utf-8 -*-
"""RGBP 四通道冒烟测试：数据集形状/通道统计 + 模型前向。"""
import torch
import torch.nn as nn
import torchvision
from torch.utils.data import DataLoader

from dataset import DeepfakeDataset
from phase import train_transforms_rgbp, val_transforms_rgbp

BASE = r"E:\deepfake"
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# 1) 数据集：训练/验证各取一批，检查形状与通道统计
for name, tf in [("train", train_transforms_rgbp()), ("val", val_transforms_rgbp())]:
    ds = DeepfakeDataset(name, tf)
    dl = DataLoader(ds, batch_size=8, shuffle=True, num_workers=0)
    imgs, y = next(iter(dl))
    assert imgs.shape == (8, 4, 224, 224), f"{name} 形状异常: {imgs.shape}"
    rgb, phase = imgs[:, :3], imgs[:, 3]
    print(f"[{name}] 形状 {tuple(imgs.shape)} | RGB均值 {rgb.mean():.3f}±{rgb.std():.3f} "
          f"| 相位通道范围 [{phase.min():.3f}, {phase.max():.3f}] 均值 {phase.mean():.3f}", flush=True)
    assert phase.min() >= 0 and phase.max() <= 1, "相位通道超出 [0,1]"

# 2) 模型：首层 4 通道改造 + 前向
model = torchvision.models.efficientnet_b0(
    weights=torchvision.models.EfficientNet_B0_Weights.IMAGENET1K_V1)
old = model.features[0][0]
new = nn.Conv2d(4, 32, kernel_size=3, stride=2, padding=1, bias=False)
with torch.no_grad():
    new.weight[:, :3] = old.weight
    new.weight[:, 3] = old.weight.mean(dim=1)
model.features[0][0] = new
model.classifier[1] = nn.Linear(1280, 2)
model = model.to(DEVICE).eval()
with torch.no_grad():
    out = model(imgs.to(DEVICE))
print(f"[model] 前向输出形状 {tuple(out.shape)} | 预测分布 {out.argmax(1).tolist()}", flush=True)
print("冒烟测试全部通过", flush=True)
