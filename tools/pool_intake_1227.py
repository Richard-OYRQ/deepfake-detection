# -*- coding: utf-8 -*-
"""训练池入池脚本（2026-12-27 凌晨执行，对应《训练池调整方案_20261227.docx》阶段一）：
① ForgeryNet 真实 3500 全量入池（新族"ForgeryNet真实"，官方标签全真实）
② DF-1.0 伪造 1000 入池（并入 DF-VAE 族；三扰动档分层抽 453/452/95）
③ CHN-DF 真伪各 500 试入（新族"CHN-DF真实/伪造"；伪造侧仅取 4 个纯视觉方法各 125——
   与方案文档"6方法各83~84"的差异：tts 官方元数据 50% 为纯音频伪造、txt_rvideo_faudio 为纯音频伪造，
   音频假视频不参与视觉训练，故排除）
④ 全池重划分 6:2:2（按家族分层抽样，seed 固定），三张考卷在池外冻结不受影响
输出：
  data/训练池清单.csv           —— 追加 5500 行（3455→8955）
  data/划分结果.csv             —— M13完整版：3454+4500=7954 行（不含 CHN-DF）
  data/划分结果_M14_含CHNDF.csv —— M14 版：8954 行（含 CHN-DF）
  data/入池记录_20261227.csv    —— 新增行的全字段账本
  data/_入池备份_20261227/      —— 旧账本备份
"""
import csv
import os
import random
import shutil
import sys

import cv2

BASE = r"E:\DeepFake"
DATA = os.path.join(BASE, "data")
SEED = 20261227
rng = random.Random(SEED)

FORG_SRC = os.path.join(BASE, "_forgerynet", "extract19")
DF1_SRC = os.path.join(BASE, "data_ingest", "deeperforensics", "fake")
CHNDF_DIR = os.path.join(BASE, "data_ingest", "CHN-DF")

BK = os.path.join(DATA, "_入池备份_20261227")
os.makedirs(BK, exist_ok=True)

# ---------------- 1) 读取现有账本 ----------------
with open(os.path.join(DATA, "划分结果.csv"), encoding="utf-8-sig") as f:
    old_split = list(csv.DictReader(f))
with open(os.path.join(DATA, "训练池清单.csv"), encoding="utf-8-sig") as f:
    old_pool = list(csv.DictReader(f))
print(f"现有划分结果 {len(old_split)} 行 / 训练池清单 {len(old_pool)} 行", flush=True)
assert len(old_pool) == 3455, f"训练池清单应为3455行，实际{len(old_pool)}"

nid_max = max(int(r["编号"]) for r in old_split)
assert nid_max == 3455, f"现有最大编号应为3455，实际{nid_max}"
nid = nid_max + 1  # 3456 起

SPLIT_COLS = ["编号", "来源", "文件名", "标签", "家族", "宽", "高", "分辨率档", "大小MB", "划分"]
POOL_COLS = ["来源", "文件名", "标签", "家族", "宽", "高", "分辨率档", "大小MB"]


def tier_of(h, w):
    h, w = int(h), int(w)
    if h >= 1080:
        return "1080p+"
    if h >= 720:
        return "720p"
    if h >= 480:
        return "480p"
    return "低清"


def probe_wh(path):
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        cap.release()
        return None
    ok, frame = cap.read()
    cap.release()
    if not ok:
        return None
    h, w = frame.shape[:2]
    return w, h


def mbsize(path):
    return round(os.path.getsize(path) / 1048576, 2)


def new_row(src, fname, label, family, wh, group, size_mb=None):
    global nid
    w, h = wh
    if size_mb is None:
        size_mb = mbsize(os.path.join(SRC_DIR[src], fname))
    row = {"编号": str(nid), "来源": src, "文件名": fname, "标签": label,
           "家族": family, "宽": str(w), "高": str(h), "分辨率档": tier_of(h, w),
           "大小MB": str(size_mb),
           "子组": group}
    nid += 1
    return row


SRC_DIR = {
    "ForgeryNet": FORG_SRC,
    "deeperforensics": DF1_SRC,
    "CHN-DF": CHNDF_DIR,  # 真实/伪造分目录，getsize 时单独处理
}


def size_chndf(fname, label):
    sub = "real" if label == "real" else "fake"
    return round(os.path.getsize(os.path.join(CHNDF_DIR, sub, fname)) / 1048576, 2)


