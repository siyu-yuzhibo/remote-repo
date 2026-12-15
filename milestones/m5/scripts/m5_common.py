# -*- coding: utf-8 -*-
"""
M5 优化与失败归因 —— 公共工具模块
==================================
被 02_evaluate_inference.py（TTA / WBF 模型融合评估）与 03_failure_analysis.py（失败归因）复用。

主要函数与输入输出
------------------
- iou_xyxy(a, b) -> float
    输入：两个 [x1,y1,x2,y2] 像素框；输出：交并比 IoU。
- load_gt(label_path, w=640, h=480) -> list[dict{cls, box}]
    输入：YOLO 标签 txt（class cx cy bw bh，归一化）；输出：原图像素坐标 GT 框列表。
- predict_records(weights, files, imgsz=640, conf=0.001, iou=0.6, max_det=300, augment=False) -> dict
    输入：权重路径、测试图片路径列表、推理参数；输出：{相对路径: [ {cls, box, conf}, ... ]}（已按 conf 降序）。
- evaluate_records(records, gts, iou_thrs) -> dict
    输入：预测字典、GT 字典；输出：COCO 风格 101 点插值的 mAP@0.5、mAP@0.5:0.95、分类别 AP、
    P/R/F1（各类在 IoU=0.5 下取 F1 最大的置信度点后求平均，与 Ultralytics 汇报口径一致）。
- wbf_fuse(per_model_records, model_weights, iou_thr=0.55) -> dict
    输入：各模型对同一批图片的预测字典列表、模型权重列表；输出：加权框融合（WBF）后的预测字典。
- error_taxonomy(records, gts, conf_thr=0.25, match_iou=0.5) -> (rows, stats)
    输入：预测字典、GT 字典；输出：逐帧错误统计与总体的漏检/误检归类（供第4章失败归因使用）。
"""
from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

CN = ["蟑螂", "小鼠", "大鼠"]
CLASS_NAMES = ["cockroach", "mouse", "rat"]


def iou_xyxy(a, b) -> float:
    """计算两个 xyxy 框的 IoU。"""
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix = max(0.0, min(ax2, bx2) - max(ax1, bx1))
    iy = max(0.0, min(ay2, by2) - max(ay1, by1))
    inter = ix * iy
    ua = (ax2 - ax1) * (ay2 - ay1) + (bx2 - bx1) * (by2 - by1) - inter
    return inter / ua if ua > 0 else 0.0


def load_gt(label_path: Path, w: int = 640, h: int = 480) -> list[dict]:
    """读取 YOLO 标签并转换为原图像素 xyxy 框。"""
    out = []
    if not Path(label_path).exists():
        return out
    for line in Path(label_path).read_text(encoding="utf-8").splitlines():
        p = line.split()
        if len(p) != 5:
            continue
        c = int(p[0]); cx, cy, bw, bh = map(float, p[1:])
        out.append({"cls": c, "box": [(cx - bw / 2) * w, (cy - bh / 2) * h,
                                      (cx + bw / 2) * w, (cy + bh / 2) * h]})
    return out


def load_all_gt(img_dir: Path, lbl_dir: Path) -> tuple[dict, list]:
    """返回 ({相对路径: [gt,...]}, 相对路径列表)。"""
    files = sorted(img_dir.rglob("*.png"))
    gts = {}
    rels = []
    for f in files:
        rel = str(f.relative_to(img_dir)).replace("\\", "/")
        rels.append(rel)
        gts[rel] = load_gt(lbl_dir / Path(rel).with_suffix(".txt"))
    return gts, rels


