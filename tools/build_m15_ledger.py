# -*- coding: utf-8 -*-
"""M15 双阈值再试入：建账本 + 补抽帧（2026-12-27）。
与 M14 的三处修正：
① 考卷4 已冻结：以 M14 的 CHN-DF 选择为基础，剔除与考卷4 重叠的条目，按类补足
   （最大缓存复用 + 与 M14 最大可比）；
② 真实层族总权重保持 20%（M14 实际为 3/12=25%，真实侧反而被低清样本干扰）；
③ 干净 A/B：M13完整版 7954 行的划分原样冻结，只给新增 1000 条 CHN-DF 按族 6:2:2 分配
   （train 600/val 200/test 200），单一变量 = 加入 CHN-DF。
输出：data/划分结果_M15.csv"""
import csv
import os
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor

BASE = r"E:\DeepFake"
CHN = os.path.join(BASE, "data_ingest", "CHN-DF")
CACHE = os.path.join(BASE, "data", "frames_cache")
K = 5
SEED = 20261227
METHODS = ["fomm", "fsgan", "simswap", "motion-cos"]


def method_of(fname):
    for m in METHODS:
        if m in fname:
            return m
    return None  # tts/纯音频等非视觉方法


def probe_wh(sub, fname):
    import cv2
    cap = cv2.VideoCapture(os.path.join(CHN, sub, fname))
    if not cap.isOpened():
        cap.release()
        return None
    ok, frame = cap.read()
    cap.release()
    if not ok:
        return None
    h, w = frame.shape[:2]
    return w, h


def init_worker():
    from facecrop import crop_face_neck
    init_worker.crop = crop_face_neck


