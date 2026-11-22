# -*- coding: utf-8 -*-
"""重建 bili新增清单.csv：videos/ 下 282+ 全部 B站新增文件（视频本体在，账本曾被覆盖）。
标题来源：449+ 用现有清单；318-448 用 r2 质检备份顺序对应；282-317 用对话记录的 stem 映射
+ staging 遗留 info.json。"""
import csv
import json
import os

import cv2

BASE = r"E:\deepfake"
STAGE = os.path.join(BASE, "videos_bilibili_new")
VIDEOS = os.path.join(BASE, "videos")

# 282-317 的原始 stem（来自对话中 rename 输出记录）
STEM_282_317 = {
    282: "BV158P9zTECC", 283: "BV1Fg4y1j7NS", 284: "BV1Zp4y1z7yJ_p1",
    285: "BV1Zp4y1z7yJ_p2", 286: "BV1Zp4y1z7yJ_p3", 287: "BV1Zp4y1z7yJ_p4",
    288: "BV1EvBHBpENy", 289: "BV1PdT9zcEbr", 290: "BV1Dq4y167dE",
    291: "BV1E3QxBaExf", 292: "2262872", 293: "2262873", 294: "2262987",
    295: "2262988", 296: "2263735", 297: "2419304", 298: "BV1QCsh66EDT",
    299: "BV1R8xh6VE3q", 300: "BV1Sysb6wEBS", 301: "BV1T3sb6REi1",
    302: "BV1XFyazBEvL", 303: "BV1ut411L7NE_p1", 304: "BV1ut411L7NE_p2",
    305: "BV1ut411L7NE_p6", 306: "BV1ut411L7NE_p7", 307: "BV1zbypzoEfF",
    308: "2263733", 309: "BV1CRsB6jE4E", 310: "BV1Gy4y1n7Pv",
    311: "BV1Hk4y187jF", 312: "BV1VLG46cEHb", 313: "BV1ae411D7SL",
    314: "BV1bWbnzbENW_p1", 315: "BV1bWbnzbENW_p2", 316: "BV1xV411y7c2",
    317: "BV1yW41127hq_p1",
}


def json_title(stem):
    jf = os.path.join(STAGE, stem + ".info.json")
    if os.path.exists(jf):
        try:
            j = json.load(open(jf, encoding="utf-8"))
            return j.get("title", ""), j.get("webpage_url", "")
        except Exception:
            pass
    return "", ""


# 标题源 A：r2 质检备份（318-448 顺序对应）
r2 = list(csv.DictReader(open(os.path.join(BASE, "data", "bili质检报告_r2.csv"),
                                   encoding="utf-8-sig")))
dupes = {f.rsplit(".", 1)[0] for f in os.listdir(os.path.join(STAGE, "duplicates"))
         if f.lower().endswith(".mp4")}
r2_passed = [r for r in r2 if r["结论"] == "通过"
             and r["文件"].rsplit(".", 1)[0] not in dupes]
title_318_448 = {318 + i: (r["标题"], "") for i, r in enumerate(r2_passed)}

# 标题源 B：现有清单（449+）
title_449 = {}
cur = os.path.join(BASE, "data", "bili新增清单.csv")
if os.path.exists(cur):
    for r in csv.DictReader(open(cur, encoding="utf-8-sig")):
        n = int(r["文件名"].rsplit(".", 1)[0])
        if n >= 449:
            title_449[n] = (r.get("原标题") or "", r.get("URL") or "")

rows = []
for f in sorted(os.listdir(VIDEOS)):
    stem = f.rsplit(".", 1)[0]
    if not (stem.isdigit() and int(stem) >= 282) or not f.lower().endswith(".mp4"):
        continue
    n = int(stem)
    path = os.path.join(VIDEOS, f)
    cap = cv2.VideoCapture(path)
    if cap.isOpened():
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        cap.release()
    else:
        continue
    size_mb = round(os.path.getsize(path) / 1048576, 2)
    bucket = ("1080p+" if h >= 1072 else "720p" if h >= 720
              else "480p" if h >= 480 else f"<480p({h}p)")
    title, url = "", ""
    if n in title_449:
        title, url = title_449[n]
    elif n in title_318_448:
        title, url = title_318_448[n]
    elif n in STEM_282_317:
        title, url = json_title(STEM_282_317[n])
    rows.append({"来源": "videos", "文件名": f, "标签": "real",
                 "家族": "真实(中文)", "宽": w, "高": h, "分辨率档": bucket,
                 "大小MB": size_mb, "原标题": title, "URL": url})

out = os.path.join(BASE, "data", "bili新增清单.csv")
with open(out, "w", newline="", encoding="utf-8-sig") as fh:
    wcsv = csv.DictWriter(fh, fieldnames=["来源", "文件名", "标签", "家族",
                                          "宽", "高", "分辨率档", "大小MB",
                                          "原标题", "URL"])
    wcsv.writeheader()
    wcsv.writerows(rows)
print(f"重建完成: {len(rows)} 条 -> {out}")
