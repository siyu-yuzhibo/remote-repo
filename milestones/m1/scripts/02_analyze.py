# -*- coding: utf-8 -*-
"""
M1-EDA 数据分析脚本
输入：data/raw/{train,val,test}.json、generated_state.json、images/
输出：data/processed/*.json / *.csv
运行：python scripts/02_analyze.py
"""
import hashlib
import json
import os
from collections import Counter, defaultdict

import cv2
import numpy as np
import pandas as pd
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
PROC = os.path.join(ROOT, "data", "processed")
IMG = os.path.join(RAW, "images")
SPLITS = ["train", "val", "test"]
os.makedirs(PROC, exist_ok=True)


def load():
    coco = {}
    for s in SPLITS:
        with open(os.path.join(RAW, f"{s}.json"), encoding="utf-8") as f:
            coco[s] = json.load(f)
    with open(os.path.join(RAW, "generated_state.json"), encoding="utf-8") as f:
        state = json.load(f)["generated_videos"]
    return coco, state


def dhash(img, size=8):
    img = img.convert("L").resize((size + 1, size), Image.Resampling.LANCZOS)
    a = np.asarray(img, dtype=np.int16)
    bits = (a[:, 1:] > a[:, :-1]).flatten()
    v = 0
    for b in bits:
        v = (v << 1) | int(b)
    return v


def hamming(a, b):
    return int(bin(a ^ b).count("1"))


def annotation_stats(coco):
    rows, box_rows = [], []
    integrity = defaultdict(int)
    for s in SPLITS:
        d = coco[s]
        imgs = {im["id"]: im for im in d["images"]}
        cats = {c["id"]: c["name"] for c in d["categories"]}
        ann_by_img = defaultdict(list)
        for a in d["annotations"]:
            ann_by_img[a["image_id"]].append(a)
            x, y, w, h = a["bbox"]
            box_rows.append({
                "split": s, "image_id": a["image_id"],
                "category": cats[a["category_id"]],
                "x": x, "y": y, "w": w, "h": h,
                "area": a.get("area", w * h),
                "area_norm": a.get("area", w * h) / (imgs[a["image_id"]]["width"]
                                                     * imgs[a["image_id"]]["height"]),
                "size_px": float(np.sqrt(max(a.get("area", w * h), 0))),
                "aspect": (w / h) if h > 0 else np.nan,
                "cx_norm": (x + w / 2) / imgs[a["image_id"]]["width"],
                "cy_norm": (y + h / 2) / imgs[a["image_id"]]["height"],
            })
            # integrity checks
            if not all(k in a for k in ("id", "image_id", "category_id", "bbox")):
                integrity["缺少必需字段"] += 1
            if a["image_id"] not in imgs:
                integrity["image_id 悬空"] += 1
            if a["category_id"] not in cats:
                integrity["category_id 悬空"] += 1
            if w <= 0 or h <= 0:
                integrity["宽或高<=0"] += 1
            if x < 0 or y < 0:
                integrity["坐标<0"] += 1
            if x + w > imgs[a["image_id"]]["width"] + 1e-6 or \
               y + h > imgs[a["image_id"]]["height"] + 1e-6:
                integrity["越界"] += 1
            if abs(a.get("area", w * h) - w * h) > 0.01 * max(w * h, 1):
                integrity["area与bbox不一致"] += 1
            if a.get("iscrowd", 0) != 0:
                integrity["iscrowd!=0"] += 1
        for im in d["images"]:
            n = len(ann_by_img[im["id"]])
            cnt = Counter(cats[a["category_id"]] for a in ann_by_img[im["id"]])
            rows.append({
                "split": s, "image_id": im["id"], "file_name": im["file_name"],
                "width": im["width"], "height": im["height"],
                "n_boxes": n, "n_mouse": cnt["mouse"], "n_rat": cnt["rat"],
                "n_cockroach": cnt["cockroach"],
            })
    return pd.DataFrame(rows), pd.DataFrame(box_rows), dict(integrity)