def predict_records(weights: str, files: list[Path], imgsz: int = 640, conf: float = 0.001,
                    iou: float = 0.6, max_det: int = 300, augment: bool = False,
                    img_dir: Path | None = None) -> dict:
    """对测试图片批量推理，返回每张图的预测框（坐标已映射回原图）。"""
    import torch
    from ultralytics import YOLO
    model = YOLO(str(weights))
    out = {}
    # 分块预测（每块 8 张）：避免一次性把 336 张图交给 predictor 造成显存峰值过高（8 GB 卡曾 OOM）
    chunk = 8
    files = list(files)
    for i in range(0, len(files), chunk):
        part = files[i:i + chunk]
        # rect=True：与 Ultralytics val 的矩形 letterbox（auto=True，最小填充）一致，避免方形填充引入的推断差异
        res_list = model.predict([str(f) for f in part], imgsz=imgsz, conf=conf, iou=iou,
                                 max_det=max_det, augment=augment, verbose=False, stream=False,
                                 device=0, rect=True)
        for f, res in zip(part, res_list):
            key = str(f.relative_to(img_dir)).replace("\\", "/") if img_dir else str(f)
            recs = []
            if res.boxes is not None and len(res.boxes):
                for box, cls, cf in zip(res.boxes.xyxy.tolist(), res.boxes.cls.tolist(),
                                        res.boxes.conf.tolist()):
                    recs.append({"cls": int(cls), "box": [float(v) for v in box], "conf": float(cf)})
            recs.sort(key=lambda x: -x["conf"])
            out[key] = recs
        torch.cuda.empty_cache()
    return out


def val_records(weights: str, data_yaml: str, imgsz: int = 640, name: str = "pred",
                project: str = r"D:/Downloads/ml_m5_data/runs", conf: float = 0.001,
                iou: float = 0.6, device: int = 0) -> dict:
    """用 Ultralytics 官方 val(save_txt=True, save_conf=True) 生成测试集预测并按原图坐标解析为 records。

    这样得到的预测框与官方评估流程（同一 letterbox/rect、NMS、conf、max_det、类别）完全一致，
    保证自评估器与官方 mAP 逐位一致；返回 {相对图片路径: [{cls, box, conf}, ...]}（按 conf 降序）。
    """
    from ultralytics import YOLO
    model = YOLO(str(weights))
    r = model.val(data=data_yaml, split="test", imgsz=int(imgsz), device=device, conf=conf, iou=iou,
                  max_det=300, save_txt=True, save_conf=True, plots=False, workers=0,
                  project=project, name=name, exist_ok=True, verbose=False)
    sv = Path(r.save_dir) / "labels"
    records = {}
    for f in sv.rglob("*.txt"):
        stem = f.stem
        if "_" in stem:
            d, rest = stem.split("_", 1)
            rel = f"{d}/{rest}.png"
        else:
            rel = stem + ".png"
        recs = []
        for line in f.read_text(encoding="utf-8").splitlines():
            p = line.split()
            if len(p) < 6:
                continue
            c = int(float(p[0])); cx, cy, w, h = map(float, p[1:5]); cf = float(p[5])
            recs.append({"cls": c, "box": [(cx - w / 2) * 640, (cy - h / 2) * 480,
                                          (cx + w / 2) * 640, (cy + h / 2) * 480], "conf": cf})
        recs.sort(key=lambda x: -x["conf"])
        records[rel] = recs
    return records


def _ap_101(recall: np.ndarray, precision: np.ndarray) -> float:
    """COCO 101 点插值 AP —— 与 Ultralytics 8.4.234 compute_ap 完全同式。

    recall/precision 按置信度降序的累计曲线；precision 取包络（非增），
    在 101 个 recall 阈值上取“首个达到该 recall 的检测点”的 precision 后求平均。
    """
    if len(recall) == 0:
        return 0.0
    mpre = np.concatenate(([1.0], precision, [0.0], [0.0]))
    np.maximum.accumulate(mpre[::-1], out=mpre[::-1])
    xs = np.linspace(0, 1, 101)
    return float(mpre[1 + np.searchsorted(recall, xs)].mean())


