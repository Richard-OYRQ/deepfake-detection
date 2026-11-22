# -*- coding: utf-8 -*-
"""集成规则对比：多数票 / 全票 / 任一票 / M5或(M2且M7) 四种规则，三卷全算。"""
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

RULES = {
    "多数票": lambda v: sum(v) >= 2,
    "全票判假": lambda v: sum(v) == 3,
    "任一判假": lambda v: sum(v) >= 1,
    "M5或双确认": lambda v: v[1] == 1 or (v[0] == 1 and v[2] == 1),
}


def metric(truth, votes, rule):
    hit = fp = miss = ok = 0
    for fn, t in truth.items():
        vs = votes.get(fn, [])
        if not vs:
            continue
        pred = "fake" if rule(vs) else "real"
        if t == "fake" and pred == "fake":
            hit += 1
        elif t == "fake":
            miss += 1
        elif pred == "fake":
            fp += 1
        else:
            ok += 1
    total = hit + fp + miss + ok
    return hit, fp, miss, (hit + ok) / total


for name, truth_csv, detail_csvs in EXAMS:
    truth = {r["文件名"]: r["标签"] for r in
             csv.DictReader(open(os.path.join(BASE, "data", truth_csv),
                                 encoding="utf-8-sig"))}
    votes = {}
    for dc in detail_csvs:
        for r in csv.DictReader(open(dc, encoding="utf-8-sig")):
            v = 1 if int(r["伪造票"]) > 2 else 0
            votes.setdefault(r["文件名"], []).append(v)
    line = [f"{name}:"]
    for rname, rule in RULES.items():
        hit, fp, miss, acc = metric(truth, votes, rule)
        line.append(f" {rname} 抓{hit}/杀{fp}/漏{miss} {acc:.1%}")
    print(" |".join(line), flush=True)
