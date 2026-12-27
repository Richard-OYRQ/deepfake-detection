# -*- coding: utf-8 -*-
"""从 ForgeryNet 分卷 .2/.3 各目录流式抽取 1000 条视频（批3，共 9000 条）。
目录: 1,3,4,5,6,7(伪造) + 16,17,18(真实)。
做法: 4GB 网格探针（区分图像/视频区）-> 二分求视频目录起点 -> 256MB 窗口流式抽取
      （窗口尾按成员偏移无缝续接）-> 检脸质检 + 官方标签。支持断点续抽。
输出: _forgerynet/extract_b3/fn{d}_{i:04d}.mp4 + extract_b3_清单.csv
"""
import csv
import os
import re
import sys
import tarfile
import time

import cv2
import requests

sys.path.insert(0, r"E:\deepfake\training")
from facecrop import _site  # noqa: E402,F401
from insightface.app import FaceAnalysis  # noqa: E402
from openxlab.dataset.commands.utility import ContextInfoNoLogin  # noqa: E402

SHARDS = ["Training.tar.2", "Training.tar.3"]
TARGETS = ["1", "3", "4", "5", "6", "7", "16", "17", "18"]
PER_DIR = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
PROBE = 16 * 1024 * 1024
WIN = 256 * 1024 * 1024
STEP = 4 * 1024 * 1024 * 1024
OUTDIR = r"E:\DeepFake\_forgerynet\extract_b3"
TMP = r"E:\DeepFake\_forgerynet\_b3_tmp"
LIST_TAR = r"E:\DeepFake\_forgerynet\OpenDataLab___ForgeryNet\raw\training\list\Training.tar"
CSV_PATH = os.path.join(OUTDIR, "extract_b3_清单.csv")
SHARD_SIZE = 107374182400

ctx = ContextInfoNoLogin()
client = ctx.get_client()
api = client.get_api()
H = api.http_authorization_header()
CK = api.odl_cookie
_url_cache = {}


def resolve(shard):
    if shard in _url_cache:
        return _url_cache[shard]
    r = requests.get(f"{api.host}/datasets/resolve/40/main/raw/training/{shard}",
                     headers=H, cookies=CK, allow_redirects=False, timeout=60)
    if r.status_code != 302:
        raise RuntimeError(f"resolve {shard} 失败: {r.status_code}")
    _url_cache[shard] = r.headers["Location"]
    return _url_cache[shard]


def fetch_range(shard, start, size, out, tries=5):
    url = resolve(shard)
    last = None
    for i in range(tries):
        try:
            h = {"Range": f"bytes={start}-{start + size - 1}"}
            r = requests.get(url, headers=h, stream=True, timeout=180)
            if r.status_code in (401, 403):  # 链接过期，重取
                _url_cache.pop(shard, None)
                url = resolve(shard)
                continue
            if r.status_code != 206:
                raise RuntimeError(f"Range 失败: status={r.status_code}")
            with open(out, "wb") as f:
                for chunk in r.iter_content(1024 * 1024):
                    f.write(chunk)
            return
        except (requests.exceptions.RequestException, RuntimeError) as e:
            last = e
            print(f"    下载重试 {i + 1}/{tries} @ {start >> 20}MB: {type(e).__name__}", flush=True)
            time.sleep(2 ** i)
    raise RuntimeError(f"下载失败 @ {start}: {last}")


def dir_of(name):
    """成员名 -> 编号目录（兼容 'train_release//19/...' 双斜杠与 '19/...'）。"""
    parts = [p for p in name.split("/") if p]
    if not parts:
        return ""
    if parts[0] in ("train_release", "train_video_release", "train_mask_release", "Training"):
        return parts[1] if len(parts) > 1 else parts[0]
    return parts[0]


