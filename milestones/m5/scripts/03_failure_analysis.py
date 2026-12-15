# -*- coding: utf-8 -*-
"""
M5 失败案例统计与归因数据准备
==============================
输入
----
configs/m5_analysis.yaml        待分析模型列表（M4 初始/调参最优、M5 优化后、WBF 融合）
D:/Downloads/ml_m2_data/pest_yolo/{images,labels}/test  同一测试集（336 帧、783 框）
（可选）D:/Downloads/ml_m5_data/preds/<key>_preds.json   02_evaluate_inference.py 已落盘的预测
输出
----
outputs/failure_stats.json    每个模型的：COCO 口径指标、conf=0.25 的 TP/FP/FN、错误归类、分类别、最差帧
outputs/failure_cases.csv     逐模型逐帧错误计数（长表，供选案例）
outputs/failure_detail_<key>.csv  每个 FP/FN 的明细（类型、类别、坐标、置信度、IoU），供归因引用
运行
----
python scripts/03_failure_analysis.py
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from m5_common import (load_all_gt, predict_records, evaluate_records, error_taxonomy, CN, val_records)  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CFG = ROOT / "configs" / "m5_analysis.yaml"
OUT = Path(r"D:/Downloads/ml_m5_data/outputs")
PRED = Path(r"D:/Downloads/ml_m5_data/preds")
OUT.mkdir(parents=True, exist_ok=True)
PRED.mkdir(parents=True, exist_ok=True)


def detail_rows(records: dict, gts: dict, conf_thr: float = 0.25):
    """逐条列出 FP/FN 及 TP 的低 IoU 情况，供失败归因表引用。"""
    out = []
    from m5_common import iou_xyxy
    for rel in sorted(gts.keys()):
        gs = gts[rel]
        ps = sorted([p for p in records.get(rel, []) if p["conf"] >= conf_thr],
                    key=lambda x: -x["conf"])
        used = set()
        for p in ps:
            best_j, best_iou = -1, 0.0
            for j, g in enumerate(gs):
                if j in used or g["cls"] != p["cls"]:
                    continue
                v = iou_xyxy(p["box"], g["box"])
                if v > best_iou:
                    best_iou, best_j = v, j
            if best_iou >= 0.5 and best_j >= 0:
                used.add(best_j)
                if best_iou < 0.75:
                    out.append({"file": rel, "type": "TP(lowIoU)", "cls": CN[p["cls"]],
                                "conf": round(p["conf"], 3), "iou": round(best_iou, 3),
                                "box": [round(v, 1) for v in p["box"]], "sub": "IoU∈[0.5,0.75)"})
            else:
                # 归类同 error_taxonomy
                dup_iou = other_iou = any_iou = 0.0
                for j, g in enumerate(gs):
                    v = iou_xyxy(p["box"], g["box"])
                    if g["cls"] == p["cls"] and j in used:
                        dup_iou = max(dup_iou, v)
                    if g["cls"] != p["cls"]:
                        other_iou = max(other_iou, v)
                    any_iou = max(any_iou, v)
                if dup_iou >= 0.3:
                    kind = "重复框"
                elif other_iou >= 0.5:
                    kind = "类别混淆"
                elif any_iou >= 0.1:
                    kind = "定位偏差"
                else:
                    kind = "背景误检"
                out.append({"file": rel, "type": "FP", "cls": CN[p["cls"]],
                            "conf": round(p["conf"], 3), "iou": round(any_iou, 3),
                            "box": [round(v, 1) for v in p["box"]], "sub": kind})
        for j, g in enumerate(gs):
            if j in used:
                continue
            other_iou = 0.0
            for p in ps:
                if p["cls"] != g["cls"]:
                    other_iou = max(other_iou, iou_xyxy(p["box"], g["box"]))
            kind = "类别混淆漏检" if other_iou >= 0.5 else "无近似预测漏检"
            out.append({"file": rel, "type": "FN", "cls": CN[g["cls"]],
                        "conf": None, "iou": round(other_iou, 3) if other_iou else None,
                        "box": [round(v, 1) for v in g["box"]], "sub": kind})
    return out


def main() -> None:
    cfg = yaml.safe_load(CFG.read_text(encoding="utf-8"))
    img_dir = Path(cfg["data"]["test_images"])
    lbl_dir = Path(cfg["data"]["labels"])
    gts, rels = load_all_gt(img_dir, lbl_dir)
    files = [img_dir / r for r in rels]
    ev = cfg["eval"]
    stats_all, all_rows = {}, []
    for key, m in cfg["models"].items():
        p_json = PRED / f"{key}_preds.json"
        if p_json.exists():
            records = json.loads(p_json.read_text(encoding="utf-8"))
            src = "cached"
        elif m.get("preds_json"):
            records = json.loads(Path(m["preds_json"]).read_text(encoding="utf-8"))
            p_json.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
            src = "copied"
        else:
            records = val_records(m["weights"], cfg["data"]["yaml"], imgsz=int(m.get("imgsz", 640)),
                                  name=f"fail_{key}", conf=ev["conf"], iou=ev["iou_nms"])
            p_json.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
            src = "val_save_txt"
        metrics = evaluate_records(records, gts)
        rows, stats = error_taxonomy(records, gts, conf_thr=0.25)
        details = detail_rows(records, gts, conf_thr=0.25)
        stats.update({"key": key, "tag": m["tag"], "role": m.get("role", ""),
                      "weights": m.get("weights", ""), "imgsz": int(m.get("imgsz", 640)),
                      "metrics": metrics, "pred_source": src})
        stats_all[key] = stats
        for r in rows:
            rr = {"key": key, "tag": m["tag"]}
            rr.update(r)
            all_rows.append(rr)
        with (OUT / f"failure_detail_{key}.csv").open("w", encoding="utf-8-sig", newline="") as f:
            if details:
                w = csv.DictWriter(f, fieldnames=list(details[0].keys()))
                w.writeheader(); w.writerows(details)
        print(f"{key:22s} {m['tag']:12s} mAP50-95={metrics['map50_95']*100:5.2f} "
              f"FP={stats['fp']:3d} FN={stats['fn']:3d} emptyFP={stats['empty']['images_with_fp']}/"
              f"{stats['empty']['n_empty_images']} errs={stats['error_counts']}", flush=True)

    (OUT / "failure_stats.json").write_text(json.dumps(stats_all, ensure_ascii=False, indent=2),
                                            encoding="utf-8")
    if all_rows:
        with (OUT / "failure_cases.csv").open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
            w.writeheader(); w.writerows(all_rows)
    print("saved failure_stats.json / failure_cases.csv")


if __name__ == "__main__":
    main()