# ---------------- 2) 新行：ForgeryNet 真实 3500 ----------------
forg = list(csv.DictReader(open(os.path.join(BASE, "_forgerynet", "extract19_清单.csv"),
                                encoding="utf-8-sig")))
assert len(forg) == 3500, f"ForgeryNet 清单应3500行，实际{len(forg)}"
assert all(r["真伪"] == "真实" for r in forg), "ForgeryNet 清单存在非真实条目"
new_rows = []
miss = []
for r in forg:
    fname = r["文件名"]
    if not os.path.exists(os.path.join(FORG_SRC, fname)):
        miss.append(fname)
        continue
    new_rows.append(new_row("ForgeryNet", fname, "real", "ForgeryNet真实",
                            (int(r["宽"]), int(r["高"])), "ForgeryNet官方全真实"))
assert not miss, f"ForgeryNet 缺文件 {len(miss)} 个: {miss[:5]}"
print(f"① ForgeryNet 真实 {len(new_rows)} 条[OK]", flush=True)

# ---------------- 3) 新行：DF-1.0 伪造 1000（三扰动档 453/452/95） ----------------
df_files = sorted(os.listdir(DF1_SRC))
tier0 = [f for f in df_files if "level_" not in f]      # 短名档
tier1 = [f for f in df_files if "level_1" in f]
tier2 = [f for f in df_files if "level_2" in f]
print(f"DF-1.0 本地三档: 短名{len(tier0)} / level_1 {len(tier1)} / level_2 {len(tier2)}", flush=True)
picks = (rng.sample(tier0, 453) + rng.sample(tier1, 452) + rng.sample(tier2, 95))
assert len(picks) == 1000
for fname in picks:
    wh = probe_wh(os.path.join(DF1_SRC, fname))
    if wh is None:
        print(f"  !! DF-1.0 打不开 {fname}，跳过", flush=True)
        continue
    grp = "短名" if "level_" not in fname else ("level_1" if "level_1" in fname else "level_2")
    new_rows.append(new_row("deeperforensics", fname, "fake", "DF-VAE(DF1.0)", wh, f"扰动档{grp}"))
print(f"② DF-1.0 伪造入池 {len(new_rows) - 3500} 条[OK]", flush=True)

# ---------------- 4) 新行：CHN-DF 真伪各 500 ----------------
chndf_real = sorted(os.listdir(os.path.join(CHNDF_DIR, "real")))
chndf_fake = sorted(os.listdir(os.path.join(CHNDF_DIR, "fake")))
methods = ["fomm", "fsgan", "simswap", "motion-cos"]
by_method = {m: [f for f in chndf_fake if m in f] for m in methods}
for m, fs in by_method.items():
    assert len(fs) >= 125, f"CHN-DF 方法 {m} 仅 {len(fs)} 条，不足125"
chndf_fake_picks = []
for m in methods:
    chndf_fake_picks += rng.sample(by_method[m], 125)
chndf_real_picks = rng.sample(chndf_real, 500)
for fname in chndf_real_picks:
    wh = probe_wh(os.path.join(CHNDF_DIR, "real", fname))
    if wh is None:
        print(f"  !! CHN-DF real 打不开 {fname}，跳过", flush=True)
        continue
    row = new_row("CHN-DF", fname, "real", "CHN-DF真实", wh, "官方真实",
                  size_mb=size_chndf(fname, "real"))
    new_rows.append(row)
for fname in chndf_fake_picks:
    wh = probe_wh(os.path.join(CHNDF_DIR, "fake", fname))
    if wh is None:
        print(f"  !! CHN-DF fake 打不开 {fname}，跳过", flush=True)
        continue
    m = next(mm for mm in methods if mm in fname)
    row = new_row("CHN-DF", fname, "fake", "CHN-DF伪造", wh, f"方法{m}",
                  size_mb=size_chndf(fname, "fake"))
    new_rows.append(row)
print(f"③ CHN-DF 入池 {len(new_rows) - 4500} 条[OK]（4视觉方法各125 + 真实500）", flush=True)
print(f"新增总计 {len(new_rows)} 条，编号 {3456}~{3455 + len(new_rows)}", flush=True)

# ---------------- 5) 防撞号校验 ----------------
seen = set()
for r in old_pool + [r for r in new_rows]:
    key = (r["来源"], r["文件名"])
    assert key not in seen, f"账本撞号: {key}"
    seen.add(key)