def evaluate_records(records: dict, gts: dict, iou_thrs=None) -> dict:
    """按 COCO 口径评估预测字典：mAP@0.5、mAP@0.5:0.95、分类别 AP、P/R/F1。

    匹配规则：对每个类别与每个 IoU 阈值，所有图片的预测按 conf 全局降序排列，逐条与同图同类
    未匹配 GT 中 IoU 最大的匹配，IoU>=阈值记为 TP，否则 FP；未匹配 GT 记为 FN。
    """
    if iou_thrs is None:
        iou_thrs = np.round(np.arange(0.5, 0.96, 0.05), 2)
    gts_by_cls = {c: [] for c in range(3)}
    for rel, gs in gts.items():
        for g in gs:
            gts_by_cls.setdefault(g["cls"], []).append((rel, g["box"]))
    n_gt = {c: len(gts_by_cls.get(c, [])) for c in range(3)}
    per_class = {}
    for c in range(3):
        # 汇总该类所有预测：(conf, rel, box)
        all_preds = []
        for rel, recs in records.items():
            for p in recs:
                if p["cls"] == c:
                    all_preds.append((p["conf"], rel, p["box"]))
        all_preds.sort(key=lambda x: -x[0])
        aps = {}
        p_at = r_at = f1_at = 0.0
        for thr in iou_thrs:
            used = defaultdict(set)
            tp = np.zeros(len(all_preds)); fp = np.zeros(len(all_preds))
            for i, (cf, rel, box) in enumerate(all_preds):
                best_j, best_iou = -1, 0.0
                for j, (grel, gbox) in enumerate(gts_by_cls.get(c, [])):
                    if grel != rel or j in used[rel]:
                        continue
                    v = iou_xyxy(box, gbox)
                    if v > best_iou:
                        best_iou, best_j = v, j
                if best_iou >= thr and best_j >= 0:
                    used[rel].add(best_j); tp[i] = 1
                else:
                    fp[i] = 1
            tp_c = np.cumsum(tp); fp_c = np.cumsum(fp)
            rec = tp_c / max(1, n_gt[c])
            prec = tp_c / np.maximum(1, tp_c + fp_c)
            ap = _ap_101(rec, prec) if n_gt[c] > 0 and len(all_preds) else 0.0
            aps[float(thr)] = ap
            if abs(thr - 0.5) < 1e-6:
                f1 = 2 * prec * rec / np.maximum(1e-12, prec + rec)
                if len(f1):
                    k = int(np.argmax(f1))
                    p_at, r_at, f1_at = float(prec[k]), float(rec[k]), float(f1[k])
        per_class[CLASS_NAMES[c]] = {
            "ap50": aps[0.5], "ap50_95": float(np.mean(list(aps.values()))),
            "precision": p_at, "recall": r_at, "f1": f1_at, "n_gt": n_gt[c],
            "n_pred": len(all_preds),
        }
    map50 = float(np.mean([per_class[k]["ap50"] for k in CLASS_NAMES]))
    map50_95 = float(np.mean([per_class[k]["ap50_95"] for k in CLASS_NAMES]))
    mp = float(np.mean([per_class[k]["precision"] for k in CLASS_NAMES]))
    mr = float(np.mean([per_class[k]["recall"] for k in CLASS_NAMES]))
    return {
        "precision": mp, "recall": mr,
        "f1": 2 * mp * mr / (mp + mr) if (mp + mr) > 0 else 0.0,
        "map50": map50, "map50_95": map50_95, "per_class": per_class,
    }


