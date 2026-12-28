# -*- coding: utf-8 -*-
"""M16 单组训练+四卷考试链：python m16_run.py <d1|d2|e>
含双阈值判决。日志: training/m16_<mode>.log"""
import csv
import os
import subprocess
import sys
import time

BASE = r"E:\deepfake"
T = os.path.join(BASE, "training")
PY = sys.executable
MODE = sys.argv[1] if len(sys.argv) > 1 else "d1"
OUT = os.path.join(T, f"m16_{MODE}_output")
LOG = os.path.join(T, f"m16_{MODE}.log")
NAMES = {"d1": "D1 真实权重20%→25%（12族等权）", "d2": "D2 低清真实降权（真实总20%不变）",
         "e": "E组 DINOv2-S warmup复测", "d3": "D3 暗光增广（12族等权+gamma1.2~2.8）"}


def run(cmd, tag):
    with open(LOG, "a", encoding="utf-8") as log:
        log.write(f"\n===== {tag} =====\n")
        log.flush()
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           text=True, encoding="utf-8", errors="replace")
        log.write(p.stdout)
        log.flush()
        print(f"[{tag}] exit={p.returncode}", flush=True)
        return p.returncode


def acc(csv_path):
    rows = list(csv.DictReader(open(csv_path, encoding="utf-8-sig")))
    ok = sum(1 for r in rows if r.get("判定") == "✓")
    return f"{ok}/{len(rows)} = {ok/len(rows)*100:.1f}%"


def acc_num(csv_path):
    rows = list(csv.DictReader(open(csv_path, encoding="utf-8-sig")))
    return sum(1 for r in rows if r.get("判定") == "✓") / len(rows) * 100


def main():
    open(LOG, "w", encoding="utf-8").close()
    t0 = time.time()
    rc = run([PY, os.path.join(T, "m16_train.py"), MODE], f"TRAIN_{MODE}")
    if rc != 0:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("\n训练失败，终止链\n")
        return
    model = os.path.join(OUT, "best_model.pth")
    run([PY, os.path.join(T, "m5_eval_holdout.py"), model,
         os.path.join(OUT, "holdout_detail.csv")], "EXAM_holdout")
    run([PY, os.path.join(T, "m5_eval_exam2.py"), model, "rgb",
         os.path.join(OUT, "exam2_detail.csv")], "EXAM_exam2")
    run([PY, os.path.join(T, "m6_eval_exam3.py"), model,
         os.path.join(OUT, "exam3_detail.csv")], "EXAM_exam3")
    run([PY, os.path.join(T, "m7_eval_exam4.py"), model,
         os.path.join(OUT, "exam4_detail.csv")], "EXAM_exam4")
    try:
        s = [f"M16-{MODE}（{NAMES[MODE]}）",
             f"完成时间: {time.strftime('%Y-%m-%d %H:%M')}",
             f"留出集: {acc(os.path.join(OUT, 'holdout_detail.csv'))}",
             f"考卷2: {acc(os.path.join(OUT, 'exam2_detail.csv'))}",
             f"考卷3: {acc(os.path.join(OUT, 'exam3_detail.csv'))}",
             f"考卷4: {acc(os.path.join(OUT, 'exam4_detail.csv'))}",
             f"总耗时: {(time.time()-t0)/60:.0f} 分钟"]
        h = acc_num(os.path.join(OUT, "holdout_detail.csv"))
        e4 = acc_num(os.path.join(OUT, "exam4_detail.csv"))
        verdict = "保留（双阈值通过）" if (h >= 70 and e4 >= 75) else "退出（双阈值未通过）"
        s.append(f"双阈值判决: 留出{h:.1f}%≥70% 且 考卷4{e4:.1f}%≥75% → {verdict}")
        with open(os.path.join(OUT, "SUMMARY.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(s))
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("\n" + "\n".join(s) + f"\nM16_{MODE}_DONE\n")
        print("\n".join(s), flush=True)
    except Exception as e:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"\n汇总失败: {e}\n")


if __name__ == "__main__":
    main()