def probe(shard, off):
    """返回 (kind, dir)。kind: 'v'=视频区, 'i'=图像/其他。"""
    p = os.path.join(TMP, f"probe.bin")
    try:
        fetch_range(shard, off, PROBE, p)
    except RuntimeError as e:
        print(f"    probe @ {off // (2**30)}GB 失败: {e}", flush=True)
        return None
    with open(p, "rb") as f:
        buf = f.read(PROBE)
        idx = buf.find(b"ustar")
        if idx < 0:
            return None
        f.seek(idx - 257)
        t = tarfile.open(fileobj=f, mode="r|")
        kind = None
        d = None
        n = 0
        try:
            for m in t:
                if not m.isfile():
                    continue
                if d is None:
                    d = dir_of(m.name)
                if m.name.endswith(".mp4"):
                    kind = "v"
                    break
                n += 1
                if n > 200:
                    kind = "i"
                    break
        except tarfile.ReadError:
            pass
    return (kind or "i", d or "")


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


def find_start(shard, pts, target):
    """二分求 'v' 区 target 目录起点。pts: [(off, kind, dir)]。"""
    same = [(o, k) for o, k, d in pts if k == "v" and d == target]
    if not same:
        return None
    hi = same[0][0]
    prev = [(o, k, d) for o, k, d in pts if o < hi and not (k == "v" and d == target)]
    lo = prev[-1][0] if prev else 0
    while hi - lo > 64 * 1024 * 1024:
        mid = (lo + hi) // 2
        pk = probe(shard, mid)
        if pk and pk[0] == "v" and pk[1] == target:
            hi = mid
        else:
            lo = mid
    return hi


def count_existing(target):
    n = 0
    if os.path.isdir(OUTDIR):
        n = len([f for f in os.listdir(OUTDIR)
                 if f.startswith(f"fn{target}_") and f.endswith(".mp4")])
    return n


def extract_dir(app, labels, shard, start, target, per_dir, rows):
    """从 start 流式抽取 target 目录 per_dir 条质检通过的视频（支持续抽）。"""
    pos = start
    collected = count_existing(target)
    skip = collected  # 已落盘条数直接跳过
    print(f"    目录 {target} 已有 {collected} 条，从第 {collected + 1} 条续抽", flush=True)
    fail_streak = 0
    while collected < per_dir:
        win = os.path.join(TMP, f"win.bin")
        try:
            fetch_range(shard, pos, WIN, win)
            fail_streak = 0
        except RuntimeError as e:
            fail_streak += 1
            print(f"    窗口下载失败 @ {pos}: {e}（连续失败 {fail_streak}）", flush=True)
            if fail_streak >= 5:
                print(f"    目录 {target} 中止：网络连续失败", flush=True)
                return collected
            continue
        consumed = 0
        no_mp4 = 0
        try:
            with open(win, "rb") as f:
                buf = f.read(16 * 1024 * 1024)
                idx = buf.find(b"ustar")
                if idx < 0:
                    pos += WIN // 2
                    continue
                f.seek(idx - 257)
                t = tarfile.open(fileobj=f, mode="r|")
                for m in t:
                    if not m.isfile():
                        continue
                    if dir_of(m.name) != target:
                        return collected  # 目录结束
                    if not m.name.endswith(".mp4"):
                        no_mp4 += 1
                        if no_mp4 > 500:
                            return collected  # 图像区，视频已尽
                        continue
                    no_mp4 = 0
                    if skip > 0:
                        t.extractfile(m).read()
                        consumed = f.tell()
                        skip -= 1
                        continue
                    data = t.extractfile(m).read()
                    consumed = f.tell()
                    name = f"fn{target}_{collected:04d}.mp4"
                    path = os.path.join(OUTDIR, name)
                    with open(path, "wb") as fh:
                        fh.write(data)
                    cap = cv2.VideoCapture(path)
                    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
                    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
                    dur = total / fps if fps > 0 else 0
                    cap.set(cv2.CAP_PROP_POS_MSEC, dur * 0.5 * 1000)
                    ret, img = cap.read()
                    cap.release()
                    if not ret:
                        os.remove(path)
                        continue
                    faces = app.get(img)
                    if not faces:
                        os.remove(path)
                        continue
                    f2 = max(faces, key=lambda x: (x.bbox[2] - x.bbox[0]) * (x.bbox[3] - x.bbox[1]))
                    g = getattr(f2, "gender", None)
                    a = getattr(f2, "age", None)
                    h = re.findall(r"[0-9a-f]{32}", m.name)[-1]
                    lbl = labels.get(h)
                    rows.append({"文件名": name, "来源目录": f"ForgeryNet/{target}",
                                 "宽": img.shape[1], "高": img.shape[0],
                                 "性别": "男" if g == 1 else "女" if g == 0 else "?",
                                 "年龄": int(a) if a is not None else -1,
                                 "真伪": "伪造" if lbl and lbl[0] == "1" else "真实" if lbl else "?",
                                 "三元标签": lbl[1] if lbl else "?",
                                 "16类标签": lbl[2] if lbl else "?",
                                 "官方路径": lbl[3] if lbl else "?"})
                    collected += 1
                    if collected % 50 == 0:
                        print(f"    目录{target}: {collected}/{per_dir}（流偏移 {pos >> 20}MB）", flush=True)
                    if collected >= per_dir:
                        break
        except tarfile.ReadError:
            pass  # 窗口尾截断，按成员偏移续接
        finally:
            try:
                os.remove(win)
            except OSError:
                pass
        if consumed <= 0:
            pos += WIN // 2
        else:
            pos += consumed
    return collected


