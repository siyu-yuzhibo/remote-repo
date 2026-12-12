# -*- coding: utf-8 -*-
"""
M3 候选模型初步训练与统一评估
================================
输入
----
configs/candidates.yaml       模型列表、数据路径、超参数
D:/Downloads/ml_m2_data/pest_yolo/dataset_clean.yaml  M2 清洗后的同一划分

输出
----
D:/Downloads/ml_m3_data/runs/<name>/             best.pt、results.csv、训练曲线
D:/Downloads/ml_m3_data/outputs/<name>_metrics.json
D:/Downloads/ml_m3_data/outputs/<name>_config.json
D:/Downloads/ml_m3_data/outputs/candidate_summary.csv

运行示例
--------
python scripts/01_train_candidates.py --model-key c1_yolov10s
python scripts/01_train_candidates.py --model-key c3_rtdetr_l --epochs 1   # 冒烟测试
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import time
from pathlib import Path

import pandas as pd
import torch
import yaml
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "configs" / "candidates.yaml"


def metrics_dict(m, split: str) -> dict:
    """把 Ultralytics DetMetrics 转成可落盘的字典。"""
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


def measure_fps(model: YOLO, test_dir: Path, imgsz: int, device: str, n: int = 60) -> float:
    """batch=1 端到端 FPS：预热 10 张，统计 n 张（含预处理与 NMS）。"""
    files = sorted(p for p in test_dir.rglob("*.png"))[: n + 10]
    if not files:
        return 0.0
    list(model.predict([str(p) for p in files[:10]], imgsz=imgsz, device=device,
                       verbose=False, stream=True))
    t0 = time.perf_counter()
    list(model.predict([str(p) for p in files[10:]], imgsz=imgsz, device=device,
                       conf=0.25, verbose=False, stream=True))
    dt = time.perf_counter() - t0
    return (len(files) - 10) / dt if dt > 0 else 0.0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-key", required=True,
                        choices=["c1_yolov10s", "c2_yolov8s", "c3_rtdetr_l"])
    parser.add_argument("--epochs", type=int, default=None, help="覆盖配置中的 epochs")
    parser.add_argument("--name", default=None, help="覆盖 run 名称")
    args = parser.parse_args()

    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    common = cfg["common"]
    mc = cfg["models"][args.model_key]
    epochs = args.epochs if args.epochs is not None else int(common["epochs"])
    name = args.name or args.model_key
    project = Path(common["project"])
    out = Path(common["out"])
    project.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)

    env = {
        "python": platform.python_version(),
        "torch": torch.__version__,
        "cuda": torch.version.cuda,
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "",
        "ultralytics": __import__("ultralytics").__version__,
        "platform": platform.platform(),
        "cpu": platform.processor(),
    }
    config = {
        "model_key": args.model_key, "display": mc["display"],
        "weights": mc["weights"], "data": common["data"],
        "epochs": epochs, "batch": mc["batch"], "imgsz": common["imgsz"],
        "optimizer": mc["optimizer"], "lr0": mc["lr0"], "lrf": mc["lrf"],
        "momentum": mc["momentum"], "weight_decay": mc["weight_decay"],
        "amp": mc["amp"], "workers": mc["workers"], "seed": common["seed"],
        "deterministic": common["deterministic"], "patience": common["patience"],
        "cache": common["cache"], "close_mosaic": common["close_mosaic"],
        "augment": common["augment"], "environment": env,
    }
    (out / f"{name}_config.json").write_text(
        json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")

    model = YOLO(mc["weights"])
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    t0 = time.perf_counter()
    model.train(
        data=common["data"], epochs=epochs, batch=mc["batch"], imgsz=common["imgsz"],
        device=0, workers=mc["workers"], project=str(project), name=name,
        exist_ok=True, seed=common["seed"], deterministic=common["deterministic"],
        optimizer=mc["optimizer"], lr0=mc["lr0"], lrf=mc["lrf"],
        momentum=mc["momentum"], weight_decay=mc["weight_decay"],
        warmup_epochs=3.0, patience=common["patience"], amp=mc["amp"],
        cache=common["cache"], plots=True, val=True,
        hsv_h=common["augment"]["hsv_h"], hsv_s=common["augment"]["hsv_s"],
        hsv_v=common["augment"]["hsv_v"], degrees=common["augment"]["degrees"],
        translate=common["augment"]["translate"], scale=common["augment"]["scale"],
        shear=common["augment"]["shear"], perspective=common["augment"]["perspective"],
        flipud=common["augment"]["flipud"], fliplr=common["augment"]["fliplr"],
        mosaic=common["augment"]["mosaic"], mixup=common["augment"]["mixup"],
        copy_paste=common["augment"]["copy_paste"],
        close_mosaic=common["close_mosaic"], verbose=True,
    )
    train_seconds = time.perf_counter() - t0
    peak_gb = torch.cuda.max_memory_allocated() / 1e9 if torch.cuda.is_available() else 0.0

    run_dir = project / name
    best_path = run_dir / "weights" / "best.pt"
    best = YOLO(str(best_path))
    m_clean = best.val(data=common["data"], split="test", imgsz=common["imgsz"],
                       device=0, conf=0.001, iou=0.6, plots=True,
                       project=str(project), name=f"{name}_eval_test",
                       exist_ok=True, verbose=False)
    fps = measure_fps(best, Path(r"D:/Downloads/ml_m2_data/pest_yolo/images/test"),
                      common["imgsz"], "0")

    results_csv = run_dir / "results.csv"
    if results_csv.exists():
        df = pd.read_csv(results_csv)
        df.columns = [c.strip() for c in df.columns]
        best_epoch = int(df.loc[df["metrics/mAP50-95(B)"].idxmax(), "epoch"])
        epochs_ran = int(df["epoch"].max())
    else:
        best_epoch, epochs_ran = -1, 0

    result = {
        "config": config,
        "train_seconds": train_seconds,
        "train_minutes": train_seconds / 60.0,
        "peak_gpu_gb": peak_gb,
        "params_million": sum(p.numel() for p in best.model.parameters()) / 1e6,
        "best_epoch": best_epoch,
        "epochs_ran": epochs_ran,
        "best_weights": str(best_path),
        "fps_batch1": fps,
        "test_clean": metrics_dict(m_clean, "test_clean"),
    }
    (out / f"{name}_metrics.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    # 汇总表（所有已完成的候选）
    rows = []
    for p in sorted(out.glob("*_metrics.json")):
        if p.name.endswith("_config.json"):
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        c = d["config"]
        t = d["test_clean"]
        rows.append([c["display"], c["epochs"], d["params_million"], d["train_minutes"],
                     d["peak_gpu_gb"], d["best_epoch"], t["precision"], t["recall"],
                     t["f1"], t["map50"], t["map50_95"], d["fps_batch1"]])
    with (out / "candidate_summary.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "epochs", "params_m", "train_min", "peak_gpu_gb",
                    "best_epoch", "precision", "recall", "f1", "map50", "map50_95", "fps"])
        w.writerows(rows)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    # Windows 下 DataLoader 使用 spawn，必须有 main guard
    from multiprocessing import freeze_support
    freeze_support()
    main()
