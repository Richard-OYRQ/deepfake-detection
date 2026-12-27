# -*- coding: utf-8 -*-
"""ForgeryNet 下载管线（审核通过后使用）：
1) 先下小文件（Readme + 标签）2) 解析标签筛亚洲子集 3) 按需下分卷。
用法: python forgerynet_download.py step1   （下小文件）
      python forgerynet_download.py step2   （标签解析 + 子集规划）"""
import os
import subprocess
import sys

BASE = r"E:\deepfake"
FN = os.path.join(BASE, "_forgerynet")
CLI = os.path.join(BASE, ".venv314", "Scripts", "openxlab.exe")
REPO = "OpenDataLab/ForgeryNet"

SMALL = ["/raw/Readme.txt", "/README.md", "/metafile.yaml"]


def odl(src, dst):
    subprocess.run([CLI, "dataset", "download", "--dataset-repo", REPO,
                    "--source-path", src, "--target-path", dst], check=False)


def step1():
    os.makedirs(FN, exist_ok=True)
    for s in SMALL:
        print(f"下载 {s}", flush=True)
        odl(s, FN)
    print("step1 完成", flush=True)


def step2():
    # 标签文件通常与训练集同批（tar 内）；此处先列出本地已有内容
    for root, _, files in os.walk(FN):
        for f in files:
            print(os.path.join(root, f), flush=True)
    print("step2：待标签文件就位后解析（forgerynet_labels.py）", flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "step1":
        step1()
    elif len(sys.argv) > 1 and sys.argv[1] == "step2":
        step2()
    else:
        print(__doc__)
