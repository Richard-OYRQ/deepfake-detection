# -*- coding: utf-8 -*-
"""双流输入模块（Face X-ray 思路）：整脸(global) + 面部局部放大(local) 两路并行，
共享 EfficientNet-B0 特征层，池化特征拼接后进分类头。"""
import torch
import torch.nn as nn
import torch.nn.functional as F
import torchvision
import torchvision.transforms as T

from augment import MEAN, STD, JPEGCompress

LOCAL_RATIO = 0.6   # 局部视图取中心 60% 区域放大（face+neck 裁剪已把人脸居中）


class DualView:
    """在 ToTensor+Normalize 之后插入：返回 (global, local) 两个 224×224 视图。"""

    def __call__(self, x):   # x: [3,224,224]
        c = int(224 * LOCAL_RATIO)
        top = (224 - c) // 2
        local = F.interpolate(x[:, top:top + c, top:top + c].unsqueeze(0),
                              size=(224, 224), mode="bilinear",
                              align_corners=False)[0]
        return x, local


def train_transforms_dual():
    return T.Compose([
        T.RandomResizedCrop(224, scale=(0.7, 1.0), ratio=(0.9, 1.1)),
        T.RandomHorizontalFlip(),
        T.ColorJitter(brightness=0.25, contrast=0.25, saturation=0.2, hue=0.02),
        T.GaussianBlur(kernel_size=3, sigma=(0.1, 1.5)),
        T.RandomApply([JPEGCompress()], p=0.5),
        T.ToTensor(),
        T.Normalize(MEAN, STD),
        DualView(),
    ])


def val_transforms_dual():
    return T.Compose([
        T.Resize(256),
        T.CenterCrop(224),
        T.ToTensor(),
        T.Normalize(MEAN, STD),
        DualView(),
    ])


def make_dual_model(weights=True):
    base = torchvision.models.efficientnet_b0(
        weights=(torchvision.models.EfficientNet_B0_Weights.IMAGENET1K_V1
                 if weights else None))
    model = nn.Sequential()
    model.features = base.features          # 共享特征层
    model.avg = nn.AdaptiveAvgPool2d(1)
    model.head = nn.Linear(1280 * 2, 2)     # 两路池化特征拼接
    return model


def forward_dual(model, g, l):
    f1 = model.avg(model.features(g)).flatten(1)   # B,1280
    f2 = model.avg(model.features(l)).flatten(1)
    return model.head(torch.cat([f1, f2], dim=1))
