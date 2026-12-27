# -*- coding: utf-8 -*-
"""M15 升格为正式训练池（2026-12-27，用户决策）。
步骤：
1) 备份现行 划分结果.csv / 训练池清单.csv → data/_M15升格备份_20261227/
2) 从 划分结果_M15.csv 取 CHN-DF 1000 行，按 (标签, 文件名) 排序重整编号为连续段
   7956~8955（与清单追加位置对齐，消除"位置≠编号"陷阱）
3) 帧缓存同步改名（两阶段改名避免覆盖碰撞）
4) 写正式 划分结果.csv（8954 行 = 原池7954 + CHN-DF 1000）与 训练池清单.csv（8955 行）
5) 同步更新 划分结果_M15.csv（实验记录与正式账本一致）
6) 校验：行数/划分分布/考卷4零重叠/帧缓存覆盖
"""
import csv
import os
import shutil

BASE = r"E:\DeepFake"
DATA = os.path.join(BASE, "data")
CACHE = os.path.join(DATA, "frames_cache")
BK = os.path.join(DATA, "_M15升格备份_20261227")
os.makedirs(BK, exist_ok=True)
K = 5

# ---------------- 1) 备份 ----------------
for f in ["划分结果.csv", "训练池清单.csv"]:
    shutil.copy2(os.path.join(DATA, f), os.path.join(BK, f))
print("现行账本已备份到 data/_M15升格备份_20261227/", flush=True)

# ---------------- 2) 取 CHN-DF 行并重整编号 ----------------
m15 = list(csv.DictReader(open(os.path.join(DATA, "划分结果_M15.csv"), encoding="utf-8-sig")))
base_rows = [r for r in m15 if r["来源"] != "CHN-DF"]
chndf_rows = [r for r in m15 if r["来源"] == "CHN-DF"]
assert len(base_rows) == 7954 and len(chndf_rows) == 1000

# 当前正式池最大编号（ForgeryNet/DF-1.0 块 3456~7955）
max_base = max(int(r["编号"]) for r in base_rows)
assert max_base == 7955, f"基础池最大编号应为7955，实际{max_base}"

chndf_sorted = sorted(chndf_rows, key=lambda r: (r["标签"], r["文件名"]))
renum = {}
new_rows = []
for i, r in enumerate(chndf_sorted):
    old = r["编号"]
    new = str(max_base + 1 + i)  # 7956 起
    renum[old] = new
    r["编号"] = new
    new_rows.append(r)
print(f"CHN-DF 1000 行编号重整：7956~{max_base + 1000}", flush=True)

# ---------------- 3) 帧缓存四阶段改名（幂等，含回滚上次失败残留 + 清理 M14 旧帧） ----------------
moved = 0
# 阶段0：回滚上次失败运行的部分改名（{new} 已存在但临时名被消耗 → 移回临时名）
for old, new in renum.items():
    if old == new:
        continue
    for i in range(K):
        src = os.path.join(CACHE, f"{new}_{i}.jpg")
        tmp = os.path.join(CACHE, f"__tmp__{old}_{i}.jpg")
        if os.path.exists(src) and not os.path.exists(tmp):
            os.rename(src, tmp)
# 阶段1：全部移到临时名（含 old==new 的行）
for old, new in renum.items():
    for i in range(K):
        src = os.path.join(CACHE, f"{old}_{i}.jpg")
        if os.path.exists(src):
            os.rename(src, os.path.join(CACHE, f"__tmp__{old}_{i}.jpg"))
# 阶段2：清理区间 7956~9083 内不属于本批的残留帧（M14 被替换的 128 个编号）
stale = 0
for n in range(max_base + 1, 9084):
    for i in range(K):
        p = os.path.join(CACHE, f"{n}_{i}.jpg")
        if os.path.exists(p):
            os.remove(p)
            stale += 1
