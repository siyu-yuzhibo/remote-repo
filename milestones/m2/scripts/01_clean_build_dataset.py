# -*- coding: utf-8 -*-
"""
M2 数据清洗与 YOLO 数据集构建脚本
=====================================
输入
----
--raw-root : M1 下载目录，需包含
             data/raw/{train,val,test}.json
             data/raw/images/{split}/{job_id}/frame_XXXX.png
--out      : 输出目录（建议使用纯 ASCII 路径，避免 OpenCV 读取中文路径失败）

输出
----
<out>/
├─ images/{train,val,test}/...        清洗后的图像（去重、几何校验后）
├─ labels/{train,val,test}/...        YOLO 格式标签，类别 0=蟑螂 1=小鼠 2=大鼠
├─ images/test_full/...               仅测试集：清洗但不去重，用于重复帧敏感性对照
├─ labels/test_full/...
├─ dataset_clean.yaml                 训练/验证/测试（去重）配置
├─ dataset_testfull.yaml              测试集不去重的对照配置
└─ cleaning/
   ├─ manifest.csv                    每个本地图像的清洗结论、质量指标与框数
   ├─ duplicate_groups.csv            完全重复图像组
   ├─ invalid_boxes.csv               被剔除的非法框
   └─ cleaning_stats.json             清洗前后样本量、类别分布、空帧率等

处理原则
--------
1. 只处理本地实际存在的 1,875 帧；未下载的标注不计入“清洗前样本”。
2. 缺失：字段缺失、文件不可读、分辨率不符才剔除；不因亮度/清晰度删图。
3. 重复：划分内 MD5 完全相同才去重，每组保留帧号最小的一帧；跨划分重复只报告不删除。
4. 异常：非法几何框剔除；同图同类 IoU>0.95 的重复框保留第一个。
5. 不因类别不均衡或空帧删样本；空帧作为负样本保留。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image

SPLITS = ("train", "val", "test")
# 与 M1 数据字典一致：COCO category_id -> YOLO 类别索引
CAT_ID_TO_YOLO = {3: 0, 1: 1, 2: 2}  # 3 蟑螂, 1 小鼠, 2 大鼠
CLASS_NAMES = ["cockroach", "mouse", "rat"]
CLASS_CN = {"cockroach": "蟑螂", "mouse": "小鼠", "rat": "大鼠"}


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="M2 清洗并构建 YOLO 数据集")
    p.add_argument("--raw-root", default=r"D:/Downloads/机器学习/M1-EDA（第12周）/data/raw",
                   help="M1 的 data/raw 目录")
    p.add_argument("--out", default=r"D:/Downloads/ml_m2_data/pest_yolo",
                   help="输出数据集目录，建议纯 ASCII 路径")
    p.add_argument("--min-side", type=float, default=4.0, help="最小框边长（像素）")
    p.add_argument("--max-aspect", type=float, default=10.0, help="最大宽高比")
    p.add_argument("--dup-iou", type=float, default=0.95, help="同图同类重复框 IoU 阈值")
    return p.parse_args()


def md5_file(path: Path) -> str:
    """返回文件 MD5；分块读取，避免大图占用内存。"""
    h = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def frame_key(path: Path) -> tuple[str, int]:
    """自然排序键：先任务目录，再帧号。"""
    m = re.search(r"frame_(\d+)", path.name)
    return path.parent.name, int(m.group(1)) if m else 0


def iou_xywh(a: list[float], b: list[float]) -> float:
    """两个 [x,y,w,h] 框的 IoU。"""
    ax1, ay1, aw, ah = a
    bx1, by1, bw, bh = b
    ax2, ay2 = ax1 + aw, ay1 + ah
    bx2, by2 = bx1 + bw, by1 + bh
    ix = max(0.0, min(ax2, bx2) - max(ax1, bx1))
    iy = max(0.0, min(ay2, by2) - max(ay1, by1))
    inter = ix * iy
    union = aw * ah + bw * bh - inter
    return inter / union if union > 0 else 0.0


def label_signature(boxes: list[dict[str, Any]]) -> tuple:
    """用于判断 MD5 相同图像的标注是否也一致。"""
    sig = []
    for b in boxes:
        x, y, w, h = [round(float(v), 3) for v in b["bbox"]]
        sig.append((int(b["category_id"]), x, y, w, h))
    return tuple(sorted(sig))


def image_quality(path: Path) -> dict[str, float]:
    """读取图像并计算亮度、清晰度；读取失败时抛出异常。"""
    with Image.open(path) as im:
        im.verify()
    with Image.open(path) as im:
        rgb = im.convert("RGB")
        arr = np.asarray(rgb)
        gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
        return {
            "mean_gray": float(gray.mean()),
            "lap_var": float(cv2.Laplacian(gray, cv2.CV_64F).var()),
        }


def validate_boxes(anns: list[dict[str, Any]], width: int, height: int,
                   min_side: float, max_aspect: float,
                   dup_iou: float, split: str, image_id: int,
                   invalid_rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """校验单个图像的标注框，返回合法框和异常计数。

    规则：
    - category_id 必须在映射表中；
    - bbox 四个值有限，w/h>0；
    - 框不越界（允许 0.5 px 数值误差）；
    - 边长不小于 min_side，宽高比不大于 max_aspect；
    - 同图同类 IoU>dup_iou 视为重复框，保留第一个。
    """
    counts = Counter()
    kept: list[dict[str, Any]] = []
    for ann in anns:
        cid = int(ann.get("category_id", -1))
        if cid not in CAT_ID_TO_YOLO:
            counts["unknown_category"] += 1
            invalid_rows.append({"split": split, "image_id": image_id, "ann_id": ann.get("id"),
                                 "reason": "unknown_category", "bbox": ann.get("bbox")})
            continue
        bbox = ann.get("bbox")
        if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
            counts["bad_bbox_format"] += 1
            invalid_rows.append({"split": split, "image_id": image_id, "ann_id": ann.get("id"),
                                 "reason": "bad_bbox_format", "bbox": bbox})
            continue
        try:
            x, y, w, h = [float(v) for v in bbox]
        except (TypeError, ValueError):
            counts["non_numeric"] += 1
            invalid_rows.append({"split": split, "image_id": image_id, "ann_id": ann.get("id"),
                                 "reason": "non_numeric", "bbox": bbox})
            continue
        if not all(math.isfinite(v) for v in (x, y, w, h)):
            counts["non_finite"] += 1
            invalid_rows.append({"split": split, "image_id": image_id, "ann_id": ann.get("id"),
                                 "reason": "non_finite", "bbox": bbox})
            continue
        if w <= 0 or h <= 0:
            counts["non_positive_wh"] += 1
            invalid_rows.append({"split": split, "image_id": image_id, "ann_id": ann.get("id"),
                                 "reason": "non_positive_wh", "bbox": bbox})
            continue
        if x < -0.5 or y < -0.5 or x + w > width + 0.5 or y + h > height + 0.5:
            counts["out_of_bounds"] += 1
            invalid_rows.append({"split": split, "image_id": image_id, "ann_id": ann.get("id"),
                                 "reason": "out_of_bounds", "bbox": bbox})
            continue
        if min(w, h) < min_side:
            counts["too_small"] += 1
            invalid_rows.append({"split": split, "image_id": image_id, "ann_id": ann.get("id"),
                                 "reason": "too_small", "bbox": bbox})
            continue
        if max(w / h, h / w) > max_aspect:
            counts["extreme_aspect"] += 1
            invalid_rows.append({"split": split, "image_id": image_id, "ann_id": ann.get("id"),
                                 "reason": "extreme_aspect", "bbox": bbox})
            continue
        # 记录 area 是否一致，但不以 area 字段为准，统一用 w*h 重算
        if "area" in ann and abs(float(ann["area"]) - w * h) > 0.01 * max(1.0, w * h):
            counts["area_corrected"] += 1
        # 同图同类重复框
        dup = False
        for prev in kept:
            if prev["category_id"] == cid and iou_xywh(prev["bbox"], [x, y, w, h]) >= dup_iou:
                dup = True
                break
        if dup:
            counts["duplicate_box"] += 1
            invalid_rows.append({"split": split, "image_id": image_id, "ann_id": ann.get("id"),
                                 "reason": "duplicate_box", "bbox": bbox})
            continue
        kept.append({"category_id": cid, "bbox": [x, y, w, h]})
    return kept, dict(counts)


def write_yolo_label(path: Path, boxes: list[dict[str, Any]], width: int, height: int) -> None:
    """写入归一化 YOLO 标签：cls cx cy w h，保留 6 位小数。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    for b in boxes:
        x, y, w, h = b["bbox"]
        cls = CAT_ID_TO_YOLO[int(b["category_id"])]
        cx = (x + w / 2.0) / width
        cy = (y + h / 2.0) / height
        nw, nh = w / width, h / height
        vals = [min(1.0, max(0.0, v)) for v in (cx, cy, nw, nh)]
        lines.append(f"{cls} {vals[0]:.6f} {vals[1]:.6f} {vals[2]:.6f} {vals[3]:.6f}")
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def main() -> None:
    args = parse_args()
    raw = Path(args.raw_root)
    out = Path(args.out)
    cleaning_dir = out / "cleaning"
    cleaning_dir.mkdir(parents=True, exist_ok=True)
    # 重建输出目录，避免上一次运行的残留文件混入本次数据集
    for sub in ("images", "labels"):
        shutil.rmtree(out / sub, ignore_errors=True)

    records: list[dict[str, Any]] = []
    invalid_rows: list[dict[str, Any]] = []
    stage_counts: dict[str, Counter] = {s: Counter() for s in SPLITS}
    raw_class_counts: dict[str, Counter] = {s: Counter() for s in SPLITS}
    valid_box_counts: dict[str, Counter] = {s: Counter() for s in SPLITS}

    # ---------- 1. 读取本地实际存在的图像，校验字段与像素 ----------
    for split in SPLITS:
        coco = json.loads((raw / f"{split}.json").read_text(encoding="utf-8"))
        cat_name = {int(c["id"]): c["name"] for c in coco["categories"]}
        anns_by_img: dict[int, list[dict[str, Any]]] = defaultdict(list)
        for ann in coco["annotations"]:
            anns_by_img[int(ann["image_id"])].append(ann)

        for im in coco["images"]:
            rel = im["file_name"].replace("\\", "/")
            src = raw / "images" / split / rel
            stage_counts[split]["annotation_images"] += 1
            for ann in anns_by_img.get(int(im["id"]), []):
                cname = cat_name.get(int(ann["category_id"]), "unknown")
                raw_class_counts[split][cname] += 1
            if not src.exists():
                stage_counts[split]["not_downloaded"] += 1
                continue

            rec = {
                "split": split, "job_id": rel.split("/")[0], "file_name": rel,
                "image_id": int(im["id"]), "src": str(src), "width": int(im["width"]),
                "height": int(im["height"]), "status": "keep", "reason": "",
                "md5": "", "mean_gray": "", "lap_var": "", "n_boxes": 0,
            }
            try:
                q = image_quality(src)
                rec.update(q)
                with Image.open(src) as pilot:
                    real_w, real_h = pilot.size
                if (real_w, real_h) != (int(im["width"]), int(im["height"])):
                    rec.update(status="drop", reason="resolution_mismatch")
                    stage_counts[split]["unreadable_or_resolution"] += 1
                    records.append(rec)
                    continue
            except Exception as exc:  # 损坏、截断、非图像文件
                rec.update(status="drop", reason=f"unreadable:{type(exc).__name__}")
                stage_counts[split]["unreadable_or_resolution"] += 1
                records.append(rec)
                continue

            rec["md5"] = md5_file(src)
            stage_counts[split]["present"] += 1
            rec["_anns"] = anns_by_img.get(int(im["id"]), [])
            records.append(rec)

    # ---------- 2. 字段缺失与几何异常 ----------
    for rec in records:
        if rec["status"] != "keep":
            continue
        if not rec["_anns"]:
            stage_counts[rec["split"]]["empty_images"] += 1
        kept, counts = validate_boxes(
            rec["_anns"], rec["width"], rec["height"], args.min_side,
            args.max_aspect, args.dup_iou, rec["split"], rec["image_id"], invalid_rows)
        rec["_boxes"] = kept
        rec["n_boxes"] = len(kept)
        for k, v in counts.items():
            stage_counts[rec["split"]][f"box_{k}"] += v
        for b in kept:
            valid_box_counts[rec["split"]][CAT_ID_TO_YOLO[int(b["category_id"])]] += 1

    # ---------- 3. 划分内 MD5 去重 ----------
    duplicates: list[dict[str, Any]] = []
    for split in SPLITS:
        by_md5: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for rec in records:
            if rec["split"] == split and rec["status"] == "keep":
                by_md5[rec["md5"]].append(rec)
        for h, group in by_md5.items():
            if len(group) <= 1:
                continue
            group = sorted(group, key=lambda r: frame_key(Path(r["file_name"])))
            sigs = {label_signature(r["_boxes"]) for r in group}
            if len(sigs) > 1:
                # 像素相同但标注不同：不删，留给人工复核
                stage_counts[split]["hash_label_conflict_groups"] += 1
                continue
            keep = group[0]
            for rec in group[1:]:
                rec["status"] = "drop"
                rec["reason"] = f"duplicate_md5_of:{keep['file_name']}"
                stage_counts[split]["duplicate_removed"] += 1
            duplicates.append({
                "split": split, "md5": h, "group_size": len(group),
                "kept": keep["file_name"],
                "removed": ";".join(r["file_name"] for r in group[1:]),
            })

    # ---------- 4. 输出图像、标签与清单 ----------
    for split in SPLITS:
        (out / "images" / split).mkdir(parents=True, exist_ok=True)
        (out / "labels" / split).mkdir(parents=True, exist_ok=True)
    (out / "images" / "test_full").mkdir(parents=True, exist_ok=True)
    (out / "labels" / "test_full").mkdir(parents=True, exist_ok=True)

    manifest_rows = []
    for rec in records:
        split = rec["split"]
        valid_image = bool(rec.get("_boxes") is not None)
        # 测试集另存一份“去重前”副本（含重复帧），用于重复帧敏感性对照
        if split == "test" and valid_image and rec["status"] in ("keep", "drop")                 and str(rec.get("reason", "")).startswith("duplicate_md5_of"):
            full_img = out / "images" / "test_full" / rec["file_name"]
            full_lbl = out / "labels" / "test_full" / Path(rec["file_name"]).with_suffix(".txt")
            full_img.parent.mkdir(parents=True, exist_ok=True)
            full_lbl.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(rec["src"], full_img)
            write_yolo_label(full_lbl, rec["_boxes"], rec["width"], rec["height"])
        if rec["status"] != "keep":
            manifest_rows.append(rec)
            continue
        dst_img = out / "images" / split / rec["file_name"]
        dst_lbl = out / "labels" / split / Path(rec["file_name"]).with_suffix(".txt")
        dst_img.parent.mkdir(parents=True, exist_ok=True)
        dst_lbl.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(rec["src"], dst_img)
        write_yolo_label(dst_lbl, rec["_boxes"], rec["width"], rec["height"])
        manifest_rows.append(rec)

    # ---------- 5. 汇总统计 ----------
    stats: dict[str, Any] = {
        "source": str(raw), "output": str(out),
        "scope_note": "仅统计本地已下载图像；未下载标注不计入清洗前样本。",
        "thresholds": {"min_side_px": args.min_side, "max_aspect": args.max_aspect,
                       "duplicate_iou": args.dup_iou, "md5_exact_only": True},
        "reference_full_annotations": {
            "images": 52000, "boxes": 79525,
            "class_boxes": {"cockroach": 40775, "mouse": 23325, "rat": 15425},
        },
        "splits": {},
    }
    total_before = total_after = 0
    total_boxes_before = total_boxes_after = 0
    total_class_before = Counter()
    total_class_after = Counter()
    for split in SPLITS:
        before = [r for r in records if r["split"] == split and r["src"] and Path(r["src"]).exists()
                  and not str(r["reason"]).startswith("unreadable")
                  and r["reason"] != "resolution_mismatch"]
        after = [r for r in records if r["split"] == split and r["status"] == "keep"]
        # before 的框数使用该图全部原始标注（几何合法前的本地标注）
        boxes_before = sum(len(r["_anns"]) for r in before if "_anns" in r)
        boxes_after = sum(r["n_boxes"] for r in after)
        empty_after = sum(1 for r in after if r["n_boxes"] == 0)
        cls_after = Counter()
        for r in after:
            for b in r["_boxes"]:
                cls_after[CAT_ID_TO_YOLO[int(b["category_id"])]] += 1
        cls_before = Counter()
        for r in before:
            for a in r.get("_anns", []):
                cid = int(a["category_id"])
                if cid in CAT_ID_TO_YOLO:
                    cls_before[CAT_ID_TO_YOLO[cid]] += 1
        stats["splits"][split] = {
            "annotation_images": stage_counts[split]["annotation_images"],
            "not_downloaded": stage_counts[split]["not_downloaded"],
            "local_before": len(before),
            "local_after": len(after),
            "removed_total": len(before) - len(after),
            "removed_unreadable": stage_counts[split]["unreadable_or_resolution"],
            "removed_duplicates": stage_counts[split]["duplicate_removed"],
            "hash_label_conflict_groups": stage_counts[split]["hash_label_conflict_groups"],
            "boxes_before": boxes_before,
            "boxes_after": boxes_after,
            # 差值主要来自被去重图像携带的框，不能称为“非法框”
            "boxes_on_removed_duplicates": boxes_before - boxes_after,
            "invalid_boxes_removed": sum(
                v for k, v in stage_counts[split].items()
                if k.startswith("box_") and k not in ("box_area_corrected", "box_duplicate_box")),
            "duplicate_boxes_removed": stage_counts[split].get("box_duplicate_box", 0),
            "box_issues": {k: v for k, v in stage_counts[split].items() if k.startswith("box_")},
            "empty_before": stage_counts[split]["empty_images"],
            "empty_after": empty_after,
            "empty_ratio_after": empty_after / len(after) if after else 0.0,
            "class_boxes_before": {CLASS_NAMES[k]: cls_before.get(k, 0) for k in range(3)},
            "class_boxes_after": {CLASS_NAMES[k]: cls_after.get(k, 0) for k in range(3)},
            "imbalance_ratio_after": (max(cls_after.values()) / min(cls_after.values())
                                      if cls_after and min(cls_after.values()) > 0 else None),
        }
        total_before += len(before)
        total_after += len(after)
        total_boxes_before += boxes_before
        total_boxes_after += boxes_after
        total_class_before.update(cls_before)
        total_class_after.update(cls_after)

    stats["total"] = {
        "local_before": total_before, "local_after": total_after,
        "removed_total": total_before - total_after,
        "removal_ratio": (total_before - total_after) / total_before if total_before else 0.0,
        "boxes_before": total_boxes_before, "boxes_after": total_boxes_after,
        "class_boxes_before": {CLASS_NAMES[k]: total_class_before.get(k, 0) for k in range(3)},
        "class_boxes_after": {CLASS_NAMES[k]: total_class_after.get(k, 0) for k in range(3)},
        "empty_ratio_before": sum(stage_counts[s]["empty_images"] for s in SPLITS) / total_before if total_before else 0.0,
        "empty_ratio_after": sum(stats["splits"][s]["empty_after"] for s in SPLITS) / total_after if total_after else 0.0,
    }
    # 逆频率权重仅作后续建模参考，本基线不启用
    total_boxes = sum(total_class_after.values())
    stats["total"]["inverse_freq_weights"] = {
        CLASS_NAMES[k]: (total_boxes / (3 * total_class_after[k]) if total_class_after[k] else None)
        for k in range(3)
    }

    # 跨划分 MD5 泄漏检查（只报告，不删除）
    clean_by_md5: dict[str, set[str]] = defaultdict(set)
    for r in records:
        if r["status"] == "keep":
            clean_by_md5[r["md5"]].add(r["split"])
    stats["cross_split_md5_groups"] = sum(1 for v in clean_by_md5.values() if len(v) > 1)
    stats["quality_flags_after"] = {
        "low_light_mean_lt_40": sum(1 for r in records if r["status"] == "keep" and r.get("mean_gray", 999) != "" and r["mean_gray"] < 40),
        "overexposed_mean_gt_220": sum(1 for r in records if r["status"] == "keep" and r.get("mean_gray", 0) != "" and r["mean_gray"] > 220),
        "blur_lap_lt_50": sum(1 for r in records if r["status"] == "keep" and r.get("lap_var", 999) != "" and r["lap_var"] < 50),
        "note": "质量标记仅记录，不据此删图；模糊阈值 50 为 M1 参考阈值。",
    }

    (cleaning_dir / "cleaning_stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    (cleaning_dir / "duplicate_groups.csv").write_text(
        "split,md5,group_size,kept,removed\n" + "".join(
            f"{d['split']},{d['md5']},{d['group_size']},\"{d['kept']}\",\"{d['removed']}\"\n"
            for d in duplicates), encoding="utf-8-sig")
    with (cleaning_dir / "invalid_boxes.csv").open("w", encoding="utf-8-sig", newline="") as f:
        f.write("split,image_id,ann_id,reason,bbox\n")
        for row in invalid_rows:
            f.write(f"{row['split']},{row['image_id']},{row['ann_id']},{row['reason']},\"{row['bbox']}\"\n")

    cols = ["split", "job_id", "file_name", "image_id", "width", "height", "status", "reason",
            "md5", "n_boxes", "mean_gray", "lap_var"]
    with (cleaning_dir / "manifest.csv").open("w", encoding="utf-8-sig", newline="") as f:
        f.write(",".join(cols) + "\n")
        for r in manifest_rows:
            vals = []
            for c in cols:
                v = r.get(c, "")
                if isinstance(v, float):
                    v = f"{v:.4f}"
                vals.append(str(v).replace(",", ";"))
            f.write(",".join(vals) + "\n")

    # ---------- 6. 数据配置 ----------
    yaml_head = (
        f"path: {out.as_posix()}\n"
        "train: images/train\n"
        "val: images/val\n"
    )
    (out / "dataset_clean.yaml").write_text(
        yaml_head + "test: images/test\n"
        "names:\n  0: cockroach\n  1: mouse\n  2: rat\n",
        encoding="utf-8")
    (out / "dataset_testfull.yaml").write_text(
        yaml_head + "test: images/test_full\n"
        "names:\n  0: cockroach\n  1: mouse\n  2: rat\n",
        encoding="utf-8")

    print(json.dumps(stats, ensure_ascii=False, indent=2))
    print(f"\n完成：{out}")


if __name__ == "__main__":
    main()