def extract_one(args):
    nid, sub, fname = args
    import cv2
    paths = [os.path.join(CACHE, f"{nid}_{i}.jpg") for i in range(K)]
    cap = cv2.VideoCapture(os.path.join(CHN, sub, fname))
    if not cap.isOpened():
        return (nid, "fail")
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    dur = total / fps if fps > 0 else 0
    ok = 0
    for i in range(K):
        t = dur * (0.2 + 0.6 * i / (K - 1)) * 1000
        cap.set(cv2.CAP_PROP_POS_MSEC, t)
        ret, frame = cap.read()
        if not ret:
            continue
        frame, _found = init_worker.crop(frame)
        h, w = frame.shape[:2]
        s = 256 / min(h, w)
        frame = cv2.resize(frame, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
        cv2.imwrite(paths[i], frame, [cv2.IMWRITE_JPEG_QUALITY, 92])
        ok += 1
    cap.release()
    return (nid, "ok" if ok == K else f"partial{ok}")


def main():
    rng = random.Random(SEED)
    sys.path.insert(0, os.path.join(BASE, "training"))

    # ---------------- 1) 考卷4 排除 ----------------
    exam4 = list(csv.DictReader(open(os.path.join(BASE, "data", "第四考试卷清单.csv"),
                                     encoding="utf-8-sig")))
    e4 = {r["文件名"] for r in exam4}
    print(f"考卷4 排除 {len(e4)} 条", flush=True)

    # ---------------- 2) M14 选择为基础，剔除重叠，按类补足 ----------------
    m14 = list(csv.DictReader(open(os.path.join(BASE, "data", "划分结果_M14_含CHNDF.csv"),
                                   encoding="utf-8-sig")))
    m14map = {(r["来源"], r["文件名"]): r for r in m14 if r["来源"] == "CHN-DF"}
    keep_real = [r for r in m14map.values() if r["标签"] == "real" and r["文件名"] not in e4]
    keep_fake = {m: [r for r in m14map.values()
                     if r["标签"] == "fake" and method_of(r["文件名"]) == m
                     and r["文件名"] not in e4] for m in METHODS}

    real_all = sorted(os.listdir(os.path.join(CHN, "real")))
    fake_all = sorted(os.listdir(os.path.join(CHN, "fake")))
    used = {r["文件名"] for r in keep_real}
    for rs in keep_fake.values():
        used |= {r["文件名"] for r in rs}
    pool_real = [f for f in real_all if f not in e4 and f not in used]
    pools_fake = {m: [f for f in fake_all if method_of(f) == m and f not in e4 and f not in used]
                  for m in METHODS}

    need_real = 500 - len(keep_real)
    need_fake = {m: 125 - len(keep_fake[m]) for m in METHODS}
    print(f"M14 基座保留: 真{len(keep_real)}/伪{sum(len(v) for v in keep_fake.values())}，"
          f"需补 真{need_real}/伪{sum(need_fake.values())}", flush=True)
    assert need_real >= 0 and all(v >= 0 for v in need_fake.values())

    top_real = rng.sample(pool_real, need_real)
    top_fake = {m: rng.sample(pools_fake[m], need_fake[m]) for m in METHODS}
    assert sum(need_fake.values()) + need_real <= 200, "补足量异常"

    # ---------------- 3) 行组装（复用编号 / 新编号） ----------------
    base = list(csv.DictReader(open(os.path.join(BASE, "data", "划分结果.csv"), encoding="utf-8-sig")))
    nid = max(int(r["编号"]) for r in m14) + 1
    rows_new, need_frames = [], []

    def add_row(src_row, fname, label):
        nonlocal nid
        if src_row is not None:
            rows_new.append({"编号": src_row["编号"], "来源": "CHN-DF", "文件名": fname,
                             "标签": label, "家族": src_row["家族"], "宽": src_row["宽"],
                             "高": src_row["高"], "分辨率档": src_row["分辨率档"],
                             "大小MB": src_row["大小MB"]})
        else:
            sub = "real" if label == "real" else "fake"
            wh = probe_wh(sub, fname)
            assert wh is not None, f"打不开 {sub}/{fname}"
            w, h = wh
            tier = "1080p+" if h >= 1080 else "720p" if h >= 720 else "480p" if h >= 480 else "低清"
            rows_new.append({"编号": str(nid), "来源": "CHN-DF", "文件名": fname, "标签": label,
                             "家族": "CHN-DF真实" if label == "real" else "CHN-DF伪造",
                             "宽": str(w), "高": str(h), "分辨率档": tier,
                             "大小MB": str(round(os.path.getsize(os.path.join(CHN, sub, fname)) / 1048576, 2))})
            need_frames.append((str(nid), sub, fname))
            nid += 1

    for r in keep_real:
        add_row(r, r["文件名"], "real")
    for fname in top_real:
        add_row(None, fname, "real")
    for m in METHODS:
        for r in keep_fake[m]:
            add_row(r, r["文件名"], "fake")
        for fname in top_fake[m]:
            add_row(None, fname, "fake")
    assert len(rows_new) == 1000, f"行数 {len(rows_new)} != 1000"
    assert not any(r["文件名"] in e4 for r in rows_new), "泄题！"
    print(f"CHN-DF 行 1000（复用 {1000 - len(need_frames)}，补帧 {len(need_frames)}）", flush=True)

    # ---------------- 4) 划分：新增 1000 条按族 6:2:2（原池不动） ----------------
    def assign(rows):
        rr = rng.sample(rows, len(rows))
        n = len(rr)
        n_tr, n_va = round(0.6 * n), round(0.2 * n)
        for i, r in enumerate(rr):
            r["划分"] = "train" if i < n_tr else ("val" if i < n_tr + n_va else "test")
        return rr

    real_rows = assign([dict(r) for r in rows_new if r["标签"] == "real"])
    fake_rows = assign([dict(r) for r in rows_new if r["标签"] == "fake"])
    chndf_rows = real_rows + fake_rows

    COLS = ["编号", "来源", "文件名", "标签", "家族", "宽", "高", "分辨率档", "大小MB", "划分"]
    with open(os.path.join(BASE, "data", "划分结果_M15.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for r in base:
            w.writerow({k: r[k] for k in COLS})
        for r in chndf_rows:
            w.writerow(r)
    from collections import Counter
    print("M15 账本:", len(base) + 1000, "行；新增划分:",
          dict(Counter(r["划分"] for r in chndf_rows)), flush=True)

    # ---------------- 5) 补抽帧 ----------------
    if need_frames:
        t0 = time.time()
        fail = 0
        with ProcessPoolExecutor(max_workers=4, initializer=init_worker) as ex:
            for nid, st in ex.map(extract_one, need_frames):
                if st != "ok":
                    fail += 1
                    print(f"  帧失败 {nid}: {st}", flush=True)
        print(f"补抽帧完成: {len(need_frames)} 条, 失败 {fail}, 耗时 {(time.time()-t0)/60:.1f} 分", flush=True)
        assert fail == 0, "有补帧失败，终止"
    print("M15 账本与帧缓存就绪", flush=True)


if __name__ == "__main__":
    main()
