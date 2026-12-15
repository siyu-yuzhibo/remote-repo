# -*- coding: utf-8 -*-
"""
M5 优化实验（训练期）：单配置训练 + 统一评估脚本
==================================================
输入
----
configs/m5_optimization.yaml  各优化配置（模型权重、改动因子、依据）
D:/Downloads/ml_m2_data/pest_yolo/dataset_clean.yaml  M2 清洗后的固定划分
（复用实验）D:/Downloads/ml_m3_data/outputs/*_metrics.json、M2 baseline_metrics.json

输出
----
D:/Downloads/ml_m5_data/runs/<exp_key>/         训练产物（best.pt、results.csv、曲线）
D:/Downloads/ml_m5_data/outputs/<exp_key>_metrics.json  统一口径指标（测试集、FPS、耗时、显存、类别 AP）
D:/Downloads/ml_m5_data/outputs/<exp_key>_config.json   本次实验的完整配置与运行环境

运行示例
--------
python scripts/01_run_experiment.py --exp-key b0_yolov10n_e20
python scripts/01_run_experiment.py --exp-key c1_yolov10s_e40_cos
python scripts/01_run_experiment.py --exp-key c1_yolov10s_e20_init   # 复用 M3 结果，不重复训练
python scripts/01_run_experiment.py --all-new                        # 依次跑所有 M5 新训练实验

评估口径（与 M2/M3 完全一致）
-----------------------------
- 测试集：dataset_clean.yaml 的 test 划分（336 帧，去重后）
- conf=0.001，IoU(NMS)=0.6，imgsz 默认 640（实验显式改 imgsz 时按该实验 imgsz 评估）
- 主指标：mAP@0.5、mAP@0.5:0.95、P、R、F1、分类别 AP
- FPS：batch=1，640 输入（另测实验原生 imgsz），含预处理与后处理，预热 10 帧后计时 60 帧
"""
from __future__ import annotations

import argparse
import json
import platform
import shutil
import time
from pathlib import Path

import pandas as pd
import torch
import yaml
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "configs" / "m5_optimization.yaml"
M2_RUN = Path(r"D:/Downloads/ml_m2_data/runs/baseline_yolov10n_s42")
M2_PEAK_GB = 2.99  # M2 报告/日志记录的训练显存峰值（M2 JSON 未落盘该字段）
M5_WEIGHT_FILES = ["yolov10n.pt", "yolov10s.pt", "yolov8s.pt", "rtdetr-l.pt"]


def metrics_dict(m, split: str) -> dict:
    """把 Ultralytics DetMetrics 转成可落盘的字典（与 M2/M3 同一实现）。"""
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


def measure_fps(model: YOLO, files: list[str], imgsz: int, device: str,
                n: int = 60, warmup: int = 10) -> float:
    """batch=1 端到端 FPS：先预热 warmup 帧，再计时 n 帧（含预处理与后处理）。"""
    if len(files) < warmup + n:
        n = max(1, len(files) - warmup)
    list(model.predict(files[:warmup], imgsz=imgsz, device=device,
                       verbose=False, stream=True))
    t0 = time.perf_counter()
    list(model.predict(files[warmup:warmup + n], imgsz=imgsz, device=device,
                       conf=0.25, verbose=False, stream=True))
    dt = time.perf_counter() - t0
    return n / dt if dt > 0 else 0.0


def env_dict() -> dict:
    return {
        "python": platform.python_version(),
        "torch": torch.__version__,
        "cuda": torch.version.cuda,
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "",
        "ultralytics": __import__("ultralytics").__version__,
        "platform": platform.platform(),
        "cpu": platform.processor(),
    }


