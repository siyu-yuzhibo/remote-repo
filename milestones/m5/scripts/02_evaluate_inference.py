# -*- coding: utf-8 -*-
"""
M5 优化实验（推理期）：TTA 推理优化与 WBF 模型融合
==================================================
输入
----
configs/m5_inference.yaml      单模型、TTA、WBF 融合的配置
D:/Downloads/ml_m2_data/pest_yolo/{images,labels}/test   同一去重测试集（336 帧）
D:/Downloads/ml_m4_data/outputs/*_metrics.json            M4 最优单模型权重与 Ultralytics 对照指标
输出
----
D:/Downloads/ml_m5_data/preds/<tag>_preds.json   每张测试图的预测框（conf>=0.001，坐标已映射回原图）
D:/Downloads/ml_m5_data/outputs/inference_metrics.json   各推理方案指标（Ultralytics 口径或自评估器口径）、FPS
D:/Downloads/ml_m5_data/outputs/evaluator_validation.json 自实现 COCO 风格评估器与 Ultralytics 的偏差核对
运行
----
python scripts/02_evaluate_inference.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import torch
import yaml
from ultralytics import YOLO

sys.path.insert(0, str(Path(__file__).resolve().parent))
from m5_common import (load_gt, load_all_gt, predict_records, evaluate_records,
                       wbf_fuse, error_taxonomy, iou_xyxy, val_records)  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CFG = ROOT / "configs" / "m5_inference.yaml"
OUT = Path(r"D:/Downloads/ml_m5_data/outputs")
PRED = Path(r"D:/Downloads/ml_m5_data/preds")
OUT.mkdir(parents=True, exist_ok=True)
PRED.mkdir(parents=True, exist_ok=True)


def metrics_dict(m, split: str) -> dict:
    """把 Ultralytics DetMetrics 转成字典（与 M2/M3/M4 同一实现）。"""
    b = m.box
    names = m.names
    idx = [int(i) for i in b.ap_class_index]
    per_class = {}
    for j, ci in enumerate(idx):
        per_class[str(names[ci])] = {
            "precision": float(b.p[j]), "recall": float(b.r[j]),
            "ap50": float(b.ap50[j]), "ap50_95": float(b.ap[j]),
        }
    return {"split": split, "precision": float(b.mp), "recall": float(b.mr),
            "f1": float(2 * b.mp * b.mr / (b.mp + b.mr)) if (b.mp + b.mr) > 0 else 0.0,
            "map50": float(b.map50), "map50_95": float(b.map), "per_class": per_class}


def measure_fps_one(model: YOLO, files: list[str], imgsz: int, n: int = 60,
                    warmup: int = 10, augment: bool = False) -> float:
    """单模型 batch=1 端到端 FPS（与 M2/M3/M4 相同的测量方法）。"""
    list(model.predict(files[:warmup], imgsz=imgsz, device=0, augment=augment,
                       verbose=False, stream=True))
    t0 = time.perf_counter()
    list(model.predict(files[warmup:warmup + n], imgsz=imgsz, device=0, conf=0.25,
                       augment=augment, verbose=False, stream=True))
    return n / (time.perf_counter() - t0)


def measure_fps_ensemble(models: list[YOLO], img_sizes: list[int], files: list[str],
                         weights: list[float], n: int = 60, warmup: int = 10) -> float:
    """两模型串行推理 + WBF 融合的端到端 FPS（batch=1，含预处理、NMS/WBF 后处理）。"""
    def run_one(path: str) -> None:
        recs_list = []
        for m, imgsz in zip(models, img_sizes):
            res = m.predict(path, imgsz=imgsz, device=0, conf=0.25, iou=0.6,
                            verbose=False)[0]
            recs = []
            if res.boxes is not None and len(res.boxes):
                for box, cls, cf in zip(res.boxes.xyxy.tolist(), res.boxes.cls.tolist(),
                                        res.boxes.conf.tolist()):
                    recs.append({"cls": int(cls), "box": box, "conf": float(cf)})
            recs_list.append({"img": recs})
        _ = wbf_fuse(recs_list, weights)
    for p in files[:warmup]:
        run_one(p)
    t0 = time.perf_counter()
    for p in files[warmup:warmup + n]:
        run_one(p)
    return n / (time.perf_counter() - t0)


def main() -> None:
    cfg = yaml.safe_load(CFG.read_text(encoding="utf-8"))
    img_dir = Path(cfg["data"]["test_images"])
    lbl_dir = Path(cfg["data"]["labels"])
    gts, rels = load_all_gt(img_dir, lbl_dir)
    files = [img_dir / r for r in rels]
    ev = cfg["eval"]
    result = {"single": {}, "validation": {}, "ensemble": None, "tta": None}

    # 1) 单模型预测 + 自评估器校验
    single_preds = {}
    for key, m in cfg["single_models"].items():
        p_json = PRED / f"{key}_preds.json"
        if p_json.exists():
            preds = json.loads(p_json.read_text(encoding="utf-8"))
        else:
            # 用官方 val(save_txt=True) 生成预测，保证与 Ultralytics 评估管线完全一致（含预处理/NMS）
            preds = val_records(m["weights"], cfg["data"]["yaml"], imgsz=int(m["imgsz"]),
                                name=f"pred_{key}", conf=ev["conf"], iou=ev["iou_nms"])
            p_json.write_text(json.dumps(preds, ensure_ascii=False), encoding="utf-8")
        single_preds[key] = preds
        mine = evaluate_records(preds, gts)
        u = json.loads(Path(m["ultralytics_metrics"]).read_text(encoding="utf-8"))
        ut = u["test_clean"]
        result["single"][key] = {
            "tag": m["tag"], "weights": m["weights"], "imgsz": m["imgsz"],
            "fps_batch1": float(u["fps_batch1"]), "params_million": float(u["params_million"]),
            "train_minutes": float(u["train_minutes"]),
            "ultralytics": {k: ut[k] for k in ("precision", "recall", "f1", "map50", "map50_95")},
            "evaluator": mine, "val_map50_95": (u.get("val_at_best") or {}).get("map50_95"),
        }
        result["validation"][key] = {
            "ultralytics": {k: ut[k] for k in ("map50", "map50_95", "precision", "recall", "f1")},
            "ours": {k: mine[k] for k in ("map50", "map50_95", "precision", "recall", "f1")},
            "diff": {k: mine[k] - ut[k] for k in ("map50", "map50_95", "precision", "recall", "f1")},
        }
        print(f"[single] {key}: ultralytics mAP50={ut['map50']*100:.2f} mAP50-95={ut['map50_95']*100:.2f} "
              f"| ours mAP50={mine['map50']*100:.2f} mAP50-95={mine['map50_95']*100:.2f}", flush=True)

    # 2) WBF 模型融合（支持多组 ensemble 配置）
    ensembles_cfg = cfg.get("ensembles") or ([cfg["ensemble"]] if cfg.get("ensemble") else [])
    result["ensembles"] = []
    for ec in ensembles_cfg:
        keys = ec["models"]
        # 模型权重：用各自验证集 mAP50-95（不看测试集）
        val_scores = []
        for k in keys:
            v = result["single"][k].get("val_map50_95")
            if v is None:
                v = result["single"][k]["ultralytics"]["map50_95"]
            val_scores.append(float(v))
        if ec.get("weights", "auto") == "auto":
            w = [v / sum(val_scores) for v in val_scores]
        else:
            w = list(ec["weights"]); ssum = sum(w); w = [x / ssum for x in w]
        per = [single_preds[k] for k in keys]
        t0 = time.perf_counter()
        fused = wbf_fuse(per, w, iou_thr=float(ec.get("iou_thr", 0.55)))
        fuse_sec = time.perf_counter() - t0
        (PRED / f"{ec['tag']}_preds.json").write_text(json.dumps(fused, ensure_ascii=False), encoding="utf-8")
        mine = evaluate_records(fused, gts)
        rows, stats = error_taxonomy(fused, gts, conf_thr=0.25)
        models_obj = [YOLO(cfg["single_models"][k]["weights"]) for k in keys]
        imgszs = [int(cfg["single_models"][k]["imgsz"]) for k in keys]
        torch.cuda.empty_cache()
        fps = measure_fps_ensemble(models_obj, imgszs, [str(f) for f in files], w)
        entry = {
            "tag": ec["tag"], "display": ec.get("display", ec["tag"]), "models": keys,
            "model_weights": dict(zip(keys, w)), "iou_thr": ec.get("iou_thr", 0.55),
            "evaluator": mine, "fps_batch1": fps,
            "wbf_total_seconds_on_full_test": fuse_sec,
            "val_map50_95_used": dict(zip(keys, val_scores)), "error_stats": stats,
            "note": ec.get("note", ""),
        }
        result["ensembles"].append(entry)
        print(f"[ensemble] {ec['tag']}: mAP50={mine['map50']*100:.2f} mAP50-95={mine['map50_95']*100:.2f} "
              f"FPS={fps:.1f} weights={ {k: round(x, 3) for k, x in zip(keys, w)} }", flush=True)

    # 3) TTA 推理（Ultralytics val(augment=True) 直接给统一口径指标）
    tc = cfg.get("tta")
    if tc:
        model = YOLO(tc["weights"])
        last = YOLO(tc["weights"])
        m_tta = last.val(data=cfg["data"]["yaml"], split="test", imgsz=int(tc["imgsz"]), device=0,
                         conf=ev["conf"], iou=ev["iou_nms"], augment=True, plots=False,
                         project=tc.get("project", r"D:/Downloads/ml_m5_data/runs"),
                         name=tc["tag"], exist_ok=True, verbose=False)
        tta_metrics = metrics_dict(m_tta, "test_clean_tta")
        try:
            fps_tta = measure_fps_one(model, [str(f) for f in files], int(tc["imgsz"]), augment=True)
        except Exception as e:  # pragma: no cover
            fps_tta = None
            tta_metrics["fps_error"] = str(e)
        result["tta"] = {
            "tag": tc["tag"], "weights": tc["weights"], "imgsz": int(tc["imgsz"]),
            "augment": True, "metrics": tta_metrics, "fps_batch1": fps_tta,
            "note": "Ultralytics val(augment=True) TTA（多尺度+翻转）直接按统一口径评估；FPS 为 predict(augment=True) 实测。",
        }
        print(f"[tta] {tc['tag']}: mAP50={tta_metrics['map50']*100:.2f} mAP50-95={tta_metrics['map50_95']*100:.2f} "
              f"FPS={fps_tta}", flush=True)

    # 4) 推理分辨率扫描（推理期优化：不重新训练，仅改变输入分辨率）
    mr = cfg.get("multires")
    if mr:
        entries = {}
        for sz in mr["sizes"]:
            model = YOLO(mr["weights"])
            m_sz = model.val(data=cfg["data"]["yaml"], split="test", imgsz=int(sz), device=0,
                             conf=ev["conf"], iou=ev["iou_nms"], plots=False,
                             project=mr.get("project", r"D:/Downloads/ml_m5_data/runs"),
                             name=f"{mr['tag']}_img{sz}", exist_ok=True, verbose=False)
            md = metrics_dict(m_sz, f"test_clean@{sz}")
            torch.cuda.empty_cache()
            fps_sz = measure_fps_one(YOLO(mr["weights"]), [str(f) for f in files], int(sz))
            entries[str(sz)] = {"metrics": md, "fps_batch1": fps_sz}
            print(f"[multires] {mr['tag']} imgsz={sz}: mAP50={md['map50']*100:.2f} "
                  f"mAP50-95={md['map50_95']*100:.2f} FPS={fps_sz:.1f}", flush=True)
        result["multires"] = {"tag": mr["tag"], "weights": mr["weights"], "entries": entries,
                              "note": "同一 best.pt 仅改变推理 imgsz，不重新训练；其余评估口径不变。"}

    (OUT / "inference_metrics.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "evaluator_validation.json").write_text(
        json.dumps(result["validation"], ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved:", OUT / "inference_metrics.json")


if __name__ == "__main__":
    from multiprocessing import freeze_support
    freeze_support()
    main()
