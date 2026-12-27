# -*- coding: utf-8 -*-
"""人口学平衡盘点：用 insightface 的性别/年龄估计，统计训练池各族的性别、年龄分布。
输出 data/人口学盘点报告.csv（每族样本数 + 性别占比 + 年龄分布）。"""
import csv
import os
import sys
from collections import Counter

import cv2

BASE = r"E:\deepfake"
sys.path.insert(0, os.path.join(BASE, "training"))
from facecrop import get_app  # noqa: E402

SRCDIR = {
    "videos": os.path.join(BASE, "videos"),
    "外部_real": os.path.join(BASE, "外部评测集100", "real"),
    "外部_fake": os.path.join(BASE, "外部评测集100", "fake"),
}


def main():
    app = get_app()
    with open(os.path.join(BASE, "data", "训练池清单.csv"), encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    # 分组：真实(中文) 全查；其余族各抽样最多 60 条
    groups = {}
    for r in rows:
        key = r["家族"]
        groups.setdefault(key, []).append(r)
    report = []
    for fam, items in sorted(groups.items()):
        sample = items if fam == "真实(中文)" else items[:60]
        genders = Counter()
        ages = []
        checked = 0
        for r in sample:
            src = os.path.join(SRCDIR[r["来源"]], r["文件名"])
            cap = cv2.VideoCapture(src)
            total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
            dur = total / fps if fps > 0 else 0
            cap.set(cv2.CAP_PROP_POS_MSEC, dur * 0.5 * 1000)
            ret, frame = cap.read()
            cap.release()
            if not ret:
                continue
            faces = app.get(frame)
            if not faces:
                continue
            f = max(faces, key=lambda x: (x.bbox[2] - x.bbox[0]) * (x.bbox[3] - x.bbox[1]))
            g = getattr(f, "gender", None)
            a = getattr(f, "age", None)
            if g in (0, 1):
                genders["男" if g == 1 else "女"] += 1
            if a is not None:
                ages.append(int(a))
            checked += 1
        if not checked:
            continue
        n_m = genders.get("男", 0)
        n_f = genders.get("女", 0)
        age_buckets = Counter()
        for a in ages:
            age_buckets["0-17" if a < 18 else "18-35" if a < 36
                        else "36-60" if a < 61 else "60+"] += 1
        report.append({"家族": fam, "总条数": len(items), "抽查": checked,
                       "男": n_m, "女": n_f,
                       "男占比%": round(100 * n_m / (n_m + n_f), 1) if n_m + n_f else "",
                       "0-17": age_buckets.get("0-17", 0), "18-35": age_buckets.get("18-35", 0),
                       "36-60": age_buckets.get("36-60", 0), "60+": age_buckets.get("60+", 0)})
        print(f"[{fam}] 抽查 {checked} 条: 男{n_m} 女{n_f} 年龄分布 {dict(age_buckets)}",
              flush=True)
    out = os.path.join(BASE, "data", "人口学盘点报告.csv")
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(report[0].keys()))
        w.writeheader()
        w.writerows(report)
    print(f"盘点完成 -> {out}", flush=True)


if __name__ == "__main__":
    main()
