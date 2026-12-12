# -*- coding: utf-8 -*-
"""
生成基线结果图与失败案例分析
输入：runs/baseline_yolov10n_s42/{results.csv,weights/best.pt}、
      images/test、labels/test
输出：
  figures/fig3-1_training_curves.png
  figures/fig4-1_pr_curve.png
  figures/fig4-2_error_breakdown.png
  figures/fig4-3_failure_cases.png
  outputs/failure_cases.csv
  outputs/failure_analysis.json
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
from ultralytics import YOLO

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["savefig.dpi"] = 300
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False

ROOT = Path(r"D:/Downloads/机器学习/M2-清洗与基线（第12周）")
DATA = Path(r"D:/Downloads/ml_m2_data/pest_yolo")
RUN = Path(r"D:/Downloads/ml_m2_data/runs/baseline_yolov10n_s42")
OUT = Path(r"D:/Downloads/ml_m2_data/outputs")
FIG = ROOT / "figures"
FIG.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)
CN = ["蟑螂", "小鼠", "大鼠"]
COLORS = ["#3B6EA8", "#D18B47", "#5C8F63"]


def fig_training_curves():
    df = pd.read_csv(RUN / "results.csv")
    df.columns = [c.strip() for c in df.columns]
    ep = df["epoch"]
    best_idx = int(df["metrics/mAP50-95(B)"].idxmax())
    best_ep = int(df.loc[best_idx, "epoch"])
    fig, axes = plt.subplots(1, 2, figsize=(11.3, 4.1))
    axes[0].plot(ep, df["train/box_loss"], color="#3B6EA8", lw=1.6, label="训练 box_loss")
    axes[0].plot(ep, df["train/cls_loss"], color="#D18B47", lw=1.6, label="训练 cls_loss")
    axes[0].plot(ep, df["train/dfl_loss"], color="#5C8F63", lw=1.4, label="训练 dfl_loss")
    axes[0].plot(ep, df["val/box_loss"], color="#3B6EA8", lw=1.1, ls="--", alpha=0.65, label="验证 box_loss")
    axes[0].plot(ep, df["val/cls_loss"], color="#D18B47", lw=1.1, ls="--", alpha=0.65, label="验证 cls_loss")
    axes[0].axvline(best_ep, color="#8A3B3B", lw=0.9, ls=":")
    axes[0].set_xlabel("epoch")
    axes[0].set_ylabel("损失")
    axes[0].set_title("(a) 训练与验证损失", loc="left", fontsize=10)
    axes[0].legend(frameon=False, ncol=2, fontsize=7.2)

    axes[1].plot(ep, df["metrics/mAP50(B)"], color="#3B6EA8", lw=1.8, label="mAP@0.5")
    axes[1].plot(ep, df["metrics/mAP50-95(B)"], color="#D18B47", lw=1.8, label="mAP@0.5:0.95")
    axes[1].plot(ep, df["metrics/precision(B)"], color="#5C8F63", lw=1.1, ls="--", label="Precision")
    axes[1].plot(ep, df["metrics/recall(B)"], color="#8A3B3B", lw=1.1, ls="--", label="Recall")
    axes[1].axvline(best_ep, color="#555555", lw=0.9, ls=":")
    y = float(df.loc[best_idx, "metrics/mAP50-95(B)"])
    axes[1].annotate(f"最佳 epoch {best_ep}\nmAP50-95={y:.3f}", xy=(best_ep, y),
                     xytext=(max(0, best_ep - 24), max(0.1, y - 0.28)), fontsize=8,
                     arrowprops=dict(arrowstyle="->", color="#555555", lw=0.8))
    axes[1].set_xlabel("epoch")
    axes[1].set_ylabel("指标")
    axes[1].set_ylim(0, 1.02)
    axes[1].set_title("(b) 验证集检测指标", loc="left", fontsize=10)
    axes[1].legend(frameon=False, ncol=2, fontsize=7.6)
    fig.tight_layout()
    fig.savefig(FIG / "fig3-1_training_curves.png", bbox_inches="tight")
    plt.close(fig)
    return {"best_epoch": best_ep, "best_map50_95": y, "epochs_ran": int(ep.max())}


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
        c = int(p[0])
        cx, cy, bw, bh = map(float, p[1:])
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


def compute_pr(model):
    """按 conf=0.001 收集每类预测，返回 (score, tp) 记录与真实框数。"""
    img_dir = DATA / "images" / "test"
    lbl_dir = DATA / "labels" / "test"
    records = {c: [] for c in range(3)}
    n_gt = Counter()
    for f in sorted(img_dir.rglob("*.png")):
        rel = f.relative_to(img_dir)
        gts = load_gt(lbl_dir / rel.with_suffix(".txt"))
        for g in gts:
            n_gt[g["cls"]] += 1
        preds = pred_boxes(model.predict(str(f), imgsz=640, conf=0.001, iou=0.6,
                                         max_det=300, verbose=False)[0])
        matched = set()
        for p in preds:
            best_j, best_iou = -1, 0.0
            for j, g in enumerate(gts):
                if j in matched or g["cls"] != p["cls"]:
                    continue
                v = iou_xyxy(p["box"], g["box"])
                if v > best_iou:
                    best_iou, best_j = v, j
            is_tp = best_iou >= 0.5 and best_j >= 0
            if is_tp:
                matched.add(best_j)
            records[p["cls"]].append((p["conf"], int(is_tp)))
    return records, n_gt


def fig_pr(records, n_gt):
    fig, ax = plt.subplots(figsize=(6.4, 5.0))
    all_items = []
    for ci, k in enumerate(range(3)):
        items = records[k]
        if not items:
            continue
        scores = np.array([x[0] for x in items])
        tps = np.array([x[1] for x in items])
        order = np.argsort(-scores)
        tps = tps[order]
        tp_cum = np.cumsum(tps)
        fp_cum = np.cumsum(1 - tps)
        rec = tp_cum / max(1, n_gt[k])
        prec = tp_cum / np.maximum(1, tp_cum + fp_cum)
        ax.step(rec, prec, where="post", color=COLORS[k], lw=1.6, label=CN[k])
        all_items.extend(items)
    scores = np.array([x[0] for x in all_items])
    tps = np.array([x[1] for x in all_items])
    order = np.argsort(-scores)
    tps = tps[order]
    tp_cum = np.cumsum(tps)
    fp_cum = np.cumsum(1 - tps)
    rec = tp_cum / max(1, sum(n_gt.values()))
    prec = tp_cum / np.maximum(1, tp_cum + fp_cum)
    ax.plot(rec, prec, color="#333333", lw=2.0, label="全部类别")
    ax.set_xlim(0, 1.0)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel("召回率 Recall")
    ax.set_ylabel("精确率 Precision")
    ax.legend(frameon=False, loc="lower left", fontsize=8.5)
    fig.tight_layout()
    fig.savefig(FIG / "fig4-1_pr_curve.png", bbox_inches="tight")
    plt.close(fig)


def analyze_predictions(model):
    img_dir = DATA / "images" / "test"
    lbl_dir = DATA / "labels" / "test"
    rows = []
    confusion = np.zeros((4, 4), dtype=int)  # 行GT/误检，列预测/漏检
    per_counts = {c: {"tp": 0, "fp": 0, "fn": 0} for c in range(3)}
    for f in sorted(img_dir.rglob("*.png")):
        rel = f.relative_to(img_dir)
        gts = load_gt(lbl_dir / rel.with_suffix(".txt"))
        preds = pred_boxes(model.predict(str(f), imgsz=640, conf=0.25, iou=0.6,
                                         verbose=False)[0])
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
            if best_iou >= 0.5 and best_j >= 0:
                matched.add(best_j)
                tp += 1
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
                     "tp": tp, "fp": fp, "fn": fn, "errors": fp + fn,
                     "empty": int(len(gts) == 0)})
    rows.sort(key=lambda x: (-x["errors"], x["file"]))
    with (OUT / "failure_cases.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    empty = [r for r in rows if r["empty"]]
    stats = {
        "n_test_images": len(rows),
        "n_gt": int(sum(r["n_gt"] for r in rows)),
        "n_pred": int(sum(r["n_pred"] for r in rows)),
        "tp": int(sum(r["tp"] for r in rows)),
        "fp": int(sum(r["fp"] for r in rows)),
        "fn": int(sum(r["fn"] for r in rows)),
        "precision_at_025": float(sum(r["tp"] for r in rows) / max(1, sum(r["n_pred"] for r in rows))),
        "recall_at_025": float(sum(r["tp"] for r in rows) / max(1, sum(r["n_gt"] for r in rows))),
        "empty": {
            "n_empty_images": len(empty),
            "images_with_fp": sum(1 for r in empty if r["fp"] > 0),
            "mean_fp_per_empty": float(np.mean([r["fp"] for r in empty])) if empty else 0.0,
            "max_fp_per_empty": int(max((r["fp"] for r in empty), default=0)),
        },
        "per_class_counts": {CN[k]: per_counts[k] for k in range(3)},
        "confusion_gt_pred": confusion.tolist(),
        "confusion_note": "4×4：行=GT（0蟑螂,1小鼠,2大鼠,3误检），列=预测（0/1/2,3漏检）",
    }
    return rows, stats


def fig_error_breakdown(per_counts):
    keys = list(per_counts.keys())
    tp = [per_counts[k]["tp"] for k in keys]
    fn = [per_counts[k]["fn"] for k in keys]
    fp = [per_counts[k]["fp"] for k in keys]
    y = np.arange(len(keys))
    fig, ax = plt.subplots(figsize=(7.4, 3.8))
    ax.barh(y, tp, color="#5C8F63", label="TP（正确检出）")
    ax.barh(y, fn, left=tp, color="#D9A441", label="FN（漏检）")
    ax.barh(y, fp, left=np.array(tp) + np.array(fn), color="#B03A2E", label="FP（误检）")
    for i in range(len(keys)):
        total = tp[i] + fn[i] + fp[i]
        ax.text(total + 2, i, f"TP={tp[i]}  FN={fn[i]}  FP={fp[i]}", va="center", fontsize=8)
    ax.set_yticks(y, keys)
    ax.set_xlabel("框数 / 个")
    ax.set_xlim(0, max(np.array(tp) + np.array(fn) + np.array(fp)) * 1.38)
    ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.12), fontsize=8)
    ax.set_xlim(0, max(np.array(tp) + np.array(fn) + np.array(fp)) * 1.45)
    fig.tight_layout()
    fig.savefig(FIG / "fig4-2_error_breakdown.png", bbox_inches="tight")
    plt.close(fig)


def draw_failures(model, rows):
    # 空帧误检 1 张 + 不同任务/背景中错误最多的 5 张
    picks = []
    empties = [r for r in rows if r["empty"] and r["fp"] > 0]
    if empties:
        picks.append(empties[0])
    seen_jobs = {r["file"].split("/")[0] for r in picks}
    for r in rows:
        if len(picks) >= 6:
            break
        job = r["file"].split("/")[0]
        if job in seen_jobs or r["errors"] <= 0:
            continue
        picks.append(r)
        seen_jobs.add(job)
    picks = picks[:6]

    font_path = r"C:/Windows/Fonts/msyh.ttc"
    font = ImageFont.truetype(font_path, 15)
    small = ImageFont.truetype(font_path, 12)
    canvas = Image.new("RGB", (1280, 1540), "white")
    draw = ImageDraw.Draw(canvas)
    for k, r in enumerate(picks):
        img = Image.open(DATA / "images" / "test" / r["file"]).convert("RGB").resize((640, 480))
        d = ImageDraw.Draw(img)
        gts = load_gt(DATA / "labels" / "test" / Path(r["file"]).with_suffix(".txt"))
        # 先画预测（红），再画 GT（绿），保证 GT 不被覆盖
        res = model.predict(str(DATA / "images" / "test" / r["file"]), imgsz=640, conf=0.25,
                            iou=0.6, verbose=False)[0]
        if res.boxes is not None:
            for box, cls, conf in zip(res.boxes.xyxy.tolist(), res.boxes.cls.tolist(),
                                      res.boxes.conf.tolist()):
                d.rectangle(box, outline=(214, 69, 65), width=4)
                ty = min(464, box[3] + 2)
                d.text((box[0] + 2, ty), f"{CN[int(cls)]} {conf:.2f}", font=small,
                       fill=(255, 255, 255), stroke_width=2, stroke_fill=(120, 20, 20))
        for g in gts:
            gx1, gy1, gx2, gy2 = g["box"]
            d.rectangle([gx1 + 2, gy1 + 2, gx2 - 2, gy2 - 2], outline=(46, 160, 67), width=2)
            d.text((gx1 + 2, max(0, gy1 - 16)), CN[g["cls"]], font=font,
                   fill=(255, 255, 255), stroke_width=3, stroke_fill=(20, 80, 30))
        x, y = (k % 2) * 640, (k // 2) * 512
        canvas.paste(img.resize((640, 480)), (x, y))
        draw.rectangle([x, y, x + 640, y + 480], outline=(180, 180, 180), width=1)
        draw.text((x + 8, y + 486), f"({chr(97+k)}) {r['file']}  FN={r['fn']}  FP={r['fp']}",
                  font=small, fill=(40, 40, 40))
    canvas = canvas.crop((0, 0, 1280, 1540))
    canvas.save(FIG / "fig4-3_failure_cases.png", dpi=(300, 300))


def main():
    curve = fig_training_curves()
    model = YOLO(str(RUN / "weights" / "best.pt"))
    pr_records, n_gt = compute_pr(model)
    fig_pr(pr_records, n_gt)
    rows, stats = analyze_predictions(model)
    fig_error_breakdown(stats["per_class_counts"])
    draw_failures(model, rows)
    stats["training_curve"] = curve
    (OUT / "failure_analysis.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2),
                                               encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
