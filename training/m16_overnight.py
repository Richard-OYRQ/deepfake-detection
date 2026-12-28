# -*- coding: utf-8 -*-
"""M16 夜间总链：d1 → d2 → e 顺序执行。
日志: training/m16_overnight.log；完成标记: training/m16_overnight_done.txt"""
import os
import subprocess
import sys
import time

BASE = r"E:\deepfake"
T = os.path.join(BASE, "training")
PY = sys.executable
LOG = os.path.join(T, "m16_overnight.log")
DONE = os.path.join(T, "m16_overnight_done.txt")


def main():
    with open(LOG, "a", encoding="utf-8") as log:
        log.write(f"\n===== M16 夜间总链启动 {time.strftime('%Y-%m-%d %H:%M:%S')} =====\n")
        for mode in ("d1", "d2", "e"):
            t0 = time.time()
            log.write(f"\n----- 进入 {mode} -----\n")
            log.flush()
            p = subprocess.run([PY, os.path.join(T, "m16_run.py"), mode],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, encoding="utf-8", errors="replace")
            log.write(p.stdout)
            log.write(f"\n----- {mode} exit={p.returncode} "
                      f"耗时{(time.time()-t0)/60:.1f}分 -----\n")
            log.flush()
        with open(DONE, "w", encoding="utf-8") as f:
            f.write(f"M16 夜间总链完成 {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        log.write(f"\n===== M16 夜间总链完成 {time.strftime('%Y-%m-%d %H:%M:%S')} =====\n")
    print("M16_ALL_DONE", flush=True)


if __name__ == "__main__":
    main()
