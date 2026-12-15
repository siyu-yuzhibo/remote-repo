# -*- coding: utf-8 -*-
"""
M5 优化前后结果汇总
===================
输入
----
D:/Downloads/ml_m5_data/outputs/<exp_key>_metrics.json   训练期优化配置（01_run_optimization.py）
D:/Downloads/ml_m5_data/outputs/fps_remeasure_m5.json    统一复测 FPS（01b_measure_fps_m5.py，可选）
D:/Downloads/ml_m5_data/outputs/inference_metrics.json   推理期优化（多分辨率 / TTA / WBF）
D:/Downloads/机器学习/M4-对比实验（第14周）/outputs/summary.json   M4 参考结果（M2 基线、M4 各配置）
输出
----
outputs/optimization_table.csv   优化前后统一对比表（配置摘要、指标、耗时、FPS、Δvs M4 参考/Δvs M2 基线）
outputs/summary_m5.json          供绘图与报告读取的结构化汇总
运行
----
python scripts/05_summarize.py
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
CFG_OPT = ROOT / "configs" / "m5_optimization.yaml"
M5_OUT = Path(r"D:/Downloads/ml_m5_data/outputs")
M4_ART = Path(r"D:/Downloads/机器学习/M4-对比实验（第14周）/outputs")
ART = ROOT / "outputs"
ART.mkdir(parents=True, exist_ok=True)


def load_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def main() -> None:
    m4 = load_json(M4_ART / "summary.json")
    inf = load_json(M5_OUT / "inference_metrics.json")
    # 说明：01b 复测显示同一权重 FPS 跨时段波动极大（C2-T1 在 37—93 FPS 间变化，受笔记本 GPU 频率/热状态影响），
    # 因此不统一用复测值覆盖；训练期配置用各自评估阶段实测 FPS（fps_batch1），推理期方案用同一 02 会话内实测 FPS，
    # 报告中对 FPS 只作量级与非严格比较，并显式说明测量时段差异。
    fps_re = {}
    exps = yaml.safe_load(CFG_OPT.read_text(encoding="utf-8"))["experiments"]

    rows = []
    # M4 上下文行：M2 基线 + M4 调参后各模型最优（仅用于对比展示）
    m2r = m4["baseline_m2"]
    rows.append({
        "tag": "B0-M2", "kind": "M2基线", "model": m2r["model"],
        "config": f"{m2r['epochs']}ep/b{m2r['batch']}/{m2r['imgsz']}/{m2r['optimizer']}/{m2r['lr0']}",
        "parent": "—", "change": "M2 原始基线（60 epoch）", "epochs": m2r["epochs"], "batch": m2r["batch"],
        "imgsz": m2r["imgsz"], "optimizer": m2r["optimizer"], "lr0": m2r["lr0"], "cos_lr": False,
        "params_M": m2r["params_M"], "train_min": m2r["train_min"], "best_epoch": m2r["best_epoch"],
        "precision": m2r["precision"], "recall": m2r["recall"], "f1": m2r["f1"],
        "map50": m2r["map50"], "map50_95": m2r["map50_95"], "fps_640": m2r["fps_640"],
        "h_note": "M2/M3/M4 基线，同一测试集与指标口径",
    })
    for model in ("YOLOv10s", "YOLOv8s", "RT-DETR-L"):
        r = m4["best_per_model"][model]
        rows.append({
            "tag": f"{r['tag']}（M4最优）", "kind": "M4参考", "model": r["model"],
            "config": f"{r['epochs']}ep/b{r['batch']}/{r['imgsz']}/{r['optimizer']}/{r['lr0']}" + ("/cos" if r["cos_lr"] else ""),
            "parent": "—", "change": r["change"], "epochs": r["epochs"], "batch": r["batch"],
            "imgsz": r["imgsz"], "optimizer": r["optimizer"], "lr0": r["lr0"], "cos_lr": bool(r["cos_lr"]),
            "params_M": r["params_M"], "train_min": r["train_min"], "best_epoch": r["best_epoch"],
            "precision": r["precision"], "recall": r["recall"], "f1": r["f1"],
            "map50": r["map50"], "map50_95": r["map50_95"], "fps_640": r["fps_640"],
            "h_note": f"M4 调参后最优（{r['exp_key']}）",
        })

    # 训练期优化配置（M5 新训练 + 参考复用）
    train_rows = []
    for key, exp in exps.items():
        mp = M5_OUT / f"{key}_metrics.json"
        if not mp.exists():
            print(f"[warn] missing {key}")
            continue
        d = json.loads(mp.read_text(encoding="utf-8"))
        c = d["config"]; t = d["test_clean"]
        fps = float(fps_re[key]["fps_640"]) if key in fps_re else float(d["fps_batch1"])
        train_rows.append({
            "tag": c.get("tag", exp["tag"]), "exp_key": key,
            "kind": "训练优化" if exp["group"] == "优化" else "M4参考", "model": c.get("display", exp["display"]),
            "config": f"{c['epochs']}ep/b{c['batch']}/{c['imgsz']}/{c['optimizer']}/{c['lr0']}" + ("/cos" if c.get("cos_lr") else ""),
            "parent": exp["parent"], "change": exp["change"], "epochs": c["epochs"], "batch": c["batch"],
            "imgsz": c["imgsz"], "optimizer": c["optimizer"], "lr0": c["lr0"], "cos_lr": bool(c.get("cos_lr")),
            "params_M": round(d["params_million"], 3), "train_min": round(d["train_minutes"], 2),
            "best_epoch": d["best_epoch"], "precision": round(t["precision"], 4), "recall": round(t["recall"], 4),
            "f1": round(t["f1"], 4), "map50": round(t["map50"], 4), "map50_95": round(t["map50_95"], 4),
            "fps_640": round(fps, 1), "per_class": t["per_class"],
            "h_note": d.get("provenance", {}).get("type", ""),
        })
    # 只保留 M4 最佳参考在 train_rows 中的那一行用于与 M4 行去重：若 tag+model 与已有行一致则替换/跳过
    ref_key = None
    for key, exp in exps.items():
        if exp["group"] == "参考":
            ref_key = key
    ref_tag = exps[ref_key]["tag"] if ref_key else None
    for tr in train_rows:
        if tr["tag"] == ref_tag:
            # 参考复用行：用 M5 统一复测 FPS 覆盖 M4 参考行中的 FPS
            for r in rows:
                if r["kind"] == "M4参考" and r["tag"].startswith(tr["tag"]):
                    r["fps_640"] = tr["fps_640"]
                    r["map50_640cross"] = tr["map50"]
        else:
            rows.append(tr)

    # 推理期优化
    if inf:
        single = inf.get("single", {})
        # 多分辨率扫描
        mr = inf.get("multires")
        if mr:
            base_ref = inf["single"][ref_key] if ref_key in inf.get("single", {}) else None
            for sz, e in mr["entries"].items():
                md = e["metrics"]
                rows.append({
                    "tag": f"{mr['tag']}@{sz}", "kind": "推理优化(高分辨率)" if sz != "640" else "推理优化(参考分辨率)",
                    "model": exps[ref_key]["display"], "config": f"inference imgsz={sz}（权重同 M4 最优）",
                    "parent": ref_tag, "change": f"推理 imgsz 640→{sz}（不重新训练）", "epochs": "—", "batch": 1,
                    "imgsz": int(sz), "optimizer": "—", "lr0": "—", "cos_lr": False,
                    "params_M": base_ref["params_million"] if base_ref else "—", "train_min": "—", "best_epoch": "—",
                    "precision": round(md["precision"], 4), "recall": round(md["recall"], 4), "f1": round(md["f1"], 4),
                    "map50": round(md["map50"], 4), "map50_95": round(md["map50_95"], 4),
                    "fps_640": round(float(e["fps_batch1"]), 1), "per_class": md["per_class"],
                    "h_note": "Ultralytics val，conf=0.001/iou=0.6；FPS 为 batch=1 实测",
                })
        # TTA
        tta = inf.get("tta")
        if tta:
            md = tta["metrics"]
            rows.append({
                "tag": tta["tag"], "kind": "推理优化(TTA)", "model": exps[ref_key]["display"],
                "config": f"TTA(augment=True) imgsz={tta['imgsz']}（权重同 M4 最优）",
                "parent": ref_tag, "change": "推理开启 TTA（多尺度+翻转平均，不重新训练）", "epochs": "—", "batch": 1,
                "imgsz": tta["imgsz"], "optimizer": "—", "lr0": "—", "cos_lr": False,
                "params_M": inf["single"][ref_key]["params_million"] if ref_key in inf.get("single", {}) else "—",
                "train_min": "—", "best_epoch": "—",
                "precision": round(md["precision"], 4), "recall": round(md["recall"], 4), "f1": round(md["f1"], 4),
                "map50": round(md["map50"], 4), "map50_95": round(md["map50_95"], 4),
                "fps_640": round(float(tta["fps_batch1"]), 1) if tta.get("fps_batch1") else "—",
                "per_class": md["per_class"], "h_note": tta.get("note", ""),
            })
        # WBF 融合（可多组）
        for ens in (inf.get("ensembles") or ([inf["ensemble"]] if inf.get("ensemble") else [])):
            md = ens["evaluator"]
            params_sum = sum(single[k]["params_million"] for k in ens["models"]) if all(k in single for k in ens["models"]) else None
            rows.append({
                "tag": ens["tag"], "kind": "模型融合(WBF)", "model": "+".join(single[k]["tag"] for k in ens["models"]),
                "config": f"WBF iou_thr={ens['iou_thr']}；权重：" + "/".join(f"{single[k]['tag']}={v:.3f}" for k, v in ens['model_weights'].items()),
                "parent": "+".join(ens["models"]), "change": ens.get("note", "两模型预测加权框融合（不重新训练）"),
                "epochs": "—", "batch": 1, "imgsz": 640, "optimizer": "—", "lr0": "—", "cos_lr": False,
                "params_M": round(params_sum, 3) if params_sum is not None else "—",
                "train_min": "—", "best_epoch": "—",
                "precision": round(md["precision"], 4), "recall": round(md["recall"], 4), "f1": round(md["f1"], 4),
                "map50": round(md["map50"], 4), "map50_95": round(md["map50_95"], 4),
                "fps_640": round(float(ens["fps_batch1"]), 1), "per_class": md["per_class"],
                "h_note": "自实现 COCO 101 点评估器（已与 Ultralytics 核对）；FPS 含两模型推理与 WBF",
            })

    df = pd.DataFrame(rows)
    # 参考行：M4 最优（对应 ref_tag）
    ref_row = df[(df["kind"] == "M4参考") & (df["tag"].str.startswith(ref_tag or "@@"))]
    if not len(ref_row) and ref_tag:
        ref_row = df[df["tag"] == ref_tag]
    ref = ref_row.iloc[0] if len(ref_row) else df.iloc[0]
    # 去除重复的 M4参考（若 ref 行与同模型 M4最优行重复，保留带（M4最优）的）
    df["d_map50_vs_m4ref_pp"] = (df["map50"].astype(float) - float(ref["map50"])) * 100
    df["d_map50_95_vs_m4ref_pp"] = (df["map50_95"].astype(float) - float(ref["map50_95"])) * 100
    df["d_f1_vs_m4ref_pp"] = (df["f1"].astype(float) - float(ref["f1"])) * 100
    df["d_map50_vs_m2_pp"] = (df["map50"].astype(float) - float(m2r["map50"])) * 100
    df["d_map50_95_vs_m2_pp"] = (df["map50_95"].astype(float) - float(m2r["map50_95"])) * 100
    df.to_csv(ART / "optimization_table.csv", index=False, encoding="utf-8-sig")
    # 重新取参考行（含刚计算的 Δ 列）
    ref = df[(df["kind"] == "M4参考") & (df["tag"].astype(str).str.startswith(ref_tag or "@@"))].iloc[0]

    opt = df[df["kind"].isin(["训练优化", "推理优化(高分辨率)", "推理优化(TTA)", "模型融合(WBF)"])].copy()
    best_opt = opt.sort_values("map50_95", ascending=False).iloc[0].to_dict() if len(opt) else None
    worst_opt = opt.sort_values("map50_95").iloc[0].to_dict() if len(opt) else None
    summary = {
        "ref_tag": ref_tag, "ref_key": ref_key,
        "m2": m2r, "ref": ref.to_dict(),
        "rows": df.to_dict(orient="records"),
        "best_opt": best_opt, "worst_opt": worst_opt,
        "training_opt": df[df["kind"] == "训练优化"].to_dict(orient="records"),
        "inference_opt": df[df["kind"].isin(["推理优化(高分辨率)", "推理优化(TTA)", "模型融合(WBF)"])].to_dict(orient="records"),
        "validation": inf.get("validation") if inf else None,
        "inference_metrics": inf,
    }
    (ART / "summary_m5.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    pd.set_option("display.width", 260)
    print(df[["tag", "kind", "model", "epochs", "batch", "imgsz", "params_M", "train_min", "map50", "map50_95",
              "f1", "fps_640", "d_map50_95_vs_m4ref_pp", "d_map50_95_vs_m2_pp"]].to_string(index=False))
    print("\nref:", ref["tag"], "| best_opt:", best_opt["tag"] if best_opt else None,
          "| worst_opt:", worst_opt["tag"] if worst_opt else None)


if __name__ == "__main__":
    main()
