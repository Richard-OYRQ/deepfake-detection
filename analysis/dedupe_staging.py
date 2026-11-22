# -*- coding: utf-8 -*-
"""rename 前去重：内容指纹 = (文件大小, 前512KB的sha1)。
videos/ 里已有的文件指纹集合，staging 中指纹相同者 = 重复下载 → 移入 duplicates/。"""
import hashlib
import os

BASE = r"E:\deepfake"
STAGE = os.path.join(BASE, "videos_bilibili_new")
VIDEOS = os.path.join(BASE, "videos")
DUPES = os.path.join(STAGE, "duplicates")


def fp(path):
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        head = f.read(512 * 1024)
    return (size, hashlib.sha1(head).hexdigest())


known = set()
for f in os.listdir(VIDEOS):
    if f.lower().endswith((".mp4", ".mkv", ".flv")):
        try:
            known.add(fp(os.path.join(VIDEOS, f)))
        except OSError:
            pass
print(f"videos/ 已有文件指纹: {len(known)}")

os.makedirs(DUPES, exist_ok=True)
moved = 0
for f in sorted(os.listdir(STAGE)):
    if not f.lower().endswith((".mp4", ".mkv", ".flv")):
        continue
    src = os.path.join(STAGE, f)
    try:
        if fp(src) in known:
            os.replace(src, os.path.join(DUPES, f))
            moved += 1
            print(f"去重: {f}")
    except OSError:
        pass
print(f"共移走重复 {moved} 个")
