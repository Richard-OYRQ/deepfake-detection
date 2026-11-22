# -*- coding: utf-8 -*-
"""B站自动发现 + 自动质检流水线。
用法:
  python bili_auto.py discover
      用 yt-dlp 的 bilisearch 按关键词搜候选（4 个内容方向），
      初筛（时长15s-10min、剔除AI/动画/游戏类标题、去重），
      输出 data/bili候选清单.csv + urls.txt
  python bili_auto.py qc
      对 videos_bilibili_new/ 里已下载的视频质检：
      ① 分辨率 >=1080 ② 时长 15-600s ③ 抽4帧 insightface 检脸（>=2帧有脸）
      通过→留在 staging 等 rename；不通过→移入 rejected/ 并记录原因
      输出 data/bili质检报告.csv
"""
import csv
import json
import os
import subprocess
import sys
import time

import cv2

BASE = r"E:\deepfake"
STAGE = os.path.join(BASE, "videos_bilibili_new")
REJECT = os.path.join(STAGE, "rejected")
ARCHIVE = os.path.join(STAGE, "archive.txt")

KEYWORDS = [
    ("生活记录类", ["独居生活", "夫妻日常", "下班后"]),
    ("健身运动", ["帕梅拉", "普拉提", "拉伸运动"]),
    ("口播访谈", ["科普", "历史故事", "观点分享"]),
    ("美妆穿搭", ["护肤分享", "平价穿搭", "发型设计"]),
]
EXCLUDE_TITLE = ["AI", "人工智能", "数字人", "虚拟人", "动画", "动漫", "游戏",
                 "影视", "剪辑", "混剪", "预告", "二次元", "手书", "翻唱",
                 "鬼畜", "电影", "电视剧", "解说", "动画片", "CG", "3D"]
MIN_DUR, MAX_DUR = 15, 3600
PER_KEYWORD = 10


def discover():
    out = os.path.join(BASE, "data", "bili候选清单.csv")
    # 合并已有候选（防止多轮 discover 互相覆盖）
    cands = []
    if os.path.exists(out):
        cands = list(csv.DictReader(open(out, encoding="utf-8-sig")))
    done = set()
    if os.path.exists(ARCHIVE):
        for line in open(ARCHIVE, encoding="utf-8"):
            line = line.strip()
            if line.startswith("bilibili "):
                done.add(line.split()[1])
    for direction, kws in KEYWORDS:
        for kw in kws:
            cmd = [sys.executable, "-m", "yt_dlp", "-J", "--flat-playlist",
                   "--no-warnings", f"bilisearch{PER_KEYWORD}:{kw}"]
            try:
                out = subprocess.run(cmd, capture_output=True, text=True,
                                     encoding="utf-8", errors="replace",
                                     timeout=120)
                info = json.loads(out.stdout or "{}")
            except Exception as e:
                print(f"搜索失败 {kw}: {e}", flush=True)
                continue
            n = 0
            for e in info.get("entries") or []:
                if not isinstance(e, dict):
                    continue
                url = e.get("url") or ""
                vid = e.get("id") or ""
                if not url or not vid:
                    continue
                if vid in done or any(vid == c["vid"] for c in cands):
                    continue
                cands.append({"方向": direction, "关键词": kw, "vid": vid,
                              "URL": url})
                n += 1
            print(f"[{direction}|{kw}] 候选 +{n}", flush=True)
            time.sleep(4)   # 温和搜索间隔，避免接口限流

    out = os.path.join(BASE, "data", "bili候选清单.csv")
    fields = ["方向", "关键词", "vid", "URL"]
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(cands)
    with open(os.path.join(BASE, "urls.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(c["URL"] for c in cands) + "\n")
    print(f"共 {len(cands)} 个候选 -> {out} + urls.txt", flush=True)


def qc():
    sys.path.insert(0, os.path.join(BASE, "training"))
    from facecrop import get_app
    app = get_app()
    os.makedirs(REJECT, exist_ok=True)
    videos = sorted(f for f in os.listdir(STAGE)
                    if f.lower().endswith((".mp4", ".mkv", ".flv")))
    rows = []
    kept = 0
    for fn in videos:
        src = os.path.join(STAGE, fn)
        stem = fn.rsplit(".", 1)[0]
        info = {}
        jf = os.path.join(STAGE, stem + ".info.json")
        if os.path.exists(jf):
            try:
                info = json.load(open(jf, encoding="utf-8"))
            except Exception:
                info = {}
        title = info.get("title") or ""
        reasons = []
        if title and any(x.lower() in title.lower() for x in EXCLUDE_TITLE):
            reasons.append(f"标题:{title[:30]}")
        cap = cv2.VideoCapture(src)
        ok = cap.isOpened()
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        fps = cap.get(cv2.CAP_PROP_FPS) or 25
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        dur = total / fps if fps > 0 else 0
        reasons = []
        if dur < MIN_DUR or dur > MAX_DUR:
            reasons.append(f"时长{dur:.0f}s")
        if h < 1072:
            reasons.append(f"{w}x{h}")
        faces = 0
        if ok and total > 8:
            for i in range(4):
                cap.set(cv2.CAP_PROP_POS_FRAMES, int(total * (0.2 + 0.2 * i)))
                ret, frame = cap.read()
                if not ret:
                    continue
                _, found = _detect(app, frame)
                if found:
                    faces += 1
        cap.release()
        if faces < 2:
            reasons.append(f"检脸{faces}/4")
        verdict = "通过" if not reasons else "淘汰:" + ";".join(reasons)
        if verdict == "通过":
            kept += 1
        else:
            os.replace(src, os.path.join(REJECT, fn))
            jf = src + ".info.json"
            if os.path.exists(jf):
                os.replace(jf, os.path.join(REJECT, fn + ".info.json"))
        rows.append({"文件": fn, "标题": title[:40], "分辨率": f"{w}x{h}",
                     "时长s": round(dur, 1), "检脸": f"{faces}/4",
                     "结论": verdict})
        print(f"{fn}: {verdict}", flush=True)

    out = os.path.join(BASE, "data", "bili质检报告.csv")
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["文件", "标题", "分辨率", "时长s", "检脸", "结论"])
        w.writeheader()
        w.writerows(rows)
    print(f"质检完成: 通过 {kept}/{len(videos)} -> {out}", flush=True)


def _detect(app, frame):
    try:
        faces = app.get(frame)
        return frame, bool(faces)
    except Exception:
        return frame, False


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "discover":
        discover()
    elif len(sys.argv) > 1 and sys.argv[1] == "qc":
        qc()
    else:
        print(__doc__)
