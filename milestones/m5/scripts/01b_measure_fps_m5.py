# -*- coding: utf-8 -*-
"""
M5 统一复测优化配置的推理 FPS（公平性补充）
==========================================
问题：FPS 在单次训练的评估阶段测得，会受笔记本 GPU 频率/后台占用/热状态影响
（例如 M3 记录的 YOLOv10s 为 65.1 FPS，而 M4 复训 40 epoch 配置的评估阶段测得 92.4 FPS，
同一权重在不同时段相差可达几十 %）。因此训练结束后在 GPU 空闲、同一进程内按固定顺序对
所有 best.pt 重新测一次 FPS，作为对比实验表的统一速度口径；原评估阶段测得值保留在
comparison_table.csv 的 fps_640_orig 列，便于核对。

输入：D:/Downloads/ml_m4_data/outputs/<exp_key>_metrics.json（取 best_weights、imgsz）
输出：D:/Downloads/ml_m5_data/outputs/fps_remeasure_m5.json
运行：python scripts/05_measure_fps.py
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import torch
import yaml
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent.parent
CFG = ROOT / "configs" / "m5_optimization.yaml"
OUT = Path(r"D:/Downloads/ml_m5_data/outputs")
ART = ROOT / "outputs"
TEST_IMAGES = Path(r"D:/Downloads/ml_m2_data/pest_yolo/images/test")
N_WARM, N_TIME = 10, 60


def measure(model: YOLO, files: list[str], imgsz: int) -> float:
    """batch=1 端到端 FPS：预热 10 帧后计时 60 帧（含预处理、推理与后处理）。"""
    list(model.predict(files[:N_WARM], imgsz=imgsz, device=0, verbose=False, stream=True))
    try:
        torch.cuda.synchronize()
    except Exception:
        pass
    t0 = time.perf_counter()
    list(model.predict(files[N_WARM:N_WARM + N_TIME], imgsz=imgsz, device=0, conf=0.25,
                       verbose=False, stream=True))
    try:
        torch.cuda.synchronize()
    except Exception:
        pass
    return N_TIME / (time.perf_counter() - t0)


def main() -> None:
    exps = yaml.safe_load(CFG.read_text(encoding="utf-8"))["experiments"]
    files = sorted(str(p) for p in TEST_IMAGES.rglob("*.png"))
    res = {}
    for key in exps:
        mp = OUT / f"{key}_metrics.json"
        if not mp.exists():
            continue
        d = json.loads(mp.read_text(encoding="utf-8"))
        w = Path(d["best_weights"])
        if not w.exists():
            print(f"[skip] {key}: weight missing")
            continue
        native = int(d["config"]["imgsz"])
        torch.cuda.empty_cache()
        model = YOLO(str(w))
        fps640 = measure(model, files, 640)
        fps_native = fps640 if native == 640 else measure(model, files, native)
        res[key] = {"fps_640": round(fps640, 1), "fps_native": round(fps_native, 1),
                    "native_imgsz": native,
                    "fps_640_orig": round(float(d["fps_batch1"]), 1)}
        print(f"{key:28s} FPS@640={fps640:6.1f}  FPS@{native}={fps_native:6.1f}  "
              f"(orig {d['fps_batch1']:.1f})", flush=True)
    (OUT / "fps_remeasure_m5.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved", OUT / "fps_remeasure_m5.json")


if __name__ == "__main__":
    main()