def flatten_config(exp_key: str, exp: dict, common: dict) -> dict:
    """合并 common 与实验配置，得到落盘的扁平配置。"""
    cfg = {
        "exp_key": exp_key,
        "display": exp["display"],
        "tag": exp["tag"],
        "group": exp["group"],
        "parent": exp["parent"],
        "change": exp["change"],
        "rationale": exp["rationale"],
        "weights": exp["weights"],
        "data": common["data"],
        "epochs": int(exp.get("epochs", common.get("epochs", 20))),
        "batch": int(exp["batch"]),
        "imgsz": int(exp.get("imgsz", common["imgsz"])),
        "optimizer": exp["optimizer"],
        "lr0": exp["lr0"],
        "lrf": exp["lrf"],
        "momentum": exp["momentum"],
        "weight_decay": exp["weight_decay"],
        "amp": bool(exp["amp"]),
        "cos_lr": bool(exp.get("cos_lr", False)),
        "workers": int(exp["workers"]),
        "seed": int(common["seed"]),
        "deterministic": bool(common["deterministic"]),
        "patience": int(exp["epochs"]),
        "cache": common["cache"],
        "close_mosaic": int(exp.get("close_mosaic", common["close_mosaic"])),
        "warmup_epochs": 3.0,
        "augment": {**common["augment"], **exp.get("augment_overrides", {})},
        "eval": {"conf": common["eval_conf"], "iou": common["eval_iou"], "split": "test"},
    }
    return cfg