print(f"清理 M14 残留帧 {stale} 个", flush=True)
# 阶段3：临时名归位到新编号
for old, new in renum.items():
    for i in range(K):
        tmp = os.path.join(CACHE, f"__tmp__{old}_{i}.jpg")
        if os.path.exists(tmp):
            os.rename(tmp, os.path.join(CACHE, f"{new}_{i}.jpg"))
            moved += 1
print(f"帧缓存改名 {moved} 个文件", flush=True)

# ---------------- 4) 写正式账本 ----------------
COLS = ["编号", "来源", "文件名", "标签", "家族", "宽", "高", "分辨率档", "大小MB", "划分"]
with open(os.path.join(DATA, "划分结果.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    w.writeheader()
    for r in base_rows:
        w.writerow({k: r[k] for k in COLS})
    for r in new_rows:
        w.writerow({k: r[k] for k in COLS})

POOL_COLS = ["来源", "文件名", "标签", "家族", "宽", "高", "分辨率档", "大小MB"]
# 清单恢复原始 7955 行：从备份剔除 CHN-DF 行（幂等，防重复追加）
old_pool = [r for r in csv.DictReader(open(os.path.join(BK, "训练池清单.csv"), encoding="utf-8-sig"))
            if r["来源"] != "CHN-DF"]
assert len(old_pool) == 7955, f"清单基础行数应为7955，实际{len(old_pool)}"
with open(os.path.join(DATA, "训练池清单.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=POOL_COLS)
    w.writeheader()
    for r in old_pool:
        w.writerow(r)
    for r in new_rows:  # new_rows 已按编号序 = 追加位置序
        w.writerow({k: r[k] for k in POOL_COLS})

# ---------------- 5) 同步 M15 记录账本 ----------------
with open(os.path.join(DATA, "划分结果_M15.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    w.writeheader()
    for r in base_rows + new_rows:
        w.writerow({k: r[k] for k in COLS})

# ---------------- 6) 校验 ----------------
from collections import Counter
final = list(csv.DictReader(open(os.path.join(DATA, "划分结果.csv"), encoding="utf-8-sig")))
print("正式划分结果:", len(final), "行；划分分布:", dict(Counter(r["划分"] for r in final)), flush=True)
pool_final = list(csv.DictReader(open(os.path.join(DATA, "训练池清单.csv"), encoding="utf-8-sig")))
print("训练池清单:", len(pool_final), "行", flush=True)
# 编号集合校验（划分结果为按族重划分后的乱序，校验集合而非位置；允许历史空缺 597）
nids = sorted(int(r["编号"]) for r in final)
expected = list(range(1, 8956))
expected.remove(597)
assert nids == expected, f"编号集合不对齐：{len(nids)} vs {len(expected)}"
# 清单尾部 1000 行 == CHN-DF 行（按编号序追加，位置对齐）
tail = pool_final[-1000:]
assert [r["文件名"] for r in tail] == [r["文件名"] for r in new_rows], "清单尾部与 CHN-DF 行序不一致"
print("编号集合对齐（含历史597空缺）+ 清单尾部位置=编号 ✓", flush=True)
# 考卷4 零重叠
exam4 = {r["文件名"] for r in csv.DictReader(open(os.path.join(DATA, "第四考试卷清单.csv"), encoding="utf-8-sig"))}
ov = [r for r in final if r["文件名"] in exam4 and r["来源"] == "CHN-DF"]
assert not ov, f"考卷4 泄入训练池 {len(ov)} 条！"
print("考卷4 零重叠 ✓", flush=True)
# 帧缓存覆盖
missing = []
for r in final:
    for i in range(K):
        p = os.path.join(CACHE, f"{r['编号']}_{i}.jpg")
        if not (os.path.exists(p) and os.path.getsize(p) > 0):
            missing.append((r["编号"], r["文件名"], i))
            break
print(f"帧缓存覆盖检查: {len(final)} 行中缺帧 {len(missing)} 条", flush=True)
assert not missing, f"缺帧: {missing[:5]}"
print("M15 升格完成：正式训练池 8954 条（原7954 + CHN-DF 1000）", flush=True)
