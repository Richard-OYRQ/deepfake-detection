# -*- coding: utf-8 -*-
"""频域幅度谱通道（F3-Net 思路的简化版）：灰度图 → 2D FFT → log|幅度| → 归一化 [0,1]
作为第 4 通道拼在 RGB 后。RGB 用 ImageNet 归一化，幅度谱通道不归一化。"""
import torch
import torchvision.transforms as T

from augment import MEAN, STD, JPEGCompress


class MagConcat:
    """在 ToTensor 之后、Normalize 之前插入：输入 [3,H,W]，输出 [4,H,W]。"""

    def __call__(self, x):
        gray = x.mean(dim=0, keepdim=True)
        F = torch.fft.fft2(gray)
        mag = torch.log(torch.abs(F) + 1e-8)          # log 幅度谱
        mag = (mag - mag.min()) / (mag.max() - mag.min() + 1e-8)  # → [0,1]
        return torch.cat([x, mag], dim=0)


class NormalizeRGB:
    """只归一化前 3 通道，幅度谱通道保持 [0,1]。"""

    def __init__(self, mean=MEAN, std=STD):
        self.mean, self.std = mean, std

    def __call__(self, x):
        x = x.clone()
        x[:3] = T.Normalize(self.mean, self.std)(x[:3])
        return x


def train_transforms_mag():
    return T.Compose([
        T.RandomResizedCrop(224, scale=(0.7, 1.0), ratio=(0.9, 1.1)),
        T.RandomHorizontalFlip(),
        T.ColorJitter(brightness=0.25, contrast=0.25, saturation=0.2, hue=0.02),
        T.GaussianBlur(kernel_size=3, sigma=(0.1, 1.5)),
        T.RandomApply([JPEGCompress()], p=0.5),
        T.ToTensor(),
        MagConcat(),
        NormalizeRGB(),
    ])


def val_transforms_mag():
    return T.Compose([
        T.Resize(256),
        T.CenterCrop(224),
        T.ToTensor(),
        MagConcat(),
        NormalizeRGB(),
    ])
