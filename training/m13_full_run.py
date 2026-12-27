# -*- coding: utf-8 -*-
"""M13 完整版训练+四卷考试链（夜间自动）：
1) 训练 B0（7954条池：剔除低质后3454 + ForgeryNet真实3500 + DF-VAE伪造1000，6:2:2重划分）
2) 留出集160 / 考卷2·174 / 考卷3·100 / 考卷4·400 四卷考试
3) 汇总正确率写 SUMMARY.txt
日志: training/m13_full.log"""
import csv
import os
import subprocess
import sys
import time

BASE = r"E:\deepfake"
T = os.path.join(BASE, "training")
PY = sys.executable
OUT = os.path.join(T, "m13_full_output")
LOG = os.path.join(T, "m13_full.log")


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


def main():
    open(LOG, "w", encoding="utf-8").close()
    t0 = time.time()
    # 1) 训练
    rc = run([PY, os.path.join(T, "m13_full_train.py")], "TRAIN_m13")
    if rc != 0:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("\n训练失败，终止链\n")
        return
    model = os.path.join(OUT, "best_model.pth")
    # 2) 四卷考试
    run([PY, os.path.join(T, "m5_eval_holdout.py"), model,
         os.path.join(OUT, "holdout_detail.csv")], "EXAM_holdout")
    run([PY, os.path.join(T, "m5_eval_exam2.py"), model, "rgb",
         os.path.join(OUT, "exam2_detail.csv")], "EXAM_exam2")
    run([PY, os.path.join(T, "m6_eval_exam3.py"), model,
         os.path.join(OUT, "exam3_detail.csv")], "EXAM_exam3")
    run([PY, os.path.join(T, "m7_eval_exam4.py"), model,
         os.path.join(OUT, "exam4_detail.csv")], "EXAM_exam4")
    # 3) 汇总
    try:
        s = ["M13 完整版（3454+ForgeryNet真实3500+DF-VAE伪造1000，6:2:2重划分）",
             f"完成时间: {time.strftime('%Y-%m-%d %H:%M')}",
             f"留出集: {acc(os.path.join(OUT, 'holdout_detail.csv'))}",
             f"考卷2: {acc(os.path.join(OUT, 'exam2_detail.csv'))}",
             f"考卷3: {acc(os.path.join(OUT, 'exam3_detail.csv'))}",
             f"考卷4: {acc(os.path.join(OUT, 'exam4_detail.csv'))}",
             f"总耗时: {(time.time()-t0)/60:.0f} 分钟"]
        with open(os.path.join(OUT, "SUMMARY.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(s))
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("\n" + "\n".join(s) + "\nM13_DONE\n")
        print("\n".join(s), flush=True)
    except Exception as e:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"\n汇总失败: {e}\n")


if __name__ == "__main__":
    main()
