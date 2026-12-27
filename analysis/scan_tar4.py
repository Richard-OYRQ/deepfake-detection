# -*- coding: utf-8 -*-
"""扫描 Training.tar.4（整包分卷的尾部切片）：跳过开头断头成员，
从下一个合法 tar 头开始读，统计成员目录结构。"""
import tarfile

PATH = r"E:\DeepFake\_forgerynet\OpenDataLab___ForgeryNet\raw\training\Training.tar.4"
CHUNK = 16 * 1024 * 1024

with open(PATH, "rb") as f:
    # 从开头找第一个 ustar 魔数（合法头在魔数前 257 字节）
    buf = f.read(CHUNK)
    idx = buf.find(b"ustar")
    if idx < 0:
        print("前 16MB 未找到合法头")
        raise SystemExit(1)
    header_start = idx - 257
    print(f"第一个合法头位置: {header_start} 字节处")
    f.seek(header_start)
    t = tarfile.open(fileobj=f, mode="r|")   # 流式读取，从头位置开始
    subs = {}
    total = 0
    try:
        for m in t:
            if not m.isfile():
                continue
            parts = m.name.split("/")
            if parts[0] in ("images", "videos") and len(parts) > 1:
                key = parts[0] + "/" + parts[1]
            else:
                key = parts[0]
            subs[key] = subs.get(key, 0) + 1
            total += 1
            if total % 20000 == 0:
                print(f"已扫 {total} 个文件...", flush=True)
    except tarfile.ReadError:
        print("流式读取结束（分卷尾部正常截断）")
    print(f"本分卷成员总数: {total}")
    for k, v in sorted(subs.items()):
        print(f"{v:>8}  {k}")
