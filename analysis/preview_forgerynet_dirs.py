# -*- coding: utf-8 -*-
"""从 ForgeryNet 训练分卷里按目录各抽 5 条视频做预览（不整卷下载）。
目录 1,3,4,5,6,7(伪造) 与 16,17,18(真实)。
做法：resolve 接口拿 presigned 直链 -> HTTP Range 抓 16MB 探针建立布局图
      -> 对每个目标目录在所在桶抓 200MB 窗口，流式抽前 5 条 mp4。
输出: _forgerynet/preview/dir{d}_{i:02d}.mp4 + preview_清单.csv（含官方真伪标签）
"""
import os
import re
import sys
import tarfile
import time

import requests

sys.path.insert(0, r"E:\deepfake\training")
from openxlab.dataset.commands.utility import ContextInfoNoLogin  # noqa: E402

SHARDS = {  # 分卷名 -> 大小
    "Training.tar.0": 107374182400,
    "Training.tar.1": 107374182400,
    "Training.tar.2": 107374182400,
    "Training.tar.3": 107374182400,
}
TARGETS = ["1", "3", "4", "5", "6", "7", "16", "17", "18"]
PROBE = 16 * 1024 * 1024      # 探针 16MB
WIN = 200 * 1024 * 1024       # 抽取窗口 200MB
STEP = 4 * 1024 * 1024 * 1024 # 布局扫描步长 4GB
OUTDIR = r"E:\DeepFake\_forgerynet\preview"
TMP = r"E:\DeepFake\_forgerynet\_probe_tmp"
LIST_TAR = r"E:\DeepFake\_forgerynet\OpenDataLab___ForgeryNet\raw\training\list\Training.tar"

ctx = ContextInfoNoLogin()
client = ctx.get_client()
api = client.get_api()
H = api.http_authorization_header()
CK = api.odl_cookie

os.makedirs(OUTDIR, exist_ok=True)
os.makedirs(TMP, exist_ok=True)


def resolve(shard):
    r = requests.get(f"{api.host}/datasets/resolve/40/main/raw/training/{shard}",
                     headers=H, cookies=CK, allow_redirects=False, timeout=60)
    if r.status_code != 302:
        raise RuntimeError(f"resolve {shard} 失败: {r.status_code}")
    return r.headers["Location"]


def fetch_range(url, start, size, out):
    h = {"Range": f"bytes={start}-{start + size - 1}"}
    r = requests.get(url, headers=h, stream=True, timeout=120)
    if r.status_code != 206:
        raise RuntimeError(f"Range 不被支持/失败: status={r.status_code}")
    with open(out, "wb") as f:
        for chunk in r.iter_content(1024 * 1024):
            f.write(chunk)


def dir_of(name):
    """成员名 -> 编号目录（如 '7'）。兼容两种布局：
    'train_release/7/...'、'train_video_release/7/...'、'19/...'"""
    parts = name.split("/")
    if parts[0] in ("train_release", "train_video_release") and len(parts) > 1:
        return parts[1]
    return parts[0]


def dir_at(path):
    """返回切片内第一个合法 tar 成员所属目录，及头偏移。"""
    with open(path, "rb") as f:
        buf = f.read(16 * 1024 * 1024)
        idx = buf.find(b"ustar")
        if idx < 0:
            return None, -1
        base = idx - 257
        f.seek(base)
        t = tarfile.open(fileobj=f, mode="r|")
        for m in t:
            if m.isfile():
                return dir_of(m.name), base
    return None, -1


def label_map():
    out = {}
    with tarfile.open(LIST_TAR, "r:*") as lt:
        fh = lt.extractfile("Training/video_list.txt")
        for raw in fh.read().decode("utf-8", "replace").splitlines():
            toks = raw.split()
            if len(toks) < 4 or not toks[1].endswith(".mp4"):
                continue
            hs = re.findall(r"[0-9a-f]{32}", toks[1])
            if hs:
                out[hs[-1]] = (toks[-3], toks[-2], toks[-1], toks[1])
    return out


def extract_5(url, shard, offset, target_dir, labels, rows):
    """在 offset 处开 200MB 窗口，抽目标目录前 5 条 mp4。"""
    if not os.path.exists(TMP):
        os.makedirs(TMP, exist_ok=True)
    win = os.path.join(TMP, f"win_{target_dir}.bin")
    fetch_range(url, offset, WIN, win)
    d, base = dir_at(win)
    if d != target_dir:
        return 0
    got = []
    with open(win, "rb") as f:
        f.seek(base)
        t = tarfile.open(fileobj=f, mode="r|")
        for m in t:
            if not m.isfile() or dir_of(m.name) != target_dir:
                continue
            if not m.name.endswith(".mp4"):
                continue
            data = t.extractfile(m).read()
            h = re.findall(r"[0-9a-f]{32}", m.name)[-1]
            fn = f"dir{target_dir}_{len(got):02d}.mp4"
            with open(os.path.join(OUTDIR, fn), "wb") as fh:
                fh.write(data)
            lbl = labels.get(h)
            rows.append({"文件名": fn, "目录": target_dir, "hash": h,
                         "真伪": "伪造" if lbl and lbl[0] == "1" else "真实" if lbl else "?",
                         "三元标签": lbl[1] if lbl else "?",
                         "16类标签": lbl[2] if lbl else "?",
                         "官方路径": lbl[3] if lbl else "?"})
            got.append(fn)
            print(f"  {fn} <- {m.name[:60]}", flush=True)
            if len(got) >= 5:
                break
    os.remove(win)
    return len(got)


def main():
    labels = label_map()
    print(f"标签表: {len(labels)} 条", flush=True)
    rows = []

    # 1) 布局扫描：对每个分卷按 STEP 步长探针，记录 offset -> dir
    layout = []  # (shard, offset, dir)
    for shard, size in SHARDS.items():
        url = resolve(shard)
        print(f"{shard} 直链已获取", flush=True)
        n = int(size // STEP)
        for i in range(n):
            off = i * STEP
            p = os.path.join(TMP, f"probe_{shard}_{i}.bin")
            try:
                fetch_range(url, off, PROBE, p)
            except RuntimeError as e:
                print(f"  探针失败 off={off}: {e}", flush=True)
                continue
            d, _ = dir_at(p)
            os.remove(p)
            if d:
                layout.append((shard, off, d))
                print(f"  {shard} @ {off // (2**30):>3}GB -> 目录 {d}", flush=True)
            time.sleep(0.3)

    # 2) 每个目标目录：找第一个命中桶，抽 5 条
    for tg in TARGETS:
        print(f"=== 目录 {tg} ===", flush=True)
        hits = [(s, o) for s, o, d in layout if d == tg]
        if not hits:
            print(f"  布局图中未命中（可能需更细探针）", flush=True)
            continue
        shard, off = hits[0]
        url = resolve(shard)
        k = extract_5(url, shard, off, tg, labels, rows)
        if k < 5:
            for shard2, off2 in hits[1:]:
                url = resolve(shard2)
                k += extract_5(url, shard2, off2, tg, labels, rows)
                if k >= 5:
                    break
        print(f"  目录 {tg}: 已抽 {k}/5", flush=True)

    # 3) 写清单
    import csv
    out_csv = os.path.join(OUTDIR, "preview_清单.csv")
    with open(out_csv, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=["文件名", "目录", "hash", "真伪", "三元标签", "16类标签", "官方路径"])
        w.writeheader()
        w.writerows(rows)
    print(f"完成: {len(rows)} 条 -> {OUTDIR} + {out_csv}", flush=True)


if __name__ == "__main__":
    main()