def duplicate_boxes(box_df):
    """同一图像内同类别、IoU>0.95 的重复框对数。"""
    dup = 0
    for (s, iid, cat), g in box_df.groupby(["split", "image_id", "category"]):
        if len(g) < 2:
            continue
        b = g[["x", "y", "w", "h"]].values
        for i in range(len(b)):
            for j in range(i + 1, len(b)):
                x1 = max(b[i, 0], b[j, 0]); y1 = max(b[i, 1], b[j, 1])
                x2 = min(b[i, 0] + b[i, 2], b[j, 0] + b[j, 2])
                y2 = min(b[i, 1] + b[i, 3], b[j, 1] + b[j, 3])
                inter = max(0, x2 - x1) * max(0, y2 - y1)
                union = b[i, 2] * b[i, 3] + b[j, 2] * b[j, 3] - inter
                if union > 0 and inter / union > 0.95:
                    dup += 1
    return dup


def image_stats():
    rows = []
    for s in SPLITS:
        base = os.path.join(IMG, s)
        if not os.path.isdir(base):
            continue
        for job in sorted(os.listdir(base)):
            jd = os.path.join(base, job)
            if not os.path.isdir(jd):
                continue
            for fn in sorted(os.listdir(jd)):
                p = os.path.join(jd, fn)
                try:
                    with open(p, "rb") as f:
                        raw = f.read()
                    md5 = hashlib.md5(raw).hexdigest()
                    pil = Image.open(p)
                    w, h = pil.size
                    gray = np.asarray(pil.convert("L"), dtype=np.float32)
                    brightness = float(gray.mean())
                    contrast = float(gray.std())
                    blur = float(cv2.Laplacian(gray, cv2.CV_32F).var())
                    dh = dhash(pil)
                    rows.append({
                        "split": s, "job_id": job, "file_name": f"{job}/{fn}",
                        "width": w, "height": h, "bytes": len(raw), "md5": md5,
                        "brightness": brightness, "contrast": contrast,
                        "blur_lap": blur, "dhash": dh,
                    })
                except Exception as e:
                    rows.append({"split": s, "job_id": job,
                                 "file_name": f"{job}/{fn}", "error": str(e)})
    return pd.DataFrame(rows)


