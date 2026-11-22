# -*- coding: utf-8 -*-
"""相位谱通道工具（SPSL CVPR2021 思路）：
灰度图 → 2D FFT → 取相位角 → exp(j·相位) 逆变换 → 空间相位图 → 归一化 [0,1]
作为第 4 通道拼在 RGB 后（RGBP 四通道输入）。RGB 用 ImageNet 归一化，相位通道不归一化。"""
import torch
import torchvision.transforms as T

from augment import MEAN, STD, JPEGCompress


class PhaseConcat:
    """在 ToTensor 之后、Normalize 之前插入：输入 [3,H,W]，输出 [4,H,W]。"""

    def __call__(self, x):
        gray = x.mean(dim=0, keepdim=True)          # [1,H,W] 灰度
        F = torch.fft.fft2(gray)                    # 2D DFT
        phase = torch.angle(F)                      # 相位角 [-π, π]
        pmap = torch.fft.ifft2(torch.exp(1j * phase)).real  # 空间相位图
        pmap = (pmap - pmap.min()) / (pmap.max() - pmap.min() + 1e-8)  # → [0,1]
        return torch.cat([x, pmap], dim=0)          # [4,H,W]


class NormalizeRGB:
    """只归一化前 3 通道（ImageNet 参数），相位通道保持 [0,1]。"""

    def __init__(self, mean=MEAN, std=STD):
        self.mean, self.std = mean, std

    def __call__(self, x):
        x = x.clone()
        x[:3] = T.Normalize(self.mean, self.std)(x[:3])
        return x


def train_transforms_rgbp():
    """与 augment.train_transforms() 完全相同的增强，最后改为相位拼接+RGB归一化。"""
    return T.Compose([
        T.RandomResizedCrop(224, scale=(0.7, 1.0), ratio=(0.9, 1.1)),
        T.RandomHorizontalFlip(),
        T.ColorJitter(brightness=0.25, contrast=0.25, saturation=0.2, hue=0.02),
        T.GaussianBlur(kernel_size=3, sigma=(0.1, 1.5)),
        T.RandomApply([JPEGCompress()], p=0.5),
        T.ToTensor(),
        PhaseConcat(),
        NormalizeRGB(),
    ])


def val_transforms_rgbp():
    return T.Compose([
        T.Resize(256),
        T.CenterCrop(224),
        T.ToTensor(),
        PhaseConcat(),
        NormalizeRGB(),
    ])
