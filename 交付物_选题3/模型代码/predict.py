# -*- coding: utf-8 -*-
"""深度伪造检测预测脚本：对单个视频输出"真/伪"结论。
用法: python predict.py <视频路径> [模型路径]
流程与训练/考试完全同口径：insightface 最大人脸+面颈裁剪 → 5帧(20%-80%均匀) → 224输入
→ 逐帧二分类 → 多数投票。默认使用 交付物_选题3/模型文件/best_model.pth（EfficientNet-B0）。"""
import os
import sys

import cv2
import torch
import torchvision
from torchvision import transforms as T

from augment import val_transforms
from facecrop import crop_face_neck

K = 5
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
MODEL_DEFAULT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "..", "模型文件", "best_model.pth")


def load_model(path):
    """EfficientNet-B0 二分类模型（与训练脚本同结构）。"""
    model = torchvision.models.efficientnet_b0()
    model.classifier[1] = torch.nn.Linear(1280, 2)
    model.load_state_dict(torch.load(path, map_location=DEVICE))
    return model.to(DEVICE).eval()


def predict_video(video_path, model):
    """返回 (预测标签, 伪造票数, 逐帧预测列表)。"""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"无法打开视频: {video_path}")
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    dur = total / fps if fps > 0 else 0
    votes, frame_preds = 0, []
    with torch.no_grad():
        for i in range(K):
            t = dur * (0.2 + 0.6 * i / (K - 1)) * 1000
            cap.set(cv2.CAP_PROP_POS_MSEC, t)
            ret, frame = cap.read()
            if not ret:
                continue
            frame, _found = crop_face_neck(frame)      # 人脸+面颈裁剪（无脸回退原帧）
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = T.ToPILImage()(frame)
            x = val_transforms()(img).unsqueeze(0).to(DEVICE)
            p = int(model(x).argmax(1).item())         # 1=伪造
            votes += p
            frame_preds.append(p)
    cap.release()
    label = "伪造(deepfake)" if votes > K // 2 else "真实"
    return label, votes, frame_preds


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python predict.py <视频路径> [模型路径]")
        sys.exit(1)
    video = sys.argv[1]
    mpath = sys.argv[2] if len(sys.argv) > 2 else MODEL_DEFAULT
    model = load_model(mpath)
    label, votes, frame_preds = predict_video(video, model)
    print(f"视频: {os.path.basename(video)}")
    print(f"结论: {label}  (伪造票 {votes}/{len(frame_preds)}，逐帧: {frame_preds})")
