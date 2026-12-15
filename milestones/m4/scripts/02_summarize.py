# -*- coding: utf-8 -*-
"""
M4 对比实验汇总表生成
=====================
输入：D:/Downloads/ml_m4_data/outputs/<exp_key>_metrics.json（由 01_run_experiment.py 落盘）
输出：outputs/comparison_table.csv   全部实验的配置摘要 + 指标 + 运行时间 + 与基线/父配置对比
      outputs/per_class_table.csv    分类别 AP（去重测试集）
      outputs/summary.json           供绘图与报告脚本读取的结构化汇总
运行：python scripts/02_summarize.py
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
CFG = ROOT / "configs" / "m4_experiments.yaml"
OUT = Path(r"D:/Downloads/ml_m4_data/outputs")
ART = ROOT / "outputs"
ART.mkdir(parents=True, exist_ok=True)
KEEP_DIGITS = 4


def load_all():
    exps = yaml.safe_load(CFG.read_text(encoding="utf-8"))["experiments"]
    data = {}
    for key in exps:
        p = OUT / f"{key}_metrics.json"
        if p.exists():
            data[key] = json.loads(p.read_text(encoding="utf-8"))
    return exps, data


def main() -> None:
    exps, data = load_all()
    base_key = "b0_yolov10n_e60_m2"
    base = data[base_key]["test_clean"]
    fps_file = ART / "fps_remeasure.json"
    fps_re = json.loads(fps_file.read_text(encoding="utf-8")) if fps_file.exists() else {}
    rows, per_class_rows = [], []
    for key, exp in exps.items():
        if key not in data:
            print(f"[warn] missing {key}")
            continue
        d = data[key]
        c = d["config"]
        t = d["test_clean"]
        t640 = d.get("test_clean_640", t)
        fps640 = float(fps_re[key]["fps_640"]) if key in fps_re else round(d["fps_batch1"], 1)
        fps_nat = float(fps_re[key]["fps_native"]) if key in fps_re else round(d.get("fps_native", d["fps_batch1"]), 1)
        parent = c.get("parent", "")
        parent_map = data.get(parent, {}).get("test_clean") if parent in data else None
        d_parent_50 = (t["map50"] - parent_map["map50"]) * 100 if parent_map else None
        d_parent_95 = (t["map50_95"] - parent_map["map50_95"]) * 100 if parent_map else None
        rows.append({
            "exp_key": key, "tag": c.get("tag", exp["tag"]), "model": c.get("display", exp["display"]),
            "group": c.get("group", exp["group"]), "parent": parent, "change": c.get("change", exp["change"]),
            "epochs": c["epochs"], "batch": c["batch"], "imgsz": c["imgsz"],
            "optimizer": c["optimizer"], "lr0": c["lr0"], "cos_lr": c.get("cos_lr", False),
            "patience": c.get("patience"), "params_M": round(d["params_million"], 3),
            "train_min": round(d["train_minutes"], 2), "peak_gb": round(d["peak_gpu_gb"], 2),
            "best_epoch": d["best_epoch"], "epochs_ran": d["epochs_ran"],
            "precision": round(t["precision"], KEEP_DIGITS), "recall": round(t["recall"], KEEP_DIGITS),
            "f1": round(t["f1"], KEEP_DIGITS), "map50": round(t["map50"], KEEP_DIGITS),
            "map50_95": round(t["map50_95"], KEEP_DIGITS),
            "fps_640": fps640, "fps_native": fps_nat,
            "fps_640_orig": round(d["fps_batch1"], 1), "fps_remeasured": key in fps_re,
            "map50_640cross": round(t640["map50"], KEEP_DIGITS),
            "map50_95_640cross": round(t640["map50_95"], KEEP_DIGITS),
            "d_map50_vs_parent_pp": None if d_parent_50 is None else round(d_parent_50, 2),
            "d_map50_95_vs_parent_pp": None if d_parent_95 is None else round(d_parent_95, 2),
            "d_map50_vs_m2_pp": round((t["map50"] - base["map50"]) * 100, 2),
            "d_map50_95_vs_m2_pp": round((t["map50_95"] - base["map50_95"]) * 100, 2),
            "d_f1_vs_m2_pp": round((t["f1"] - base["f1"]) * 100, 2),
            "provenance": d.get("provenance", {}).get("type", ""),
            "best_weights": d["best_weights"],
        })
        pc = t["per_class"]
        pc_row = {"exp_key": key, "tag": c.get("tag", exp["tag"]), "model": c.get("display", exp["display"])}
        for cls_name, cn in (("cockroach", "蟑螂"), ("mouse", "小鼠"), ("rat", "大鼠")):
            v = pc.get(cls_name, {})
            pc_row[f"{cn}_ap50"] = round(v.get("ap50", 0.0), 4)
            pc_row[f"{cn}_ap50_95"] = round(v.get("ap50_95", 0.0), 4)
            pc_row[f"{cn}_p"] = round(v.get("precision", 0.0), 4)
            pc_row[f"{cn}_r"] = round(v.get("recall", 0.0), 4)
        per_class_rows.append(pc_row)

    df = pd.DataFrame(rows)
    df.to_csv(ART / "comparison_table.csv", index=False, encoding="utf-8-sig")
    pdf = pd.DataFrame(per_class_rows)
    pdf.to_csv(ART / "per_class_table.csv", index=False, encoding="utf-8-sig")

    # 每个模型调参后最优（组为“调参”，按 mAP50-95 取最高；没有调参则取初始）
    best_per_model = {}
    for model in ("YOLOv10s", "YOLOv8s", "RT-DETR-L"):
        sub = df[(df["model"] == model) & (df["group"].isin(["调参", "初始"]))]
        if len(sub):
            best_per_model[model] = sub.sort_values("map50_95", ascending=False).iloc[0].to_dict()
    init_per_model = {}
    for model in ("YOLOv10s", "YOLOv8s", "RT-DETR-L"):
        sub = df[(df["model"] == model) & (df["group"] == "初始")]
        if len(sub):
            init_per_model[model] = sub.iloc[0].to_dict()
    cand = df[df["group"].isin(["调参", "初始"])]
    summary = {
        "baseline_m2": df[df["exp_key"] == base_key].iloc[0].to_dict(),
        "b0_same_budget": df[df["exp_key"] == "b0_yolov10n_e20"].iloc[0].to_dict()
        if "b0_yolov10n_e20" in set(df["exp_key"]) else None,
        "rows": df.to_dict(orient="records"),
        "per_class": pdf.to_dict(orient="records"),
        "best_per_model": best_per_model,
        "init_per_model": init_per_model,
        "best_overall": cand.sort_values("map50_95", ascending=False).iloc[0].to_dict(),
        "worst_overall": cand.sort_values("map50_95").iloc[0].to_dict(),
        "best_map50": cand.sort_values("map50", ascending=False).iloc[0].to_dict(),
    }
    (ART / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    pd.set_option("display.width", 250)
    print(df[["tag", "model", "group", "epochs", "batch", "imgsz", "lr0", "cos_lr", "best_epoch",
              "map50", "map50_95", "f1", "precision", "recall", "train_min", "fps_640",
              "d_map50_95_vs_parent_pp", "d_map50_95_vs_m2_pp"]].to_string(index=False))
    print("\nbest per model:", {k: (v["tag"], round(v["map50_95"] * 100, 2)) for k, v in best_per_model.items()})
    print("best overall:", summary["best_overall"]["tag"], round(summary["best_overall"]["map50_95"] * 100, 2))
    print("worst overall:", summary["worst_overall"]["tag"], round(summary["worst_overall"]["map50_95"] * 100, 2))


if __name__ == "__main__":
    main()
