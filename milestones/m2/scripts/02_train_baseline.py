# -*- coding: utf-8 -*-
"""
M2 基线复现：YOLOv10n 在清洗后数据上的微调与评估
=================================================
输入
----
--data      dataset_clean.yaml（训练/验证/测试，均已去重）
--full-data dataset_testfull.yaml（仅测试集不去重，用于敏感性对照）
--weights   yolov10n.pt（COCO 预训练权重）

输出
----
runs/<name>/weights/best.pt                 最佳权重
runs/<name>/results.csv                    逐 epoch 训练日志
runs/<name>/results.png                    损失与指标曲线
runs/<name>/confusion_matrix.png           验证集混淆矩阵
runs/<name>/eval_test/                     去重测试集评估（PR 曲线、混淆矩阵等）
runs/<name>/eval_test_full/                不去重测试集评估
outputs/baseline_metrics.json              基线指标、超参数、环境与耗时
outputs/baseline_metrics.csv               单行汇总表

说明
----
- 训练集、验证集、测试集均来自发布者原始划分，本脚本不重新划分；
- 测试集只用于最终评估，不参与调参；
- 评价统一用 conf=0.001、IoU=0.6 的 COCO 风格 mAP；
- FPS 为 RTX 4060 Laptop 上 batch=1、640 输入的端到端推理速度（含预处理/NMS）。
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import time
from pathlib import Path

import torch
from ultralytics import YOLO


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="YOLOv10n 基线训练与评估")
    p.add_argument("--data", default=r"D:/Downloads/ml_m2_data/pest_yolo/dataset_clean.yaml")
    p.add_argument("--full-data", default=r"D:/Downloads/ml_m2_data/pest_yolo/dataset_testfull.yaml")
    p.add_argument("--weights", default="yolov10n.pt")
    p.add_argument("--epochs", type=int, default=60)
    p.add_argument("--batch", type=int, default=16)
    p.add_argument("--imgsz", type=int, default=640)
    p.add_argument("--device", default="0")
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--name", default="baseline_yolov10n_s42")
    p.add_argument("--project", default=r"D:/Downloads/ml_m2_data/runs")
    p.add_argument("--out", default=r"D:/Downloads/ml_m2_data/outputs")
    return p.parse_args()


def metrics_dict(m, split: str) -> dict:
    """把 Ultralytics 的 DetMetrics 转成可写入 JSON 的字典。"""
    b = m.box
    names = m.names
    idx = [int(i) for i in b.ap_class_index]
    per_class = {}
    for j, ci in enumerate(idx):
        per_class[str(names[ci])] = {
            "precision": float(b.p[j]),
            "recall": float(b.r[j]),
            "ap50": float(b.ap50[j]),
            "ap50_95": float(b.ap[j]),
        }
    return {
        "split": split,
        "precision": float(b.mp),
        "recall": float(b.mr),
        "f1": float(2 * b.mp * b.mr / (b.mp + b.mr)) if (b.mp + b.mr) > 0 else 0.0,
        "map50": float(b.map50),
        "map50_95": float(b.map),
        "per_class": per_class,
    }


def measure_fps(model: YOLO, test_dir: Path, imgsz: int, device: str, n: int = 80) -> float:
    """在测试图像上测端到端 FPS：预热 10 张，统计 n 张的总耗时。"""
    files = sorted([p for p in test_dir.rglob("*") if p.suffix.lower() in {".png", ".jpg", ".jpeg"}])[:n + 10]
    if not files:
        return 0.0
    # 预热
    list(model.predict([str(p) for p in files[:10]], imgsz=imgsz, device=device,
                       verbose=False, stream=True))
    t0 = time.perf_counter()
    list(model.predict([str(p) for p in files[10:]], imgsz=imgsz, device=device,
                       conf=0.25, verbose=False, stream=True))
    dt = time.perf_counter() - t0
    return (len(files) - 10) / dt if dt > 0 else 0.0


def main() -> None:
    args = parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    project = Path(args.project)
    project.mkdir(parents=True, exist_ok=True)

    env = {
        "python": platform.python_version(),
        "torch": torch.__version__,
        "cuda": torch.version.cuda,
        "cuda_available": torch.cuda.is_available(),
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "",
        "ultralytics": __import__("ultralytics").__version__,
        "platform": platform.platform(),
        "cpu": platform.processor(),
    }
    (out / "environment.json").write_text(
        json.dumps(env, ensure_ascii=False, indent=2), encoding="utf-8")

    config = {
        "model": args.weights, "data": args.data, "epochs": args.epochs,
        "batch": args.batch, "imgsz": args.imgsz, "seed": args.seed,
        "optimizer": "SGD", "lr0": 0.01, "lrf": 0.01, "momentum": 0.937,
        "weight_decay": 0.0005, "warmup_epochs": 3.0, "patience": 20,
        "amp": True, "deterministic": True, "workers": args.workers,
        "augment": {"hsv_h": 0.015, "hsv_s": 0.5, "hsv_v": 0.35,
                    "degrees": 0.0, "translate": 0.1, "scale": 0.5,
                    "shear": 0.0, "perspective": 0.0005, "flipud": 0.0,
                    "fliplr": 0.5, "mosaic": 1.0, "mixup": 0.1,
                    "copy_paste": 0.0, "close_mosaic": 10},
        "eval": {"conf": 0.001, "iou": 0.6, "split": "test"},
    }
    (out / "training_config.json").write_text(
        json.dumps({"config": config, "environment": env}, ensure_ascii=False, indent=2),
        encoding="utf-8")

    model = YOLO(args.weights)
    t0 = time.perf_counter()
    model.train(
        data=args.data, epochs=args.epochs, batch=args.batch, imgsz=args.imgsz,
        device=args.device, workers=args.workers, project=str(project), name=args.name,
        exist_ok=True, seed=args.seed, deterministic=True, optimizer="SGD",
        lr0=0.01, lrf=0.01, momentum=0.937, weight_decay=0.0005,
        warmup_epochs=3.0, patience=20, amp=True, cache="disk", plots=True,
        hsv_h=0.015, hsv_s=0.5, hsv_v=0.35, degrees=0.0, translate=0.1,
        scale=0.5, shear=0.0, perspective=0.0005, flipud=0.0, fliplr=0.5,
        mosaic=1.0, mixup=0.1, copy_paste=0.0, close_mosaic=10,
        verbose=True,
    )
    train_seconds = time.perf_counter() - t0
    run_dir = project / args.name
    best_path = run_dir / "weights" / "best.pt"
    best = YOLO(str(best_path))

    results = {"config": config, "environment": env,
               "train_seconds": train_seconds,
               "train_minutes": train_seconds / 60.0,
               "params_million": sum(p.numel() for p in best.model.parameters()) / 1e6,
               "best_weights": str(best_path)}

    # 去重测试集（主指标）
    m_clean = best.val(data=args.data, split="test", imgsz=args.imgsz, device=args.device,
                       conf=0.001, iou=0.6, plots=True, project=str(project),
                       name=f"{args.name}_eval_test", exist_ok=True, verbose=False)
    results["test_clean"] = metrics_dict(m_clean, "test_clean")

    # 不去重测试集（敏感性对照）
    m_full = best.val(data=args.full_data, split="test", imgsz=args.imgsz, device=args.device,
                      conf=0.001, iou=0.6, plots=True, project=str(project),
                      name=f"{args.name}_eval_test_full", exist_ok=True, verbose=False)
    results["test_full"] = metrics_dict(m_full, "test_full")

    fps = measure_fps(best, Path(r"D:/Downloads/ml_m2_data/pest_yolo/images/test"),
                      args.imgsz, args.device)
    results["fps_batch1"] = fps

    (out / "baseline_metrics.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    with (out / "baseline_metrics.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["split", "precision", "recall", "f1", "map50", "map50_95",
                    "train_minutes", "params_million", "fps_batch1"])
        for key in ("test_clean", "test_full"):
            r = results[key]
            w.writerow([key, f"{r['precision']:.6f}", f"{r['recall']:.6f}",
                        f"{r['f1']:.6f}", f"{r['map50']:.6f}", f"{r['map50_95']:.6f}",
                        f"{train_seconds/60:.2f}", f"{results['params_million']:.4f}",
                        f"{fps:.2f}"])
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
