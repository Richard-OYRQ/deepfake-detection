# -*- coding: utf-8 -*-
"""M1 数据增强与预处理变换。
训练集：随机裁剪+翻转+色彩扰动+高斯模糊（美颜模拟）+低质量 JPEG 重编码（平台压缩模拟）。
验证/测试集：仅缩放+中心裁剪+归一化（不做增强，保证考试公平）。"""
import io
import random

import numpy as np

import PIL.Image
import torchvision.transforms as T

MEAN = [0.485, 0.456, 0.406]   # ImageNet 预训练模型的标准归一化参数
STD = [0.229, 0.224, 0.225]


class JPEGCompress:
    """压缩模拟：按低质量 JPEG 重编码再解回，模拟短视频平台二次压缩。"""

    def __init__(self, q_min=25, q_max=60):
        self.q_min, self.q_max = q_min, q_max

    def __call__(self, img):
        q = random.randint(self.q_min, self.q_max)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=q)
        buf.seek(0)
        return PIL.Image.open(buf).convert("RGB")


class RandomDarkness:
    """暗光模拟（D3）：随机 gamma 1.2~2.8 降低亮度（gamma>1 压暗中调）——暗场景会压缩换脸伪影痕迹，
    训练时随机暗化让模型学会在低亮度下判别。仅训练集使用。"""

    def __init__(self, p=0.5, gamma_min=1.2, gamma_max=2.8):
        self.p, self.gamma_min, self.gamma_max = p, gamma_min, gamma_max

    def __call__(self, img):
        if random.random() < self.p:
            g = random.uniform(self.gamma_min, self.gamma_max)
            arr = (np.array(img).astype(np.float32) / 255.0) ** g * 255.0
            img = PIL.Image.fromarray(arr.clip(0, 255).astype(np.uint8))
        return img


def train_transforms(size=224):
    return T.Compose([
        T.RandomResizedCrop(size, scale=(0.7, 1.0), ratio=(0.9, 1.1)),
        T.RandomHorizontalFlip(),
        T.ColorJitter(brightness=0.25, contrast=0.25, saturation=0.2, hue=0.02),
        T.GaussianBlur(kernel_size=3, sigma=(0.1, 1.5)),   # 美颜/柔焦模拟
        T.RandomApply([JPEGCompress()], p=0.5),            # 平台压缩模拟
        T.ToTensor(),
        T.Normalize(MEAN, STD),
    ])


def val_transforms(size=224):
    return T.Compose([
        T.Resize(256),
        T.CenterCrop(size),
        T.ToTensor(),
        T.Normalize(MEAN, STD),
    ])


class RandomDownscale:
    """分辨率均衡增广：随机降采样到 25%~70% 再放大回原尺寸，
    模拟低分辨率源视频，堵住"分辨率=真伪捷径"（对真伪两侧同样施加）。"""

    def __init__(self, p=0.5, scale_range=(0.25, 0.70)):
        self.p, self.scale_range = p, scale_range

    def __call__(self, img):
        if random.random() < self.p:
            w, h = img.size
            s = random.uniform(*self.scale_range)
            img = img.resize((max(1, int(w * s)), max(1, int(h * s))),
                             PIL.Image.BILINEAR)
            img = img.resize((w, h), PIL.Image.BILINEAR)
        return img


def train_transforms_dark(size=224):
    """D3 训练变换：在标准增强基础上加暗光模拟（RandomDarkness）。"""
    return T.Compose([
        T.RandomResizedCrop(size, scale=(0.7, 1.0), ratio=(0.9, 1.1)),
        T.RandomHorizontalFlip(),
        T.ColorJitter(brightness=0.25, contrast=0.25, saturation=0.2, hue=0.02),
        T.GaussianBlur(kernel_size=3, sigma=(0.1, 1.5)),
        RandomDarkness(p=0.5, gamma_min=1.2, gamma_max=2.8),
        T.RandomApply([JPEGCompress()], p=0.5),
        T.ToTensor(),
        T.Normalize(MEAN, STD),
    ])


def train_transforms_res():
    """分辨率均衡版训练变换（在原增强基础上加 RandomDownscale）。"""
    return T.Compose([
        T.RandomResizedCrop(224, scale=(0.7, 1.0), ratio=(0.9, 1.1)),
        T.RandomHorizontalFlip(),
        T.ColorJitter(brightness=0.25, contrast=0.25, saturation=0.2, hue=0.02),
        T.GaussianBlur(kernel_size=3, sigma=(0.1, 1.5)),
        T.RandomApply([JPEGCompress()], p=0.5),
        RandomDownscale(p=0.5),
        T.ToTensor(),
        T.Normalize(MEAN, STD),
    ])
