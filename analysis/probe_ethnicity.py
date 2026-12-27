# -*- coding: utf-8 -*-
"""人脸种族探针：从 extract19(真实3500) 与 extract_b3(伪造602) 均匀抽样，
取中帧最大人脸 1.5 倍框裁剪到 224，拼 6x6 蒙太奇页供目检。
输出 _forgerynet/_face_probe/{real,fake}_page{i}.jpg + mapping.csv
用法: python probe_ethnicity.py [每池抽样数]
"""
import csv
import os
import sys

import cv2

sys.path.insert(0, r"E:\deepfake\training")
from facecrop import get_app  # noqa: E402

BASE = r"E:\DeepFake\_forgerynet"
OUT = os.path.join(BASE, "_face_probe")
N_PER = int(sys.argv[1]) if len(sys.argv) > 1 else 150
COLS = 6
LABEL_H = 12

POOLS = [
    ("real", os.path.join(BASE, "extract19"), 3500),
    ("fake", os.path.join(BASE, "extract_b3"), 602),
]


def mid_face(app, path):
    cap = cv2.VideoCapture(path)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    if total <= 0:
        cap.release()
        return None
    cap.set(cv2.CAP_PROP_POS_MSEC, (total / fps) * 0.5 * 1000)
    ret, img = cap.read()
    cap.release()
    if not ret or img is None:
        return None
    faces = app.get(img)
    if not faces:
        return None
    f = max(faces, key=lambda x: (x.bbox[2] - x.bbox[0]) * (x.bbox[3] - x.bbox[1]))
    x1, y1, x2, y2 = map(int, f.bbox)
    h, w = img.shape[:2]
    mw, mh = (x2 - x1) * 0.75, (y2 - y1) * 0.75
    x1 = max(0, int(x1 - mw)); y1 = max(0, int(y1 - mh * 1.6))
    x2 = min(w, int(x2 + mw)); y2 = min(h, int(y2 + mh * 0.7))
    if x2 - x1 < 20 or y2 - y1 < 20:
        return None
    return cv2.resize(img[y1:y2, x1:x2], (224, 224))


def sample_files(files, n):
    files = sorted(files)
    if len(files) <= n:
        return files
    step = len(files) / n
    return [files[int(i * step)] for i in range(n)]


def main():
    os.makedirs(OUT, exist_ok=True)
    app = get_app()
    mapping = []
    for tag, src, _total in POOLS:
        files = [f for f in os.listdir(src) if f.endswith(".mp4")]
        chosen = sample_files(files, N_PER)
        crops = []
        for fname in chosen:
            path = os.path.join(src, fname)
            img = mid_face(app, path)
            if img is None:
                continue
            crops.append((fname, img))
            mapping.append([tag, fname, src])
        pages = (len(crops) + COLS * COLS - 1) // (COLS * COLS)
        for p in range(pages):
            tiles = []
            for (fname, img) in crops[p * COLS * COLS:(p + 1) * COLS * COLS]:
                tile = cv2.copyMakeBorder(img, 0, LABEL_H, 0, 0,
                                          cv2.BORDER_CONSTANT, value=(20, 20, 20))
                cv2.putText(tile, fname.replace(".mp4", ""), (4, 224 + 9),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.32, (255, 255, 255), 1)
                tiles.append(tile)
            rows = []
            for r in range(COLS):
                seg = tiles[r * COLS:(r + 1) * COLS]
                if not seg:
                    break
                blank = cv2.copyMakeBorder(seg[0][:, :0].copy(), 0, LABEL_H, 0, 0,
                                           cv2.BORDER_CONSTANT, value=(20, 20, 20))
                while len(seg) < COLS:
                    seg.append(blank)
                rows.append(cv2.hconcat(seg))
            page = cv2.vconcat(rows)
            out_path = os.path.join(OUT, f"{tag}_page{p}.jpg")
            cv2.imwrite(out_path, page, [cv2.IMWRITE_JPEG_QUALITY, 88])
            print(f"{tag} 第{p}页: {out_path}", flush=True)
        print(f"{tag}: 抽取 {len(chosen)} 条，检出人脸 {len(crops)} 张", flush=True)
    with open(os.path.join(OUT, "mapping.csv"), "w", newline="",
              encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["标签", "文件名", "来源目录"])
        w.writerows(mapping)
    print("done", flush=True)


if __name__ == "__main__":
    main()
