# -*- coding: utf-8 -*-
"""DeeperForensics-1.0 分卷下载器（OpenDataLab 直链，断点续传）。
顺序下载：manipulated_videos_part_00 → source_videos_part_00（真伪各约 10.7GB）。
用法: python fetch_df10.py [仅下伪造|仅下真实|两者]
"""
import os
import sys
import time

import requests

sys.path.insert(0, r"E:\deepfake\_forgerynet")
from openxlab.dataset.commands.utility import ContextInfoNoLogin  # noqa: E402

BASE = r"E:\DeepFake\data_ingest\deeperforensics"
DATASET_ID = 10
TARGETS = {
    "fake": "raw/manipulated_videos_part_00.zip",
    "real": "raw/source_videos_part_00.zip",
}
MODE = sys.argv[1] if len(sys.argv) > 1 else "both"
if MODE in ("fake", "real"):
    TARGETS = {MODE: TARGETS[MODE]}

ctx = ContextInfoNoLogin()
api = ctx.get_client().get_api()


def signed_url(name):
    return api.get_dataset_download_urls(DATASET_ID, {"name": name})


def download(name, dest):
    if os.path.exists(dest):
        have = os.path.getsize(dest)
        print(f"{name} 已有 {have/2**30:.2f}GB，续传", flush=True)
    else:
        have = 0
    for attempt in range(30):
        try:
            url = signed_url(name)
            headers = {}
            if have:
                headers["Range"] = f"bytes={have}-"
            with requests.get(url, headers=headers, stream=True, timeout=300) as r:
                if r.status_code not in (200, 206):
                    print(f"状态 {r.status_code}，60秒后重试", flush=True)
                    time.sleep(60)
                    continue
                mode = "ab" if have else "wb"
                with open(dest, mode) as f:
                    for chunk in r.iter_content(4 * 1024 * 1024):
                        f.write(chunk)
                        have += len(chunk)
                print(f"{name} 下载完成: {have/2**30:.2f}GB", flush=True)
                return True
        except Exception as e:
            print(f"{name} 异常 {type(e).__name__}: {str(e)[:80]}，60秒后重试", flush=True)
            time.sleep(60)
    return False


def main():
    os.makedirs(BASE, exist_ok=True)
    for tag, name in TARGETS.items():
        dest = os.path.join(BASE, name.rsplit("/", 1)[-1])
        ok = download(name, dest)
        print(f"{tag}: {'完成' if ok else '失败'}", flush=True)
    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
