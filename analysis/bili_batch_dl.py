# -*- coding: utf-8 -*-
"""B站批量下载流水线（yt-dlp）。
用法:
  python bili_batch_dl.py dl <urls.txt> [edge|chrome|none]
      urls.txt 每行一个链接（单个视频/合集/UP主主页/收藏夹均可）
      下载到 videos_bilibili_new/，按 BV 号去重（archive.txt）
      cookies: edge/chrome 从浏览器读登录态（可下 1080p）；none 免登录（最高 720p）
  python bili_batch_dl.py rename
      把 videos_bilibili_new/ 里的视频按 281 起顺序编号，移入 videos/，
      生成 data/bili新增清单.csv（文件名/宽高/大小/原标题/URL，供入库）
"""
import csv
import glob
import json
import os
import subprocess
import sys

import cv2

BASE = r"E:\deepfake"
STAGE = os.path.join(BASE, "videos_bilibili_new")
ARCHIVE = os.path.join(STAGE, "archive.txt")
START_NUM = 281          # 1-100 是留出集考卷区，严禁占用
VIDEO_EXT = (".mp4", ".mkv", ".flv")


def dl(urls_file, cookies):
    os.makedirs(STAGE, exist_ok=True)
    fmt = "bv*[height<=1080]+ba/b[height<=1080]/bv*+ba/b"
    cmd = [sys.executable, "-m", "yt_dlp",
           "-f", fmt,
           "--merge-output-format", "mp4",
           "-o", os.path.join(STAGE, "%(id)s.%(ext)s"),
           "--write-info-json",
           "--download-archive", ARCHIVE,
           "--windows-filenames",
           "--no-overwrites",
           "--retries", "5",
           "--concurrent-fragments", "4",
           "--sleep-interval", "2",
           "-a", urls_file]
    if cookies and cookies != "none":
        cmd += ["--cookies-from-browser", cookies]
    print("执行:", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=False)
    print("下载完成，去重档案:", ARCHIVE, flush=True)


def rename():
    videos = sorted(f for f in os.listdir(STAGE)
                    if f.lower().endswith(VIDEO_EXT))
    if not videos:
        print("staging 目录没有视频，先跑 dl", flush=True)
        return
    # 起始编号：videos/ 现有最大纯数字名 + 1，且不低于 281
    used = []
    for f in os.listdir(os.path.join(BASE, "videos")):
        stem = f.rsplit(".", 1)[0]
        if stem.isdigit():
            used.append(int(stem))
    start = max([START_NUM] + used) + 1 if used else START_NUM

    rows = []
    for n, fn in enumerate(videos):
        src = os.path.join(STAGE, fn)
        stem = fn.rsplit(".", 1)[0]
        jf = os.path.join(STAGE, stem + ".info.json")
        info = json.load(open(jf, encoding="utf-8")) \
            if os.path.exists(jf) else {}
        cap = cv2.VideoCapture(src)
        if cap.isOpened():
            w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            cap.release()
        else:
            print(f"不可读，跳过: {fn}", flush=True)
            continue
        size_mb = round(os.path.getsize(src) / 1048576, 2)
        new_name = f"{start + n}.mp4"
        dst = os.path.join(BASE, "videos", new_name)
        os.replace(src, dst)
        if os.path.exists(jf):
            os.replace(jf, os.path.join(STAGE, "records", new_name + ".info.json"))
        bucket = ("1080p+" if h >= 1080 else "720p" if h >= 720
                  else "480p" if h >= 480 else f"<480p({h}p)")
        rows.append({"来源": "videos", "文件名": new_name, "标签": "real",
                     "家族": "真实(中文)", "宽": w, "高": h,
                     "分辨率档": bucket, "大小MB": size_mb,
                     "原标题": info.get("title", ""),
                     "URL": info.get("webpage_url", "")})
        print(f"{fn} -> {new_name} ({w}x{h}, {size_mb}MB)", flush=True)

    os.makedirs(os.path.join(STAGE, "records"), exist_ok=True)
    out = os.path.join(BASE, "data", "bili新增清单.csv")
    fields = ["来源", "文件名", "标签", "家族", "宽", "高", "分辨率档",
              "大小MB", "原标题", "URL"]
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        wcsv = csv.DictWriter(f, fieldnames=fields)
        wcsv.writeheader()
        wcsv.writerows(rows)
    print(f"共入库 {len(rows)} 条，清单: {out}", flush=True)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
    elif sys.argv[1] == "dl":
        dl(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "none")
    elif sys.argv[1] == "rename":
        rename()
