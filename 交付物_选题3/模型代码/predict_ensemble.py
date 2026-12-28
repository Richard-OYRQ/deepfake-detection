# -*- coding: utf-8 -*-
"""集成预测脚本：B0 + Xception 双模型逐帧概率平均 → 视频级多数投票。
用法: python predict_ensemble.py <视频路径>
模型文件: ../模型文件/best_model.pth（B0） + ../模型文件/xception_model.pth（Xception）。
当前最优推理形态（留出集77.5%），单模型版见 predict.py。"""
import os
import sys

import cv2
import timm
import torch
import torchvision
from torchvision import transforms as T

from augment import val_transforms
from facecrop import crop_face_neck

K = 5
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
HERE = os.path.dirname(os.path.abspath(__file__))
B0_PATH = os.path.join(HERE, "..", "模型文件", "best_model.pth")
XC_PATH = os.path.join(HERE, "..", "模型文件", "xception_model.pth")


def load_models():
    b0 = torchvision.models.efficientnet_b0()
    b0.classifier[1] = torch.nn.Linear(1280, 2)
    b0.load_state_dict(torch.load(B0_PATH, map_location=DEVICE))
    b0 = b0.to(DEVICE).eval()
    xc = timm.create_model("xception", pretrained=False, num_classes=2)
    xc.load_state_dict(torch.load(XC_PATH, map_location=DEVICE))
    xc = xc.to(DEVICE).eval()
    return b0, xc


def predict_video(video_path, b0, xc):
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"无法打开视频: {video_path}")
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    dur = total / fps if fps > 0 else 0
    votes, frame_preds = 0, []
    sm = torch.nn.Softmax(dim=1)
    with torch.no_grad():
        for i in range(K):
            t = dur * (0.2 + 0.6 * i / (K - 1)) * 1000
            cap.set(cv2.CAP_PROP_POS_MSEC, t)
            ret, frame = cap.read()
            if not ret:
                continue
            frame, _found = crop_face_neck(frame)
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = T.ToPILImage()(frame)
            x = val_transforms()(img).unsqueeze(0).to(DEVICE)
            p = (sm(b0(x))[0, 1] + sm(xc(x))[0, 1]) / 2
            v = int(p >= 0.5)
            votes += v
            frame_preds.append(round(float(p), 2))
    cap.release()
    label = "伪造(deepfake)" if votes > K // 2 else "真实"
    return label, votes, frame_preds


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python predict_ensemble.py <视频路径>")
        sys.exit(1)
    b0, xc = load_models()
    label, votes, frame_preds = predict_video(sys.argv[1], b0, xc)
    print(f"视频: {os.path.basename(sys.argv[1])}")
    print(f"结论: {label}  (伪造票 {votes}/{len(frame_preds)}，逐帧伪造影概率: {frame_preds})")
