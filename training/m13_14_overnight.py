# -*- coding: utf-8 -*-
"""夜间总链：M13完整版（7954条池）→ M14（+CHN-DF各500）顺序执行。
日志: training/overnight_master.log；完成标记: training/overnight_master_done.txt"""
import os
import subprocess
import sys
import time

BASE = r"E:\deepfake"
T = os.path.join(BASE, "training")
PY = sys.executable
LOG = os.path.join(T, "overnight_master.log")
DONE = os.path.join(T, "overnight_master_done.txt")


def main():
    with open(LOG, "a", encoding="utf-8") as log:
        log.write(f"\n===== 夜间总链启动 {time.strftime('%Y-%m-%d %H:%M:%S')} =====\n")
        for chain in ("m13_full_run.py", "m14_run.py"):
            t0 = time.time()
            log.write(f"\n----- 进入 {chain} -----\n")
            log.flush()
            p = subprocess.run([PY, os.path.join(T, chain)],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, encoding="utf-8", errors="replace")
            log.write(p.stdout)
            log.write(f"\n----- {chain} exit={p.returncode} "
                      f"耗时{(time.time()-t0)/60:.1f}分 -----\n")
            log.flush()
            if p.returncode != 0 and os.path.exists(DONE):
                os.remove(DONE)
        with open(DONE, "w", encoding="utf-8") as f:
            f.write(f"夜间总链完成 {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        log.write(f"\n===== 夜间总链完成 {time.strftime('%Y-%m-%d %H:%M:%S')} =====\n")
    print("ALL_DONE", flush=True)


if __name__ == "__main__":
    main()