def import_reuse(exp_key: str, exp: dict, common: dict, out: Path) -> dict:
    """复用 M2/M3 已完成的运行结果，整理成 M4 统一 schema，不重复训练。"""
    src = json.loads(Path(exp["reuse"]).read_text(encoding="utf-8"))
    exp_fill = dict(exp)
    if "batch" not in exp_fill:  # M2 基线复用项未在 yaml 重复写超参，从 M2 结果回填
        sc = src["config"]
        exp_fill.update({k: sc[k] for k in ("batch", "optimizer", "lr0", "lrf", "momentum",
                                             "weight_decay", "amp", "workers", "epochs")})
        exp_fill["imgsz"] = sc["imgsz"]
    cfg = flatten_config(exp_key, exp_fill, common)
    cfg["environment"] = src.get("environment") or src["config"].get("environment", {})
    if exp.get("reuse_kind") == "M2":
        # M2 JSON 里没有 best_epoch/epochs_ran/peak_gpu_gb，从 results.csv 与 M2 报告补录
        df = pd.read_csv(M2_RUN / "results.csv")
        df.columns = [c.strip() for c in df.columns]
        best_epoch = int(df.loc[df["metrics/mAP50-95(B)"].idxmax(), "epoch"])
        epochs_ran = int(df["epoch"].max())
        peak_gb = M2_PEAK_GB
        src_cfg = src["config"]
        cfg.update({"epochs": 60, "batch": src_cfg["batch"], "imgsz": src_cfg["imgsz"],
                    "optimizer": src_cfg["optimizer"], "lr0": src_cfg["lr0"],
                    "lrf": src_cfg["lrf"], "momentum": src_cfg["momentum"],
                    "weight_decay": src_cfg["weight_decay"], "amp": src_cfg["amp"],
                    "workers": src_cfg["workers"], "seed": src_cfg["seed"],
                    "patience": src_cfg["patience"], "warmup_epochs": src_cfg["warmup_epochs"],
                    "cos_lr": False, "close_mosaic": src_cfg["augment"]["close_mosaic"]})
        result = {
            "config": cfg,
            "provenance": {"type": "M2 复用（不重复训练）", "source": str(Path(exp["reuse"]))},
            "train_seconds": float(src["train_seconds"]),
            "train_minutes": float(src["train_minutes"]),
            "peak_gpu_gb": peak_gb,
            "params_million": float(src["params_million"]),
            "best_epoch": best_epoch,
            "epochs_ran": epochs_ran,
            "best_weights": src["best_weights"],
            "fps_batch1": float(src["fps_batch1"]),
            "fps_native": float(src["fps_batch1"]),
            "test_clean": src["test_clean"],
            "test_clean_640": src["test_clean"],
            "val_at_best": None,
            "environment": src.get("environment", {}),
        }
        if "test_full" in src:
            result["test_full"] = src["test_full"]
    else:  # M3 复用
        m = src
        cfg.update({
            "batch": m["config"]["batch"], "imgsz": m["config"]["imgsz"],
            "epochs": m["config"]["epochs"], "optimizer": m["config"]["optimizer"],
            "lr0": m["config"]["lr0"], "lrf": m["config"]["lrf"],
            "momentum": m["config"]["momentum"], "weight_decay": m["config"]["weight_decay"],
            "amp": m["config"]["amp"], "workers": m["config"]["workers"],
            "seed": m["config"]["seed"], "patience": m["config"]["patience"],
            "cos_lr": bool(m["config"].get("cos_lr", False)),
            "close_mosaic": m["config"]["close_mosaic"],
            "augment": dict(m["config"]["augment"]),
            "environment": m["config"].get("environment", {}),
            "display": m["config"]["display"],
        })
        run_dir = Path(m["best_weights"]).parent.parent
        val_best = None
        rcsv = run_dir / "results.csv"
        if rcsv.exists():
            df = pd.read_csv(rcsv)
            df.columns = [c.strip() for c in df.columns]
            idx = df["metrics/mAP50-95(B)"].idxmax()
            row = df.loc[idx]
            val_best = {
                "epoch": int(row["epoch"]),
                "precision": float(row[df.columns[df.columns.str.startswith("metrics/precision")][0]]),
                "recall": float(row[df.columns[df.columns.str.startswith("metrics/recall")][0]]),
                "map50": float(row["metrics/mAP50(B)"]),
                "map50_95": float(row["metrics/mAP50-95(B)"]),
            }
        result = {
            "config": cfg,
            "provenance": {"type": "M3 复用（同机同环境完成）", "source": str(Path(exp["reuse"]))},
            "train_seconds": float(m["train_seconds"]),
            "train_minutes": float(m["train_minutes"]),
            "peak_gpu_gb": float(m["peak_gpu_gb"]),
            "params_million": float(m["params_million"]),
            "best_epoch": int(m["best_epoch"]),
            "epochs_ran": int(m["epochs_ran"]),
            "best_weights": m["best_weights"],
            "fps_batch1": float(m["fps_batch1"]),
            "fps_native": float(m["fps_batch1"]),
            "test_clean": m["test_clean"],
            "test_clean_640": m["test_clean"],
            "val_at_best": val_best,
            "environment": m["config"].get("environment", {}),
        }
    (out / f"{exp_key}_config.json").write_text(
        json.dumps(result["config"], ensure_ascii=False, indent=2), encoding="utf-8")
    (out / f"{exp_key}_metrics.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def run_new(exp_key: str, exp: dict, common: dict, project: Path, out: Path) -> dict:
    """训练单个 M4 实验并在统一测试集上评估，返回结果字典并落盘。"""
    cfg = flatten_config(exp_key, exp, common)
    cfg["environment"] = env_dict()
    cfg["eval"].update({"conf": common["eval_conf"], "iou": common["eval_iou"]})
    name = exp_key
    model = YOLO(exp["weights"])
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    t0 = time.perf_counter()
    aug = cfg["augment"]
    model.train(
        data=cfg["data"], epochs=cfg["epochs"], batch=cfg["batch"], imgsz=cfg["imgsz"],
        device=0, workers=cfg["workers"], project=str(project), name=name,
        exist_ok=True, seed=cfg["seed"], deterministic=cfg["deterministic"],
        optimizer=cfg["optimizer"], lr0=cfg["lr0"], lrf=cfg["lrf"],
        momentum=cfg["momentum"], weight_decay=cfg["weight_decay"],
        warmup_epochs=cfg["warmup_epochs"], patience=cfg["patience"], amp=cfg["amp"],
        cos_lr=cfg["cos_lr"], cache=cfg["cache"], plots=True, val=True,
        hsv_h=aug["hsv_h"], hsv_s=aug["hsv_s"], hsv_v=aug["hsv_v"],
        degrees=aug["degrees"], translate=aug["translate"], scale=aug["scale"],
        shear=aug["shear"], perspective=aug["perspective"], flipud=aug["flipud"],
        fliplr=aug["fliplr"], mosaic=aug["mosaic"], mixup=aug["mixup"],
        copy_paste=aug["copy_paste"], close_mosaic=cfg["close_mosaic"], verbose=True,
    )
    train_seconds = time.perf_counter() - t0
    peak_gb = torch.cuda.max_memory_allocated() / 1e9 if torch.cuda.is_available() else 0.0

    run_dir = project / name
    best_path = run_dir / "weights" / "best.pt"
    best = YOLO(str(best_path))

    # 原生分辨率测试评估（与 M2/M3 同一口径：conf=0.001, iou=0.6）
    m_native = best.val(data=cfg["data"], split="test", imgsz=cfg["imgsz"], device=0,
                        conf=cfg["eval"]["conf"], iou=cfg["eval"]["iou"], plots=True,
                        project=str(project), name=f"{name}_eval_test",
                        exist_ok=True, verbose=False)
    native = metrics_dict(m_native, f"test_clean@{cfg['imgsz']}")
    # 固定 640 交叉评估：所有模型都在 640 输入下再比一次，避免分辨率混淆
    if cfg["imgsz"] != 640:
        m640 = best.val(data=cfg["data"], split="test", imgsz=640, device=0,
                        conf=cfg["eval"]["conf"], iou=cfg["eval"]["iou"], plots=False,
                        project=str(project), name=f"{name}_eval_test_640",
                        exist_ok=True, verbose=False)
        at640 = metrics_dict(m640, "test_clean@640")
    else:
        at640 = native

    files = sorted(str(p) for p in Path(common["test_images"]).rglob("*.png"))
    fps_640 = measure_fps(best, files, 640, "0", n=int(common["fps_n"]))
    fps_native = fps_640 if cfg["imgsz"] == 640 else measure_fps(
        best, files, cfg["imgsz"], "0", n=int(common["fps_n"]))

    rcsv = run_dir / "results.csv"
    val_best = None
    if rcsv.exists():
        df = pd.read_csv(rcsv)
        df.columns = [c.strip() for c in df.columns]
        best_epoch = int(df.loc[df["metrics/mAP50-95(B)"].idxmax(), "epoch"])
        epochs_ran = int(df["epoch"].max())
        row = df.loc[df["metrics/mAP50-95(B)"].idxmax()]
        val_best = {
            "epoch": best_epoch,
            "precision": float(row[df.columns[df.columns.str.startswith("metrics/precision")][0]]),
            "recall": float(row[df.columns[df.columns.str.startswith("metrics/recall")][0]]),
            "map50": float(row["metrics/mAP50(B)"]),
            "map50_95": float(row["metrics/mAP50-95(B)"]),
        }
    else:
        best_epoch, epochs_ran = -1, 0

    result = {
        "config": cfg,
        "provenance": {"type": "M5 新训练", "source": str(run_dir)},
        "train_seconds": train_seconds,
        "train_minutes": train_seconds / 60.0,
        "peak_gpu_gb": peak_gb,
        "params_million": sum(p.numel() for p in best.model.parameters()) / 1e6,
        "best_epoch": best_epoch,
        "epochs_ran": epochs_ran,
        "best_weights": str(best_path),
        "fps_batch1": fps_640,
        "fps_native": fps_native,
        "test_clean": native,
        "test_clean_640": at640,
        "val_at_best": val_best,
        "environment": cfg["environment"],
    }
    (out / f"{exp_key}_config.json").write_text(
        json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / f"{exp_key}_metrics.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="M4 单实验训练/评估")
    parser.add_argument("--exp-key", default=None, help="实验键名（configs/m4_experiments.yaml）")
    parser.add_argument("--all-new", action="store_true", help="依次运行全部未完成的 M5 新训练实验")
    parser.add_argument("--all", action="store_true", help="先在复用实验落盘，再跑全部新训练实验")
    parser.add_argument("--force", action="store_true", help="覆盖已存在的输出")
    args = parser.parse_args()

    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    common = cfg["common"]
    exps = cfg["experiments"]
    project, out = Path(common["project"]), Path(common["out"])
    project.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)

    def run_one(key: str) -> None:
        exp = exps[key]
        out_file = out / f"{key}_metrics.json"
        if out_file.exists() and not args.force:
            print(f"[skip] {key} already exists: {out_file}", flush=True)
            return
        print(f"[start] {key} @ {time.strftime('%H:%M:%S')}", flush=True)
        if "reuse" in exp:
            res = import_reuse(key, exp, common, out)
        else:
            res = run_new(key, exp, common, project, out)
        t = res["test_clean"]
        print(f"[done] {key}: best_ep={res['best_epoch']} min={res['train_minutes']:.2f} "
              f"mAP50={t['map50']*100:.2f} mAP50-95={t['map50_95']*100:.2f} "
              f"P={t['precision']*100:.2f} R={t['recall']*100:.2f} fps={res['fps_batch1']:.1f}",
              flush=True)

    if args.exp_key:
        run_one(args.exp_key)
    elif args.all or args.all_new:
        for key in exps:
            if args.all_new and "reuse" in exps[key]:
                continue
            run_one(key)
    else:
        parser.error("请指定 --exp-key 或 --all / --all-new")


if __name__ == "__main__":
    # Windows DataLoader 使用 spawn，需 main guard + freeze_support
    from multiprocessing import freeze_support
    freeze_support()
    main()
