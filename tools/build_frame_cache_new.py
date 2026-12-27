# -*- coding: utf-8 -*-
"""为 2026-12-27 入池的新数据（编号 3456~8955，5500 条）抽取训练缓存帧。
与 m1_build_frame_cache.py 口径一致：时长 20%–80% 均匀取 5 帧，
insightface 最大人脸+面颈裁剪（无脸回退原帧），短边缩放到 256 存 JPEG。
断点续跑：5 帧齐全则跳过。4 进程并行，日志 tools/new_cache_extract.log。"""
import csv
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

BASE = r"E:\DeepFake"
sys.path.insert(0, os.path.join(BASE, "training"))  # facecrop 在 training/ 下，spawn 子进程也继承此模块级修改
CACHE = os.path.join(BASE, "data", "frames_cache")
K = 5
WORKERS = 4
LOG = os.path.join(BASE, "tools", "new_cache_extract.log")

SRCDIR = {
    ("ForgeryNet", "real"): os.path.join(BASE, "_forgerynet", "extract19"),
    ("deeperforensics", "fake"): os.path.join(BASE, "data_ingest", "deeperforensics", "fake"),
    ("CHN-DF", "real"): os.path.join(BASE, "data_ingest", "CHN-DF", "real"),
    ("CHN-DF", "fake"): os.path.join(BASE, "data_ingest", "CHN-DF", "fake"),
}


def _init_worker():
    import cv2
    from facecrop import crop_face_neck
    _init_worker.cv2 = cv2
    _init_worker.crop = crop_face_neck
    return True


def extract_one(row):
    import cv2
    nid, src, fname, label = row["编号"], row["来源"], row["文件名"], row["标签"]
    paths = [os.path.join(CACHE, f"{nid}_{i}.jpg") for i in range(K)]
    if all(os.path.exists(p) and os.path.getsize(p) > 0 for p in paths):
        return (nid, "skip", "")
    try:
        cap = cv2.VideoCapture(os.path.join(SRCDIR[(src, label)], fname))
        if not cap.isOpened():
            return (nid, "fail", "打不开")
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
            frame, _found = _init_worker.crop(frame)
            h, w = frame.shape[:2]
            s = 256 / min(h, w)
            frame = cv2.resize(frame, (int(w * s), int(h * s)),
                               interpolation=cv2.INTER_AREA)
            cv2.imwrite(paths[i], frame,
                        [cv2.IMWRITE_JPEG_QUALITY, 92])
            ok += 1
        cap.release()
        if ok != K:
            return (nid, "partial", f"仅{ok}帧")
        return (nid, "ok", "")
    except Exception as e:
        return (nid, "fail", repr(e)[:120])


def main():
    rec = list(csv.DictReader(open(os.path.join(BASE, "data", "入池记录_20261227.csv"),
                                   encoding="utf-8-sig")))
    print(f"队列 {len(rec)} 条", flush=True)
    t0 = time.time()
    done = skip = fail = partial = 0
    with open(LOG, "w", encoding="utf-8") as log:
        log.write(f"开始 {time.strftime('%Y-%m-%d %H:%M:%S')} 队列{len(rec)}\n")
        with ProcessPoolExecutor(max_workers=WORKERS,
                                 initializer=_init_worker) as ex:
            futs = [ex.submit(extract_one, r) for r in rec]
            for f in as_completed(futs):
                nid, st, msg = f.result()
                if st == "ok":
                    done += 1
                elif st == "skip":
                    skip += 1
                elif st == "partial":
                    partial += 1
                    log.write(f"{nid} 部分帧 {msg}\n")
                else:
                    fail += 1
                    log.write(f"{nid} 失败 {msg}\n")
                if (done + skip + fail + partial) % 250 == 0:
                    el = time.time() - t0
                    log.write(f"进度 {done+skip+fail+partial}/{len(rec)} "
                              f"ok{done} skip{skip} fail{fail} partial{partial} "
                              f"耗时{el/60:.1f}分\n")
                    log.flush()
                    print(f"进度 {done+skip+fail+partial}/{len(rec)} "
                          f"ok{done} fail{fail} 耗时{el/60:.1f}分", flush=True)
        log.write(f"结束 {time.strftime('%Y-%m-%d %H:%M:%S')} "
                  f"ok{done} skip{skip} fail{fail} partial{partial} "
                  f"总耗时{(time.time()-t0)/60:.1f}分\n")
    print(f"完成 ok{done} skip{skip} fail{fail} partial{partial}", flush=True)
    if fail or partial:
        print("有失败/部分帧，检查 tools/new_cache_extract.log", flush=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