print("(来源,文件名) 全局唯一[OK]", flush=True)

# ---------------- 6) 备份 + 写训练池清单（追加） ----------------
for f in ["划分结果.csv", "训练池清单.csv"]:
    shutil.copy2(os.path.join(DATA, f), os.path.join(BK, f))
print("旧账本已备份到 data/_入池备份_20261227/[OK]", flush=True)

with open(os.path.join(DATA, "训练池清单.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=POOL_COLS)
    w.writeheader()
    for r in old_pool:
        w.writerow({k: r[k] for k in POOL_COLS})
    for r in new_rows:
        w.writerow({k: r[k] for k in POOL_COLS})

# ---------------- 7) 重划分 6:2:2（按家族分层，seed 固定） ----------------
def resplit(rows):
    """按家族分层 6:2:2。返回 rows（含 划分 字段）。"""
    from collections import defaultdict
    by_fam = defaultdict(list)
    for r in rows:
        by_fam[r["家族"]].append(r)
    out = []
    for fam, fam_rows in sorted(by_fam.items()):
        rr = rng.sample(fam_rows, len(fam_rows))
        n = len(rr)
        n_tr, n_va = round(0.6 * n), round(0.2 * n)
        for i, r in enumerate(rr):
            r["划分"] = "train" if i < n_tr else ("val" if i < n_tr + n_va else "test")
        out += rr
    return out


base_rows = [dict(r) for r in old_split]              # M13完整版池（不含CHN-DF）
for r in base_rows:
    r.pop("划分", None)
m13full_rows = base_rows + [dict(r) for r in new_rows if r["来源"] != "CHN-DF"]
m13full_rows = resplit(m13full_rows)

m14_rows = [dict(r) for r in old_split] + [dict(r) for r in new_rows]
for r in m14_rows:
    r.pop("划分", None)
m14_rows = resplit(m14_rows)

def write_split(path, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=SPLIT_COLS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in SPLIT_COLS})

write_split(os.path.join(DATA, "划分结果.csv"), m13full_rows)
write_split(os.path.join(DATA, "划分结果_M14_含CHNDF.csv"), m14_rows)
print(f"M13完整版划分结果 {len(m13full_rows)} 行 / M14版 {len(m14_rows)} 行[OK]", flush=True)

# ---------------- 8) 入池记录 ----------------
REC_COLS = ["编号", "来源", "文件名", "标签", "家族", "宽", "高", "分辨率档", "大小MB",
            "子组", "划分_M13完整版", "划分_M14版"]
m13map = {(r["来源"], r["文件名"]): r["划分"] for r in m13full_rows}
m14map = {(r["来源"], r["文件名"]): r["划分"] for r in m14_rows}
with open(os.path.join(DATA, "入池记录_20261227.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=REC_COLS)
    w.writeheader()
    for r in new_rows:
        key = (r["来源"], r["文件名"])
        w.writerow({"编号": r["编号"], "来源": r["来源"], "文件名": r["文件名"],
                    "标签": r["标签"], "家族": r["家族"], "宽": r["宽"], "高": r["高"],
                    "分辨率档": r["分辨率档"], "大小MB": r["大小MB"], "子组": r["子组"],
                    "划分_M13完整版": m13map.get(key, "不入池"),
                    "划分_M14版": m14map.get(key, "不入池")})

# ---------------- 9) 校验汇总 ----------------
from collections import Counter
print("\n===== M13完整版（7954）构成 =====", flush=True)
for fam, n in sorted(Counter(r["家族"] for r in m13full_rows).items()):
    print(f"  {fam}: {n}", flush=True)
print("  划分:", dict(Counter(r["划分"] for r in m13full_rows)), flush=True)
print("\n===== M14版（8954）构成 =====", flush=True)
for fam, n in sorted(Counter(r["家族"] for r in m14_rows).items()):
    print(f"  {fam}: {n}", flush=True)
print("  划分:", dict(Counter(r["划分"] for r in m14_rows)), flush=True)
# 新行分划分检查（每族三划分非空）
for fam in sorted({r["家族"] for r in new_rows}):
    sub = [r for r in m14_rows if r["家族"] == fam]
    c = Counter(r["划分"] for r in sub)
    assert all(c.get(s, 0) > 0 for s in ("train", "val", "test")), f"{fam} 某划分为空: {c}"
print("新族三分割均非空[OK] 全部校验通过", flush=True)
