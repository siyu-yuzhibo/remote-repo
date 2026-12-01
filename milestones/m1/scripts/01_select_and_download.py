# -*- coding: utf-8 -*-
"""
M1-EDA 数据获取脚本（公开数据集 adR6x/pest_detection_dataset）
功能：
  1) 读取全量 COCO 标注与生成元数据；
  2) 按“数据划分 × 类别组合”分层抽取视频任务（job）；
  3) 下载被抽中任务的帧图像，形成本地 EDA 样本。
运行：
  python scripts/01_select_and_download.py
"""
import json
import os
import random
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
IMG_ROOT = os.path.join(RAW, "images")
BASE = ("https://hf-mirror.com/datasets/adR6x/pest_detection_dataset/"
        "resolve/main/images")
SPLITS = ["train", "val", "test"]
JOBS_PER_SPLIT = 25

random.seed(20261205)


def load_annotations():
    data = {}
    for s in SPLITS:
        with open(os.path.join(RAW, f"{s}.json"), encoding="utf-8") as f:
            data[s] = json.load(f)
    return data


def job_frames(coco):
    """job_id -> [file_name, ...]（按文件名排序，最多取 25 帧）"""
    jobs = defaultdict(list)
    for im in coco["images"]:
        job = im["file_name"].split("/")[0]
        jobs[job].append(im["file_name"])
    return {k: sorted(v)[:25] for k, v in jobs.items()}


def composition(meta):
    return (meta["mouse_count"] > 0, meta["rat_count"] > 0,
            meta["cockroach_count"] > 0)


def select_jobs(state, split, n=JOBS_PER_SPLIT):
    """分层：先保证 8 种类别组合各至少 1 个，再补足 n 个；
       同时覆盖 pest_size_multiplier 的低/中/高三分位。"""
    pool = [x for x in state if x["split"] == split]
    by_comp = defaultdict(list)
    for x in pool:
        by_comp[composition(x)].append(x)

    chosen = []
    # 1) 每种类别组合抽 1 个（空任务也覆盖）
    for comp in sorted(by_comp):
        chosen.append(random.choice(by_comp[comp]))
    # 2) 按尺寸三分位补足
    rest = [x for x in pool if x not in chosen]
    rest.sort(key=lambda x: x.get("pest_size_multiplier", 1.0))
    for q in range(3):
        lo = len(rest) * q // 3
        hi = len(rest) * (q + 1) // 3
        bucket = rest[lo:hi]
        if bucket:
            chosen.append(random.choice(bucket))
    # 3) 随机补足到 n
    rest = [x for x in pool if x not in chosen]
    random.shuffle(rest)
    chosen.extend(rest[: max(0, n - len(chosen))])
    # 去重并截断
    seen, out = set(), []
    for x in chosen:
        if x["job_id"] not in seen:
            seen.add(x["job_id"])
            out.append(x)
    return out[:n]


def download_one(task):
    split, job_id, fname = task
    url = f"{BASE}/{split}/{fname}"
    dst = os.path.join(IMG_ROOT, split, fname)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst) and os.path.getsize(dst) > 1024:
        return "skip", fname
    for attempt in range(3):
        try:
            r = requests.get(url, timeout=60)
            if r.status_code == 200 and len(r.content) > 1024:
                with open(dst, "wb") as f:
                    f.write(r.content)
                return "ok", fname
        except Exception:
            pass
    return "fail", fname


def main():
    coco = load_annotations()
    with open(os.path.join(RAW, "generated_state.json"), encoding="utf-8") as f:
        state = json.load(f)["generated_videos"]

    selected = {}
    tasks = []
    for s in SPLITS:
        frames_by_job = job_frames(coco[s])
        jobs = select_jobs(state, s)
        selected[s] = [x["job_id"] for x in jobs]
        for x in jobs:
            for fn in frames_by_job.get(x["job_id"], []):
                tasks.append((s, x["job_id"], fn))

    print("选中任务数:", {s: len(v) for s, v in selected.items()})
    print("待下载帧数:", len(tasks))

    ok = fail = skip = 0
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(download_one, t) for t in tasks]
        for i, fut in enumerate(as_completed(futs), 1):
            status, name = fut.result()
            if status == "ok":
                ok += 1
            elif status == "skip":
                skip += 1
            else:
                fail += 1
            if i % 100 == 0:
                print(f"  {i}/{len(tasks)}  ok={ok} skip={skip} fail={fail}")

    with open(os.path.join(RAW, "selected_jobs.json"), "w",
              encoding="utf-8") as f:
        json.dump(selected, f, ensure_ascii=False, indent=2)

    print(f"完成: ok={ok} skip={skip} fail={fail}")
    if fail:
        print("存在失败文件，可重复运行本脚本续传。")
        sys.exit(1)


if __name__ == "__main__":
    main()
