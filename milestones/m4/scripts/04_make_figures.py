# -*- coding: utf-8 -*-
"""
M4 对比实验图表生成
===================
输入：outputs/comparison_table.csv、outputs/per_class_table.csv、outputs/summary.json
      D:/Downloads/ml_m4_data/runs/<exp_key>/results.csv（新训练）
      D:/Downloads/ml_m3_data/runs/<name>/results.csv（M3 初始配置复用）
输出：figures/fig4-1_tradeoff.png        参数量—mAP50-95—FPS 权衡（全部实验）
      figures/fig4-2_val_curves.png      验证集 mAP50-95 调参曲线（3 模型×初始/调参）
      figures/fig4-3_per_class.png       分类别 AP50-95 对比（初始 vs 调参后最优）
      figures/fig5-1_metrics_bar.png     调参后各模型与基线评估指标对比柱状图
      figures/fig5-2_tuning_change.png   各模型调参前后指标变化图
运行：python scripts/04_make_figures.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["savefig.dpi"] = 300
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
ART = ROOT / "outputs"
FIG.mkdir(parents=True, exist_ok=True)

C_BASE = "#8C8C8C"
C_C1 = "#3B6EA8"
C_C2 = "#D18B47"
C_C3 = "#5C8F63"
C_C1_L = "#9DC3E6"
C_C2_L = "#F4C27A"
C_C3_L = "#A9C9A4"
CN = ["蟑螂", "小鼠", "大鼠"]


def load():
    df = pd.read_csv(ART / "comparison_table.csv")
    pc = pd.read_csv(ART / "per_class_table.csv")
    summary = json.loads((ART / "summary.json").read_text(encoding="utf-8"))
    return df, pc, summary


def fig_tradeoff(df, summary):
    """图4-1：全部实验的参数量—mAP50-95—FPS 权衡（气泡大小=FPS）。"""
    fig, ax = plt.subplots(figsize=(8.8, 5.2))
    model_color = {"YOLOv10n": C_BASE, "YOLOv10s": C_C1, "YOLOv8s": C_C2, "RT-DETR-L": C_C3}
    dx = {"B0-M2": 0.93, "B0-20": 1.07, "C1-init": 0.93, "C1-T2": 1.08, "C1-T1": 1.0,
          "C2-T1": 1.06, "C2-T2": 0.94, "C2-init": 1.0, "C3-T1": 1.0, "C3-init": 1.0}
    off = {"B0-M2": (2, 16), "B0-20": (-6, -22), "C1-T1": (23, 10), "C1-init": (-24, 10),
           "C1-T2": (10, -18), "C2-T2": (-4, 13), "C2-T1": (36, 2), "C2-init": (38, -14),
           "C3-T1": (-8, 13), "C3-init": (8, -17)}
    for _, r in df.iterrows():
        col = model_color[r["model"]]
        if r["group"] == "初始":
            edge, fc, alpha = col, "white", 1.0
        elif r["group"] == "调参":
            edge, fc, alpha = col, col, 0.85
        else:
            edge, fc, alpha = col, col, 0.45
        size = max(30, r["fps_640"] * 4.2)
        xj = r["params_M"] * dx.get(r["tag"], 1.0)
        ax.scatter(xj, r["map50_95"] * 100, s=size, c=[fc], edgecolors=[edge],
                   linewidths=1.8, alpha=alpha, zorder=3)
        ox, oy = off.get(r["tag"], (0, 10))
        ax.annotate(r["tag"], (xj, r["map50_95"] * 100), xytext=(ox, oy),
                    textcoords="offset points", ha="center", fontsize=7.8, color="#222222")
    ax.set_xlabel("参数量 / M（对数刻度）")
    ax.set_ylabel("mAP@0.5:0.95 / %")
    ax.set_xscale("log")
    ax.set_xticks([2.74, 8.07, 11.14, 32.81])
    ax.set_xticklabels(["2.74", "8.07", "11.14", "32.81"])
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xlim(2.1, 48)
    ys = df["map50_95"] * 100
    ax.set_ylim(max(0, ys.min() - 4.5), ys.max() + 5.5)
    ax.grid(True, ls=":", lw=0.5, alpha=0.6)
    handles = [plt.Line2D([], [], marker="o", ls="", color=C_BASE, label="YOLOv10n"),
               plt.Line2D([], [], marker="o", ls="", color=C_C1, label="YOLOv10s"),
               plt.Line2D([], [], marker="o", ls="", color=C_C2, label="YOLOv8s"),
               plt.Line2D([], [], marker="o", ls="", color=C_C3, label="RT-DETR-L"),
               plt.Line2D([], [], marker="o", ls="", markerfacecolor="white", markeredgecolor="#555555",
                          label="空心=初始/复用，实心=调参，半透明=基线")]
    ax.legend(handles=handles, frameon=False, fontsize=7.4, loc="lower left", labelspacing=0.35)
    fig.tight_layout()
    fig.savefig(FIG / "fig4-1_tradeoff.png", bbox_inches="tight")
    plt.close(fig)


def read_curve(best_weights: str):
    """从 best.pt 反推 run 目录并读取 results.csv；返回 (epoch, mAP50, mAP50-95, best_ep)。"""
    rcsv = Path(best_weights).parent.parent / "results.csv"
    if not rcsv.exists():
        return None
    d = pd.read_csv(rcsv)
    d.columns = [c.strip() for c in d.columns]
    ep = d["epoch"].to_numpy()
    m50 = d["metrics/mAP50(B)"].to_numpy() * 100
    m95 = d["metrics/mAP50-95(B)"].to_numpy() * 100
    best_ep = int(d.loc[d["metrics/mAP50-95(B)"].idxmax(), "epoch"])
    return ep, m50, m95, best_ep


def fig_val_curves(df):
    """图4-2：三个模型初始 vs 调参的验证集 mAP50-95 曲线（每条曲线标出 best epoch）。"""
    fig, axes = plt.subplots(1, 3, figsize=(13.4, 4.0), sharey=False)
    models = [("YOLOv10s", C_C1, [("C1-init", C_C1_L, "--"), ("C1-T1", C_C1, "-"), ("C1-T2", "#1F3864", "-.")]),
              ("YOLOv8s", C_C2, [("C2-init", C_C2_L, "--"), ("C2-T1", C_C2, "-"), ("C2-T2", "#8A4B08", "-.")]),
              ("RT-DETR-L", C_C3, [("C3-init", C_C3_L, "--"), ("C3-T1", C_C3, "-")])]
    for ax, (model, col, variants) in zip(axes, models):
        for tag, c, ls in variants:
            row = df[(df["tag"] == tag) & (df["model"] == model)]
            if not len(row):
                continue
            cur = read_curve(row.iloc[0]["best_weights"])
            if cur is None:
                continue
            ep, m50, m95, best_ep = cur
            ax.plot(ep, m95, ls, color=c, lw=1.7, label=f"{tag}（best ep={best_ep}, {m95.max():.1f}）")
            ax.scatter([best_ep], [m95[best_ep - 1]], s=26, color=c, zorder=4)
        ax.set_title(model, fontsize=10)
        ax.set_xlabel("epoch")
        ax.set_ylabel("验证集 mAP@0.5:0.95 / %")
        ax.legend(frameon=False, fontsize=7.4, loc="lower right")
        ax.grid(True, ls=":", lw=0.45, alpha=0.6)
        ax.set_ylim(bottom=max(0, ax.get_ylim()[0] - 1))
    fig.tight_layout()
    fig.savefig(FIG / "fig4-2_val_curves.png", bbox_inches="tight")
    plt.close(fig)


def fig_per_class(df, pc, summary):
    """图4-3：初始 vs 调参后最优 的分类别 AP50-95（+ AP50 标注）。"""
    picks = []
    picks.append(("B0-M2", summary["baseline_m2"], C_BASE))
    for model, col in (("YOLOv10s", C_C1), ("YOLOv8s", C_C2), ("RT-DETR-L", C_C3)):
        init = summary["init_per_model"][model]
        best = summary["best_per_model"][model]
        picks.append((init["tag"], init, col))
        picks.append((best["tag"], best, col))
    tags = [p[0] for p in picks]
    x = np.arange(len(picks))
    width = 0.26
    fig, ax = plt.subplots(figsize=(11.6, 4.2))
    for i, cn in enumerate(CN):
        vals = []
        for tag, row, col in picks:
            r = pc[pc["tag"] == tag].iloc[0]
            vals.append(r[f"{cn}_ap50_95"] * 100)
        ax.bar(x + (i - 1) * width, vals, width=width, label=cn,
               color=["#3B6EA8", "#D18B47", "#5C8F63"][i], alpha=0.82)
        for xi, v in zip(x + (i - 1) * width, vals):
            ax.text(xi, v + 0.8, f"{v:.1f}", ha="center", fontsize=6.6)
    ax.set_xticks(x)
    ax.set_xticklabels(tags, fontsize=8.4)
    ax.set_ylabel("AP@0.5:0.95 / %")
    ax.set_ylim(0, 92)
    ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.1), fontsize=8)
    ax.grid(True, axis="y", ls=":", lw=0.45, alpha=0.6)
    fig.tight_layout()
    fig.savefig(FIG / "fig4-3_per_class.png", bbox_inches="tight")
    plt.close(fig)


def fig_metrics_bar(summary):
    """图5-1：M2 基线 + 同预算对照 + 三模型调参后最优 的 P/R/F1/mAP50/mAP50-95 分组柱状图。"""
    items = [("B0-M2", summary["baseline_m2"], C_BASE)]
    if summary.get("b0_same_budget"):
        items.append(("B0-20", summary["b0_same_budget"], "#B0B0B0"))
    for model, col in (("YOLOv10s", C_C1), ("YOLOv8s", C_C2), ("RT-DETR-L", C_C3)):
        b = summary["best_per_model"][model]
        items.append((b["tag"], b, col))
    metrics = [("precision", "Precision"), ("recall", "Recall"), ("f1", "F1"),
               ("map50", "mAP@0.5"), ("map50_95", "mAP@0.5:0.95")]
    x = np.arange(len(items))
    n = len(metrics)
    width = 0.8 / n
    fig, ax = plt.subplots(figsize=(11.2, 4.4))
    shades = ["#8FAADC", "#2F5597", "#F4B183", "#C55A11", "#A9D18E"]
    for j, (mk, label) in enumerate(metrics):
        vals = [it[1][mk] * 100 for it in items]
        ax.bar(x + (j - (n - 1) / 2) * width, vals, width=width, label=label, color=shades[j], alpha=0.92)
        for xi, v in zip(x + (j - (n - 1) / 2) * width, vals):
            ax.text(xi, v + 0.5, f"{v:.1f}", ha="center", va="bottom", fontsize=5.9, rotation=90)
    ax.set_xticks(x)
    ax.set_xticklabels([it[0] for it in items], fontsize=8.8)
    ax.set_ylabel("指标值 / %")
    ax.set_ylim(22, 108)
    ax.axhline(summary["baseline_m2"]["map50_95"] * 100, color="#8A3B3B", ls=":", lw=1.0)
    ax.text(len(items) - 0.45, summary["baseline_m2"]["map50_95"] * 100 + 0.6,
            "M2 基线 mAP50-95", color="#8A3B3B", fontsize=7.2, ha="right")
    ax.legend(frameon=False, ncol=5, loc="upper center", bbox_to_anchor=(0.5, 1.10), fontsize=8)
    ax.grid(True, axis="y", ls=":", lw=0.45, alpha=0.6)
    fig.tight_layout()
    fig.savefig(FIG / "fig5-1_metrics_bar.png", bbox_inches="tight")
    plt.close(fig)


def fig_tuning_change(df, summary):
    """图5-2：每个模型调参前后 mAP50-95 变化（斜率/哑铃图），右侧标 Δ。"""
    fig, axes = plt.subplots(1, 3, figsize=(12.6, 4.0))
    model_variants = {
        "YOLOv10s": (C_C1, ["C1-init", "C1-T1", "C1-T2"]),
        "YOLOv8s": (C_C2, ["C2-init", "C2-T1", "C2-T2"]),
        "RT-DETR-L": (C_C3, ["C3-init", "C3-T1"]),
    }
    for ax, (model, (col, tags)) in zip(axes, model_variants.items()):
        rows = [df[df["tag"] == t].iloc[0] for t in tags if len(df[df["tag"] == t])]
        if not rows:
            continue
        xs = np.arange(len(rows))
        base = rows[0]["map50_95"] * 100
        for i, r in enumerate(rows):
            v = r["map50_95"] * 100
            ax.plot([i, i], [min(base, v), max(base, v)], color=col, lw=2.2, alpha=0.45, zorder=1)
            ax.scatter(i, v, s=70, color=col if i else "white", edgecolors=col, linewidths=1.8, zorder=3)
            delta = v - base
            ax.annotate(f"{v:.2f}" + ("" if i == 0 else f"\n({delta:+.2f} pp)"),
                        (i, v), xytext=(0, 10 if delta >= 0 else -24), textcoords="offset points",
                        ha="center", fontsize=7.6, color="#222222")
        ax.plot(xs, [r["map50_95"] * 100 for r in rows], color=col, lw=1.0, ls=":", alpha=0.8, zorder=2)
        ax.set_xticks(xs)
        ax.set_xticklabels([r["tag"] for r in rows], fontsize=8.4)
        ax.set_title(model, fontsize=10)
        ax.set_ylabel("mAP@0.5:0.95 / %")
        vals = [r["map50_95"] * 100 for r in rows]
        pad = max(1.0, (max(vals) - min(vals)) * 0.45)
        ax.set_ylim(min(vals) - pad, max(vals) + pad)
        ax.grid(True, axis="y", ls=":", lw=0.45, alpha=0.6)
    fig.tight_layout()
    fig.savefig(FIG / "fig5-2_tuning_change.png", bbox_inches="tight")
    plt.close(fig)


def main():
    df, pc, summary = load()
    fig_tradeoff(df, summary)
    fig_val_curves(df)
    fig_per_class(df, pc, summary)
    fig_metrics_bar(summary)
    fig_tuning_change(df, summary)
    print("figures written to", FIG)
    for p in sorted(FIG.glob("*.png")):
        print(" -", p.name)


if __name__ == "__main__":
    main()
