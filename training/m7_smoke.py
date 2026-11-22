# -*- coding: utf-8 -*-
"""双流冒烟测试：数据集返回双视图、形状、模型前向。"""
import torch
from torch.utils.data import DataLoader

from dataset import DeepfakeDataset
from dual import train_transforms_dual, val_transforms_dual, make_dual_model, forward_dual

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

for name, tf in [("train", train_transforms_dual()), ("val", val_transforms_dual())]:
    ds = DeepfakeDataset(name, tf)
    dl = DataLoader(ds, batch_size=8, shuffle=True, num_workers=0)
    (g, l), y = next(iter(dl))
    assert g.shape == (8, 3, 224, 224) and l.shape == (8, 3, 224, 224), \
        f"{name} 形状异常: {g.shape}, {l.shape}"
    print(f"[{name}] global {tuple(g.shape)} | local {tuple(l.shape)} | "
          f"标签 {y.tolist()}", flush=True)

model = make_dual_model(weights=True).to(DEVICE).eval()
with torch.no_grad():
    out = forward_dual(model, g.to(DEVICE), l.to(DEVICE))
print(f"[model] 输出 {tuple(out.shape)} | 预测 {out.argmax(1).tolist()}", flush=True)
print("双流冒烟测试通过", flush=True)