def main():
    coco, state = load()
    img_df, box_df, integrity = annotation_stats(coco)

    # ---------- 总体统计 ----------
    summary = {}
    for s in SPLITS:
        d = coco[s]
        ids = img_df[img_df.split == s]
        bx = box_df[box_df.split == s]
        summary[s] = {
            "images": int(len(ids)),
            "boxes": int(len(bx)),
            "empty_images": int((ids.n_boxes == 0).sum()),
            "empty_ratio": float((ids.n_boxes == 0).mean()),
            "mouse_boxes": int((bx.category == "mouse").sum()),
            "rat_boxes": int((bx.category == "rat").sum()),
            "cockroach_boxes": int((bx.category == "cockroach").sum()),
            "images_with_mouse": int((ids.n_mouse > 0).sum()),
            "images_with_rat": int((ids.n_rat > 0).sum()),
            "images_with_cockroach": int((ids.n_cockroach > 0).sum()),
            "boxes_per_image_mean": float(ids.n_boxes.mean()),
            "boxes_per_image_max": int(ids.n_boxes.max()),
            "categories": d["categories"],
        }
    all_ids = img_df
    summary["total"] = {
        "images": int(len(all_ids)),
        "boxes": int(len(box_df)),
        "empty_images": int((all_ids.n_boxes == 0).sum()),
        "empty_ratio": float((all_ids.n_boxes == 0).mean()),
        "mouse_boxes": int((box_df.category == "mouse").sum()),
        "rat_boxes": int((box_df.category == "rat").sum()),
        "cockroach_boxes": int((box_df.category == "cockroach").sum()),
        "boxes_per_image_mean": float(all_ids.n_boxes.mean()),
        "boxes_per_image_max": int(all_ids.n_boxes.max()),
    }

    # ---------- 尺寸/位置 ----------
    box_stats = {}
    for cat in ["mouse", "rat", "cockroach"]:
        g = box_df[box_df.category == cat]
        box_stats[cat] = {
            "count": int(len(g)),
            "size_px_mean": float(g.size_px.mean()),
            "size_px_median": float(g.size_px.median()),
            "size_px_p5": float(g.size_px.quantile(0.05)),
            "size_px_p95": float(g.size_px.quantile(0.95)),
            "area_norm_median": float(g.area_norm.median()),
            "small_ratio_coco": float((g.area < 32 ** 2).mean()),
            "medium_ratio_coco": float(((g.area >= 32 ** 2) &
                                        (g.area < 96 ** 2)).mean()),
            "large_ratio_coco": float((g.area >= 96 ** 2).mean()),
            "aspect_mean": float(g.aspect.mean()),
            "aspect_p95": float(g.aspect.quantile(0.95)),
            "cx_mean": float(g.cx_norm.mean()),
            "cy_mean": float(g.cy_norm.mean()),
        }

    # ---------- 完整性 ----------
    n_boxes = len(box_df)
    integrity["重复框(IoU>0.95)"] = duplicate_boxes(box_df)
    integrity["标注总数"] = n_boxes
    integrity["图像总数"] = len(img_df)

    # ---------- 类别组合 ----------
    comp = Counter()
    for s in SPLITS:
        ids = img_df[img_df.split == s]
        for _, r in ids.iterrows():
            comp[(s, (r.n_mouse > 0, r.n_rat > 0, r.n_cockroach > 0))] += 1

    # ---------- 生成元数据 ----------
    kitchens = defaultdict(set)
    jobs_per = Counter()
    size_mult = defaultdict(list)
    empty_jobs = defaultdict(int)
    total_jobs = Counter()
    for x in state:
        s = x["split"]
        kitchens[s].add(x["kitchen_id"])
        jobs_per[s] += 1
        size_mult[s].append(x.get("pest_size_multiplier", 1.0))
        total_jobs[s] += 1
        if (x["mouse_count"] + x["rat_count"] + x["cockroach_count"]) == 0:
            empty_jobs[s] += 1

    meta = {
        "kitchens_total": len(set(x["kitchen_id"] for x in state)),
        "kitchens_by_split": {s: len(v) for s, v in kitchens.items()},
        "kitchen_overlap": {
            "train_val": len(kitchens["train"] & kitchens["val"]),
            "train_test": len(kitchens["train"] & kitchens["test"]),
            "val_test": len(kitchens["val"] & kitchens["test"]),
        },
        "jobs": dict(total_jobs),
        "empty_jobs": dict(empty_jobs),
        "empty_job_ratio": {s: empty_jobs[s] / total_jobs[s] for s in SPLITS},
        "size_multiplier": {s: {"min": float(np.min(v)), "median": float(np.median(v)),
                                "max": float(np.max(v))} for s, v in size_mult.items()},
    }

    # ---------- 图像级统计 ----------
    ims = image_stats()

    # 采样图像中的重复检查
    dup_info = {"sampled_images": int(len(ims))}
    if len(ims):
        dup_info["exact_duplicate_md5_groups"] = int(
            ims.groupby("md5").size().gt(1).sum())
        dup_info["exact_duplicate_extra_files"] = int(
            (ims.groupby("md5").size() - 1).clip(lower=0).sum())
        # 近似重复：同一 job 内相邻帧 dHash 距离
        within = []
        for (s, job), g in ims.groupby(["split", "job_id"]):
            hs = g.dhash.tolist()
            for i in range(len(hs) - 1):
                within.append(hamming(hs[i], hs[i + 1]))
        dup_info["adjacent_frame_hamming_median"] = float(np.median(within)) if within else None
        dup_info["adjacent_frame_hamming_le2_ratio"] = float(
            np.mean(np.array(within) <= 2)) if within else None
        dup_info["resolution_values"] = {f"{k[0]}x{k[1]}": int(v) for k, v in
                                         Counter(zip(ims.width, ims.height)).items()}
        dup_info["unreadable"] = int(ims.error.notna().sum()) if "error" in ims else 0

    # ---------- 输出 ----------
    out = {
        "summary": summary,
        "box_stats": box_stats,
        "integrity": integrity,
        "composition": {f"{s}|{c}": v for (s, c), v in comp.items()},
        "meta": meta,
        "duplicates_sample": dup_info,
    }
    with open(os.path.join(PROC, "stats.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    img_df.to_csv(os.path.join(PROC, "image_level.csv"), index=False, encoding="utf-8-sig")
    box_df.to_csv(os.path.join(PROC, "box_level.csv"), index=False, encoding="utf-8-sig")
    ims.to_csv(os.path.join(PROC, "image_stats_sample.csv"), index=False, encoding="utf-8-sig")

    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