def wbf_fuse(per_model_records: list[dict], model_weights: list[float],
             iou_thr: float = 0.55) -> dict:
    """加权框融合（Weighted Boxes Fusion，Solovyev et al., 2021）。

    输入：per_model_records[m] 为第 m 个模型对同一批图片的预测 {rel: [{cls, box, conf}]}
         model_weights[m] 为第 m 个模型的权重（用验证集 mAP50-95 归一化，不看测试集）
    输出：融合后的预测 {rel: [{cls, box, conf}]}
    做法（逐图、逐类别）：按 conf 降序遍历所有模型的框；若与已有簇代表框同类的 IoU > iou_thr 则并入，
    否则新建簇；融合框 = Σ(权重·conf·框)/Σ(权重·conf)，融合置信度 = 平均置信度 × min(模型数, 簇大小)/模型数。
    """
    keys = list(per_model_records[0].keys())
    fused = {}
    for rel in keys:
        out = []
        for c in range(3):
            boxes = []
            for m, recs in enumerate(per_model_records):
                w = model_weights[m]
                for p in recs.get(rel, []):
                    if p["cls"] == c:
                        boxes.append((p["conf"], w, p["box"]))
            boxes.sort(key=lambda x: -x[0])
            clusters = []  # 每个簇: list of (conf, w, box)
            for cf, w, box in boxes:
                best_k, best_iou = -1, 0.0
                for k, cl in enumerate(clusters):
                    rep = cl[0][2]  # 簇代表（置信度最高的框）
                    v = iou_xyxy(box, rep)
                    if v > best_iou:
                        best_iou, best_k = v, k
                if best_iou > iou_thr and best_k >= 0:
                    clusters[best_k].append((cf, w, box))
                else:
                    clusters.append([(cf, w, box)])
            n_models = len(per_model_records)
            for cl in clusters:
                ws = np.array([c[0] * c[1] for c in cl], dtype=float)
                bx = np.array([c[2] for c in cl], dtype=float)
                if ws.sum() <= 0:
                    continue
                fused_box = (bx * ws[:, None]).sum(axis=0) / ws.sum()
                conf = float(np.mean([c[0] for c in cl]) * min(n_models, len(cl)) / n_models)
                out.append({"cls": c, "box": [float(v) for v in fused_box], "conf": conf})
        out.sort(key=lambda x: -x["conf"])
        fused[rel] = out
    return fused