def write_csv(rows):
    fields = ["文件名", "来源目录", "宽", "高", "性别", "年龄", "真伪", "三元标签", "16类标签", "官方路径"]
    with open(CSV_PATH, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    os.makedirs(TMP, exist_ok=True)
    labels = label_map()
    print(f"标签表: {len(labels)} 条", flush=True)

    app = FaceAnalysis(name="buffalo_l", root=r"E:\deepfake\_swap_models",
                       providers=["CPUExecutionProvider"])
    app.prepare(ctx_id=0, det_size=(640, 640))

    # 恢复已有清单
    rows = []
    if os.path.exists(CSV_PATH):
        with open(CSV_PATH, encoding="utf-8-sig") as fh:
            rows = list(csv.DictReader(fh))
        print(f"恢复清单 {len(rows)} 行", flush=True)

    # 1) 网格扫描 .2/.3
    pts = []
    for shard in SHARDS:
        print(f"扫描 {shard} ...", flush=True)
        for i in range(int(SHARD_SIZE // STEP)):
            off = i * STEP
            pk = probe(shard, off)
            if pk and pk[1]:
                pts.append((shard, off, pk[0], pk[1]))
                print(f"  {shard} @ {off // (2**30)}GB -> [{pk[0]}] {pk[1]}", flush=True)

    # 2) 逐目录定位起点并抽取
    for tg in TARGETS:
        print(f"===== 目录 {tg} =====", flush=True)
        tg_pts = [(s, o) for s, o, k, d in pts if k == "v" and d == tg]
        if not tg_pts:
            print(f"  网格未命中视频区，跳过（需更细扫描）", flush=True)
            continue
        shard, first = tg_pts[0]
        same_shard = [(o, k, d) for s, o, k, d in pts if s == shard]
        start = find_start(shard, same_shard, tg)
        if start is None:
            start = first
        print(f"  起点: {shard} @ {start >> 20}MB（网格首个命中 {first >> 20}MB）", flush=True)
        k = extract_dir(app, labels, shard, start, tg, PER_DIR, rows)
        print(f"  目录 {tg}: 完成 {k}/{PER_DIR}", flush=True)
        write_csv(rows)

    write_csv(rows)
    print(f"批3完成: 共 {len(rows)} 条 -> {OUTDIR}", flush=True)


if __name__ == "__main__":
    main()
