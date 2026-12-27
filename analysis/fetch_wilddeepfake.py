# -*- coding: utf-8 -*-
"""WildDeepfake HF 镜像夜间下载器：每类按 tar 大小升序下载面部序列，
解出 PNG 帧直到达到目标帧数（默认 2000）。断点续传：已存在且大小一致的 tar 跳过。
输出: data_ingest/wilddeepfake/{real,fake}/<seq>/*.png + tars/ + manifest.csv + SUMMARY.txt
用法: python fetch_wilddeepfake.py [每类帧数目标]"""
import csv
import os
import sys
import tarfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

BASE = r"E:\DeepFake"
OUT = os.path.join(BASE, "data_ingest", "wilddeepfake")
TARGET = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
API = "https://hf-mirror.com/api/datasets/xingjunm/WildDeepfake/tree/main/deepfake_in_the_wild"
DL = "https://hf-mirror.com/datasets/xingjunm/WildDeepfake/resolve/main/deepfake_in_the_wild"
THREADS = 8
SUBS = [("real_train", "real"), ("fake_train", "fake")]

os.makedirs(os.path.join(OUT, "tars"), exist_ok=True)


def log(msg):
    line = f"{time.strftime('%m-%d %H:%M:%S')} {msg}"
    print(line, flush=True)
    with open(os.path.join(OUT, "fetch.log"), "a", encoding="utf-8") as f:
        f.write(line + "\n")


def list_files(sub):
    r = requests.get(f"{API}/{sub}", timeout=60)
    r.raise_for_status()
    files = [x for x in r.json() if x["type"] == "file"]
    return sorted(files, key=lambda x: x.get("size") or 0)


def download_one(sub, ent, dl_dir):
    name = ent["path"].rsplit("/", 1)[-1]
    dest = os.path.join(dl_dir, name)
    if os.path.exists(dest) and os.path.getsize(dest) == (ent.get("size") or -1):
        return dest, True
    url = f"{DL}/{sub}/{name}"
    for i in range(3):
        try:
            r = requests.get(url, stream=True, timeout=180)
            r.raise_for_status()
            tmp = dest + ".part"
            with open(tmp, "wb") as f:
                for chunk in r.iter_content(1024 * 1024):
                    f.write(chunk)
            if ent.get("size") and os.path.getsize(tmp) != ent["size"]:
                raise IOError("size mismatch")
            os.replace(tmp, dest)
            return dest, True
        except Exception as e:
            log(f"  retry {i + 1} {name}: {type(e).__name__} {e}")
            time.sleep(2 ** i)
    return None, False


def extract_frames(tar_path, frames_dir, seq):
    dest = os.path.join(frames_dir, seq)
    os.makedirs(dest, exist_ok=True)
    n = 0
    with tarfile.open(tar_path, "r:*") as t:
        for m in t:
            if m.isfile() and m.name.lower().endswith(".png"):
                parts = [p for p in m.name.split("/") if p]
                sub = parts[-2] if len(parts) >= 2 else "x"
                base = parts[-1]
                with t.extractfile(m) as src:
                    with open(os.path.join(dest, f"{sub}_{base}"), "wb") as fh:
                        fh.write(src.read())
                n += 1
    return n


def count_frames(frames_dir):
    n = 0
    if os.path.isdir(frames_dir):
        for root, _, files in os.walk(frames_dir):
            n += sum(1 for f in files if f.lower().endswith(".png"))
    return n


def run_class(sub, tag):
    frames_dir = os.path.join(OUT, tag)
    dl_dir = os.path.join(OUT, "tars", tag)  # 真伪序列号重名，必须分目录存放
    os.makedirs(frames_dir, exist_ok=True)
    os.makedirs(dl_dir, exist_ok=True)
    log(f"===== {sub} -> {tag}（目标 {TARGET} 帧）=====")
    files = list_files(sub)
    log(f"可用 tar {len(files)} 个，总大小 {sum(x.get('size') or 0 for x in files) / 2**30:.1f} GB")
    manifest = os.path.join(OUT, "manifest.csv")
    new = not os.path.exists(manifest)
    with open(manifest, "a", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["类别", "序列号", "tar大小MB", "帧数", "tar文件"])
    got = count_frames(frames_dir)
    seq = 0
    while got < TARGET and seq < len(files):
        batch = files[seq:seq + THREADS * 2]
        with ThreadPoolExecutor(THREADS) as ex:
            futs = {ex.submit(download_one, sub, ent, dl_dir): ent
                    for ent in batch}
            for fut in as_completed(futs):
                ent = futs[fut]
                name = ent["path"].rsplit("/", 1)[-1]
                path, ok = fut.result()
                if not ok or path is None:
                    seq += 1
                    continue
                try:
                    n = extract_frames(path, frames_dir, name.replace(".tar.gz", ""))
                except Exception as e:
                    log(f"  解压失败 {name}: {type(e).__name__}，跳过")
                    seq += 1
                    continue
                got += n
                with open(manifest, "a", newline="", encoding="utf-8-sig") as fh:
                    csv.writer(fh).writerow(
                        [tag, name.replace(".tar.gz", ""),
                         round(os.path.getsize(path) / 2**20, 1), n, name])
                log(f"{tag} {name}: {n} 帧，累计 {got}/{TARGET}")
                seq += 1
                if got >= TARGET:
                    break
    log(f"===== {tag} 完成: {got} 帧 =====")
    return got


def main():
    totals = {}
    for sub, tag in SUBS:
        totals[tag] = run_class(sub, tag)
    with open(os.path.join(OUT, "SUMMARY.txt"), "w", encoding="utf-8") as f:
        f.write(f"WildDeepfake 下载完成 {time.strftime('%Y-%m-%d %H:%M')}\n")
        for tag, n in totals.items():
            f.write(f"{tag}: {n} 帧\n")
    log("ALL DONE")


if __name__ == "__main__":
    main()
