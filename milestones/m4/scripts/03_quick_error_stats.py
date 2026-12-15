# -*- coding: utf-8 -*-
"""
M4 初步误差统计（轻量，用于第4.2节“异常与低分结果的初步观察”）
================================================================
输入：D:/Downloads/ml_m4_data/outputs/<exp_key>_metrics.json 中的 best_weights
      D:/Downloads/ml_m2_data/pest_yolo/images|labels/test
输出：outputs/error_stats_m4.json    各实验在 conf=0.25、IoU(匹配)=0.5 下的 TP/FP/FN、空帧误检、分类别统计、错误最多的帧
      outputs/failure_cases_m4.csv  逐帧错误计数（供 M5 失败归因选用案例）
说明：与 M2 的 04_analyze_results.py 使用同一套贪心匹配规则与阈值（conf=0.25，IoU_NMS=0.6，匹配 IoU=0.5），
      因此可与 M2 基线的 TP/FP/FN 直接对比；此处只做统计，不做深入归因与案例可视化（M5 完成）。
运行：python scripts/03_quick_error_stats.py
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np
import torch
import yaml
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent.parent
CFG = ROOT / "configs" / "m4_experiments.yaml"
OUT = Path(r"D:/Downloads/ml_m4_data/outputs")
ART = ROOT / "outputs"
DATA = Path(r"D:/Downloads/ml_m2_data/pest_yolo")
IMG_DIR, LBL_DIR = DATA / "images" / "test", DATA / "labels" / "test"
CN = ["蟑螂", "小鼠", "大鼠"]


def iou_xyxy(a, b):
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix = max(0.0, min(ax2, bx2) - max(ax1, bx1))
    iy = max(0.0, min(ay2, by2) - max(ay1, by1))
    inter = ix * iy
    ua = (ax2 - ax1) * (ay2 - ay1) + (bx2 - bx1) * (by2 - by1) - inter
    return inter / ua if ua > 0 else 0.0


def load_gt(label_path: Path, w=640, h=480):
    out = []
    if not label_path.exists():
        return out
    for line in label_path.read_text(encoding="utf-8").splitlines():
        p = line.split()
        if len(p) != 5:
            continue
        c = int(p[0]); cx, cy, bw, bh = map(float, p[1:])
        out.append({"cls": c, "box": [(cx - bw / 2) * w, (cy - bh / 2) * h,
                                      (cx + bw / 2) * w, (cy + bh / 2) * h]})
    return out


def pred_boxes(result):
    out = []
    if result.boxes is not None and len(result.boxes):
        for box, cls, conf in zip(result.boxes.xyxy.tolist(), result.boxes.cls.tolist(),
                                  result.boxes.conf.tolist()):
            out.append({"cls": int(cls), "box": box, "conf": float(conf)})
    return sorted(out, key=lambda x: -x["conf"])


def analyze(model: YOLO, files: list[Path], imgsz: int, conf=0.25, nms_iou=0.6, match_iou=0.5):
    """批量推理测试集并逐帧做贪心匹配，返回逐帧统计与总体统计。"""
    # 分块推理（每块 8 张）：336 张一次性交给 predictor 会因批内高分辨率特征图叠加导致 8 GB 显存 OOM
    preds_all = []
    for ci in range(0, len(files), 8):
        part = files[ci:ci + 8]
        preds_all.extend(model.predict([str(p) for p in part], imgsz=imgsz, conf=conf, iou=nms_iou,
                                       max_det=300, verbose=False, stream=False))
        torch.cuda.empty_cache()
    rows = []
    per_counts = {c: {"tp": 0, "fp": 0, "fn": 0} for c in range(3)}
    confusion = np.zeros((4, 4), dtype=int)
    for f, res in zip(files, preds_all):
        rel = f.relative_to(IMG_DIR)
        gts = load_gt(LBL_DIR / rel.with_suffix(".txt"))
        preds = pred_boxes(res)
        matched = set()
        tp = fp = 0
        for p in preds:
            best_j, best_iou = -1, 0.0
            for j, g in enumerate(gts):
                if j in matched or g["cls"] != p["cls"]:
                    continue
                v = iou_xyxy(p["box"], g["box"])
                if v > best_iou:
                    best_iou, best_j = v, j
            if best_iou >= match_iou and best_j >= 0:
                matched.add(best_j); tp += 1
                per_counts[p["cls"]]["tp"] += 1
                confusion[gts[best_j]["cls"], p["cls"]] += 1
            else:
                fp += 1
                per_counts[p["cls"]]["fp"] += 1
                confusion[3, p["cls"]] += 1
        fn = len(gts) - len(matched)
        for j, g in enumerate(gts):
            if j not in matched:
                per_counts[g["cls"]]["fn"] += 1
                confusion[g["cls"], 3] += 1
        rows.append({"file": str(rel).replace("\\", "/"), "n_gt": len(gts), "n_pred": len(preds),
                     "tp": tp, "fp": fp, "fn": fn, "errors": fp + fn, "empty": int(len(gts) == 0)})
    rows.sort(key=lambda x: (-x["errors"], x["file"]))
    empty = [r for r in rows if r["empty"]]
    n_gt = int(sum(r["n_gt"] for r in rows)); n_pred = int(sum(r["n_pred"] for r in rows))
    tp_sum = int(sum(r["tp"] for r in rows))
    stats = {
        "n_test_images": len(rows), "n_gt": n_gt, "n_pred": n_pred, "tp": tp_sum,
        "fp": int(sum(r["fp"] for r in rows)), "fn": int(sum(r["fn"] for r in rows)),
        "precision_at_025": tp_sum / max(1, n_pred), "recall_at_025": tp_sum / max(1, n_gt),
        "empty": {
            "n_empty_images": len(empty),
            "images_with_fp": sum(1 for r in empty if r["fp"] > 0),
            "mean_fp_per_empty": float(np.mean([r["fp"] for r in empty])) if empty else 0.0,
            "max_fp_per_empty": int(max((r["fp"] for r in empty), default=0)),
        },
        "per_class_counts": {CN[k]: per_counts[k] for k in range(3)},
        "confusion_gt_pred": confusion.tolist(),
        "confusion_note": "4×4：行=GT（0蟑螂,1小鼠,2大鼠,3误检），列=预测（0/1/2,3漏检）",
        "top_error_files": rows[:10],
    }
    return rows, stats


def main() -> None:
    cfg = yaml.safe_load(CFG.read_text(encoding="utf-8"))
    exps = cfg["experiments"]
    files = sorted(IMG_DIR.rglob("*.png"))
    all_rows, out_stats = [], {}
    for key, exp in exps.items():
        mp = OUT / f"{key}_metrics.json"
        if not mp.exists():
            print(f"[skip] {key} not finished")
            continue
        d = json.loads(mp.read_text(encoding="utf-8"))
        w = Path(d["best_weights"])
        if not w.exists():
            print(f"[skip] weight missing: {w}")
            continue
        imgsz = int(d["config"]["imgsz"])
        model = YOLO(str(w))
        torch.cuda.empty_cache()
        rows, stats = analyze(model, files, imgsz)
        stats.update({"exp_key": key, "tag": exp["tag"], "display": exp["display"],
                      "imgsz": imgsz, "weights": str(w)})
        out_stats[key] = stats
        for r in rows:
            rr = {"exp_key": key, "tag": exp["tag"]}
            rr.update(r)
            all_rows.append(rr)
        pc = stats["per_class_counts"]
        print(f"{key:26s} P@.25={stats['precision_at_025']*100:5.1f} R@.25={stats['recall_at_025']*100:5.1f} "
              f"FP={stats['fp']:3d} FN={stats['fn']:3d} emptyFP={stats['empty']['images_with_fp']}/{stats['empty']['n_empty_images']} "
              f"| 蟑螂fn={pc['蟑螂']['fn']} fp={pc['蟑螂']['fp']} 小鼠fn={pc['小鼠']['fn']} fp={pc['小鼠']['fp']} "
              f"大鼠fn={pc['大鼠']['fn']} fp={pc['大鼠']['fp']}", flush=True)

    (ART / "error_stats_m4.json").write_text(json.dumps(out_stats, ensure_ascii=False, indent=2),
                                            encoding="utf-8")
    if all_rows:
        with (ART / "failure_cases_m4.csv").open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
            w.writeheader(); w.writerows(all_rows)


if __name__ == "__main__":
    main()