def error_taxonomy(records: dict, gts: dict, conf_thr: float = 0.25,
                   match_iou: float = 0.5) -> tuple[list[dict], dict]:
    """按 conf>=conf_thr 的预测做逐帧贪心匹配与错误归类。

    归类口径
    --------
    对 GT（漏检侧）：匹配成功=TP（同时记录 IoU，IoU<0.75 记为“定位偏松”）；
      未匹配=漏检，细分为“类别混淆（存在异类预测框 IoU>=match_iou）”与“无近似预测”。
    对预测（误检侧）：匹配成功=TP；未匹配=误检，细分为
      “重复框”（与已被占用的同类 GT IoU>=0.3）、“类别混淆”（与异类 GT IoU>=match_iou）、
      “定位偏差”（与任意 GT IoU 在 [0.1, match_iou)）、“背景误检”（与任意 GT IoU<0.1）。
    返回：rows（逐帧），stats（汇总，含 per-class、错误类别计数、confusion 4×4、最差帧列表）
    """
    rows = []
    err_counts = Counter()
    gt_err_by_cls = {c: Counter() for c in range(3)}
    pred_err_by_cls = {c: Counter() for c in range(3)}
    per_cls_tp = {c: 0 for c in range(3)}
    gt_ious = {c: [] for c in range(3)}
    confusion = np.zeros((4, 4), dtype=int)
    details = []
    for rel in sorted(gts.keys()):
        gs = gts[rel]
        ps_all = sorted(records.get(rel, []), key=lambda x: -x["conf"])
        ps = [p for p in ps_all if p["conf"] >= conf_thr]
        used_gt = set()
        tp = fp = 0
        for p in ps:
            best_j, best_iou = -1, 0.0
            for j, g in enumerate(gs):
                if j in used_gt or g["cls"] != p["cls"]:
                    continue
                v = iou_xyxy(p["box"], g["box"])
                if v > best_iou:
                    best_iou, best_j = v, j
            if best_iou >= match_iou and best_j >= 0:
                used_gt.add(best_j); tp += 1
                per_cls_tp[p["cls"]] += 1
                gt_ious[gs[best_j]["cls"]].append(best_iou)
                confusion[gs[best_j]["cls"], p["cls"]] += 1
                if best_iou < 0.75:
                    err_counts["tp_loose_iou"] += 1
            else:
                fp += 1
                confusion[3, p["cls"]] += 1
                # 误检归类
                dup_iou, any_iou, other_cls_iou = 0.0, 0.0, 0.0
                for j, g in enumerate(gs):
                    v = iou_xyxy(p["box"], g["box"])
                    if g["cls"] == p["cls"] and j in used_gt:
                        dup_iou = max(dup_iou, v)
                    if g["cls"] != p["cls"]:
                        other_cls_iou = max(other_cls_iou, v)
                    any_iou = max(any_iou, v)
                if dup_iou >= 0.3:
                    kind = "重复框"
                elif other_cls_iou >= match_iou:
                    kind = "类别混淆"
                elif any_iou >= 0.1:
                    kind = "定位偏差"
                else:
                    kind = "背景误检"
                err_counts[kind] += 1
                pred_err_by_cls[p["cls"]][kind] += 1
        fn = len(gs) - len(used_gt)
        for j, g in enumerate(gs):
            if j not in used_gt:
                confusion[g["cls"], 3] += 1
                other_iou = 0.0
                for p in ps:
                    if p["cls"] != g["cls"]:
                        other_iou = max(other_iou, iou_xyxy(p["box"], g["box"]))
                kind = "类别混淆漏检" if other_iou >= match_iou else "无近似预测漏检"
                err_counts[kind] += 1
                gt_err_by_cls[g["cls"]][kind] += 1
                details.append({"file": rel, "kind": "FN", "cls": g["cls"], "cls_cn": CN[g["cls"]],
                                "sub": kind, "iou": None, "conf": None, "box": g["box"]})
        rows.append({"file": rel, "n_gt": len(gs), "n_pred": len(ps), "tp": tp, "fp": fp, "fn": fn,
                     "errors": fp + fn, "empty": int(len(gs) == 0)})
    rows.sort(key=lambda x: (-x["errors"], x["file"]))
    empty = [r for r in rows if r["empty"]]
    n_gt = int(sum(r["n_gt"] for r in rows)); n_pred = int(sum(r["n_pred"] for r in rows))
    tp_sum = int(sum(r["tp"] for r in rows))
    iou_all = [v for c in range(3) for v in gt_ious[c]]
    stats = {
        "n_test_images": len(rows), "n_gt": n_gt, "n_pred": n_pred, "tp": tp_sum,
        "fp": int(sum(r["fp"] for r in rows)), "fn": int(sum(r["fn"] for r in rows)),
        "precision_at_025": tp_sum / max(1, n_pred), "recall_at_025": tp_sum / max(1, n_gt),
        "error_counts": dict(err_counts),
        "gt_error_by_class": {CN[c]: dict(gt_err_by_cls[c]) for c in range(3)},
        "pred_error_by_class": {CN[c]: dict(pred_err_by_cls[c]) for c in range(3)},
        "tp_by_class": {CN[c]: per_cls_tp[c] for c in range(3)},
        "tp_iou_mean_by_class": {CN[c]: (float(np.mean(gt_ious[c])) if gt_ious[c] else None)
                                 for c in range(3)},
        "tp_loose_ratio": (err_counts["tp_loose_iou"] / tp_sum) if tp_sum else 0.0,
        "empty": {
            "n_empty_images": len(empty),
            "images_with_fp": sum(1 for r in empty if r["fp"] > 0),
            "mean_fp_per_empty": float(np.mean([r["fp"] for r in empty])) if empty else 0.0,
            "max_fp_per_empty": int(max((r["fp"] for r in empty), default=0)),
        },
        "confusion_gt_pred": confusion.tolist(),
        "confusion_note": "4×4：行=GT（0蟑螂,1小鼠,2大鼠,3误检），列=预测（0/1/2,3漏检）",
        "top_error_files": rows[:12],
        "fn_details": details,
    }
    return rows, stats
