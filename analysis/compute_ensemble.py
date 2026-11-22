# -*- coding: utf-8 -*-
"""三模型多数投票集成（零训练成本）：M2(旧数据) + M5(新数据) + M7(双流)。
逐条取多数票：>=2 个模型判假 → 假。三卷全算。"""
import csv
import os

BASE = r"E:\deepfake"
T = os.path.join(BASE, "training")

EXAMS = [
    ("考卷1", "留出集清单.csv", [
        os.path.join(T, "m2_output", "holdout_detail.csv"),
        os.path.join(T, "m5_bili_output", "exam1_detail.csv"),
        os.path.join(T, "m7_dual_output", "exam1_detail.csv"),
    ]),
    ("考卷2", "第二考试卷清单.csv", [
        os.path.join(T, "m2_output", "exam2_detail.csv"),
        os.path.join(T, "m5_bili_output", "exam2_detail.csv"),
        os.path.join(T, "m7_dual_output", "exam2_detail.csv"),
    ]),
    ("考卷3", "第三考试卷清单.csv", [
        os.path.join(T, "m5_bili_output", "exam3_detail.csv"),
        os.path.join(T, "m6_phase_output", "exam3_detail.csv"),
        os.path.join(T, "m7_dual_output", "exam3_detail.csv"),
    ]),
]

for name, truth_csv, detail_csvs in EXAMS:
    truth = {r["文件名"]: r["标签"] for r in
             csv.DictReader(open(os.path.join(BASE, "data", truth_csv),
                                 encoding="utf-8-sig"))}
    votes = {}
    for dc in detail_csvs:
        for r in csv.DictReader(open(dc, encoding="utf-8-sig")):
            v = 1 if int(r["伪造票"]) > 2 else 0
            votes.setdefault(r["文件名"], []).append(v)
    hit = fp = miss = ok = 0
    for fn, t in truth.items():
        vs = votes.get(fn, [])
        if not vs:
            continue
        pred = "fake" if sum(vs) >= 2 else "real"   # 多数票
        if t == "fake" and pred == "fake":
            hit += 1
        elif t == "fake":
            miss += 1
        elif pred == "fake":
            fp += 1
        else:
            ok += 1
    total = hit + fp + miss + ok
    print(f"{name}: 抓对伪造 {hit} | 错杀真实 {fp} | 漏掉伪造 {miss} | "
          f"总正确率 {(hit + ok) / total:.1%}", flush=True)
