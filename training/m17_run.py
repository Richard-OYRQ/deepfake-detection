# -*- coding: utf-8 -*-
"""M17 ArcFace 训练+四卷考试链（骨干A/B，含双阈值判决）。日志: training/m17_arcface.log"""
import csv
import os
import subprocess
import sys
import time

BASE = r"E:\deepfake"
T = os.path.join(BASE, "training")
PY = sys.executable
MODE = "arcface"
OUT = os.path.join(T, "m17_arcface_output")
LOG = os.path.join(T, "m17_arcface.log")
NAMES = {"arcface": "ArcFace IR-SE-50 人脸预训练骨干（12族等权采样）"}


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
    rc = run([PY, os.path.join(T, "m17_train_arcface.py")], "TRAIN_arcface")
    if rc != 0:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("\n训练失败，终止链\n")
        return
    model = os.path.join(OUT, "best_model.pth")
    run([PY, os.path.join(T, "m8_eval_any.py"), "holdout", "arcface", model,
         os.path.join(OUT, "holdout_detail.csv")], "EXAM_holdout")
    run([PY, os.path.join(T, "m8_eval_any.py"), "exam2", "arcface", model,
         os.path.join(OUT, "exam2_detail.csv")], "EXAM_exam2")
    run([PY, os.path.join(T, "m8_eval_any.py"), "exam3", "arcface", model,
         os.path.join(OUT, "exam3_detail.csv")], "EXAM_exam3")
    run([PY, os.path.join(T, "m8_eval_any.py"), "exam4", "arcface", model,
         os.path.join(OUT, "exam4_detail.csv")], "EXAM_exam4")
    try:
        s = ["M17 ArcFace IR-SE-50（人脸预训练骨干，12族等权采样）",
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
            f.write("\n" + "\n".join(s) + f"\nM17_arcface_DONE\n")
        print("\n".join(s), flush=True)
    except Exception as e:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"\n汇总失败: {e}\n")


if __name__ == "__main__":
    main()
