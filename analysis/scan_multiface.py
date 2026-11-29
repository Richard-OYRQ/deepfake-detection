# -*- coding: utf-8 -*-
"""多脸扫描：对训练池"真实(中文)"300条各抽5帧，统计每帧人脸数，
输出 data/多脸扫描报告.csv（多脸帧数/最多脸数/判定），筛出疑似剧集类样本。"""
import csv
import os
import sys

import cv2

BASE = r"E:\deepfake"
sys.path.insert(0, os.path.join(BASE, "training"))
from facecrop import get_app  # noqa: E402

SRCDIR = {"videos": os.path.join(BASE, "videos")}
K = 5


def main():
    app = get_app()
    with open(os.path.join(BASE, "data", "训练池清单.csv"), encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if r["家族"] == "真实(中文)"]
    out_rows = []
    for n, r in enumerate(rows, 1):
        name = r["文件名"]
        src = os.path.join(SRCDIR[r["来源"]], name)
        cap = cv2.VideoCapture(src)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        dur = total / fps if fps > 0 else 0
        multi = 0          # 多脸帧数
        noface = 0         # 无人脸帧数
        max_faces = 0
        for i in range(K):
            t = dur * (0.2 + 0.6 * i / (K - 1)) * 1000
            cap.set(cv2.CAP_PROP_POS_MSEC, t)
            ret, frame = cap.read()
            if not ret:
                noface += 1
                continue
            faces = app.get(frame)
            nf = len(faces)
            max_faces = max(max_faces, nf)
            if nf >= 2:
                multi += 1
            elif nf == 0:
                noface += 1
        cap.release()
        if multi >= 3:
            verdict = "疑似剧集/多人"
        elif multi >= 1:
            verdict = "少量多脸"
        elif noface >= 3:
            verdict = "疑似无人脸"
        else:
            verdict = "单人出镜"
        out_rows.append({"文件名": name, "分辨率": f"{r['宽']}x{r['高']}",
                         "多脸帧": f"{multi}/{K}", "最多脸数": max_faces,
                         "无人脸帧": f"{noface}/{K}", "判定": verdict})
        if n % 50 == 0:
            print(f"[{n}/{len(rows)}]", flush=True)

    out = os.path.join(BASE, "data", "多脸扫描报告.csv")
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["文件名", "分辨率", "多脸帧",
                                          "最多脸数", "无人脸帧", "判定"])
        w.writeheader()
        w.writerows(out_rows)
    from collections import Counter
    print(f"扫描完成 {len(out_rows)} 条 -> {out}", flush=True)
    for v, c in sorted(Counter(r["判定"] for r in out_rows).items()):
        print(f"  {v}: {c}", flush=True)


if __name__ == "__main__":
    main()
