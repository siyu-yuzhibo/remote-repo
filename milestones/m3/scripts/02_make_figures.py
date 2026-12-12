# -*- coding: utf-8 -*-
"""
生成 M3 第4章图：
图4-1 三种候选模型训练/验证损失曲线
图4-2 三种候选模型 mAP 随 epoch 变化
图4-3 参数量—精度—速度权衡
输入：runs/<name>/results.csv、outputs/*_metrics.json、M2 baseline_metrics.json
输出：figures/*.png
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
RUNS = Path(r"D:/Downloads/ml_m3_data/runs")
OUT = Path(r"D:/Downloads/ml_m3_data/outputs")
FIG = ROOT / "figures"
FIG.mkdir(parents=True, exist_ok=True)
MODELS = [
    ("c1_yolov10s", "YOLOv10s", "#3B6EA8"),
    ("c2_yolov8s", "YOLOv8s", "#D18B47"),
    ("c3_rtdetr_l", "RT-DETR-L", "#5C8F63"),
]


def load_results(name):
    p = RUNS / name / "results.csv"
    df = pd.read_csv(p)
    df.columns = [c.strip() for c in df.columns]
    return df


def loss_cols(df):
    cols = [c for c in df.columns if c.startswith("train/") and "loss" in c]
    order = ["box", "cls", "dfl", "giou", "l1"]
    return sorted(cols, key=lambda c: next((i for i, k in enumerate(order) if k in c), 99))


def fig_loss():
    """2×2：三个模型的损失（对数轴）+ 归一化总训练损失。"""
    fig, axes = plt.subplots(2, 2, figsize=(9.2, 6.8))
    axes = axes.ravel()
    palette = ["#3B6EA8", "#D18B47", "#5C8F63", "#8A3B3B"]
    for idx, (key, label, color) in enumerate(MODELS):
        ax = axes[idx]
        df = load_results(key)
        cols = loss_cols(df)
        for i, c in enumerate(cols):
            ax.plot(df["epoch"], df[c], color=palette[i % 4], lw=1.4,
                    label=c.replace("train/", "").replace("_loss", ""))
            vc = c.replace("train/", "val/")
            if vc in df.columns:
                ax.plot(df["epoch"], df[vc], color=palette[i % 4], lw=0.9,
                        ls="--", alpha=0.55)
        ax.set_yscale("log")
        ax.set_xlabel("epoch")
        ax.set_ylabel("损失（对数）")
        ax.set_title(f"({'abc'[idx]}) {label}", loc="left", fontsize=9.5)
        ax.legend(frameon=False, ncol=2, fontsize=6.8)
    # (d) 总训练损失按第1个epoch归一化，比较收敛速度
    ax = axes[3]
    for key, label, color in MODELS:
        df = load_results(key)
        cols = loss_cols(df)
        total = df[cols].sum(axis=1)
        ax.plot(df["epoch"], total / total.iloc[0], color=color, lw=1.6, label=label)
    ax.set_xlabel("epoch")
    ax.set_ylabel("归一化总损失")
    ax.set_ylim(0, 1.05)
    ax.set_title("(d) 归一化总训练损失", loc="left", fontsize=9.5)
    ax.legend(frameon=False, fontsize=7.5)
    fig.tight_layout()
    fig.savefig(FIG / "fig4-1_loss_curves.png", bbox_inches="tight")
    plt.close(fig)


def fig_metrics():
    fig, axes = plt.subplots(1, 2, figsize=(10.8, 4.0))
    for key, label, color in MODELS:
        df = load_results(key)
        axes[0].plot(df["epoch"], df["metrics/mAP50(B)"], color=color, lw=1.7, label=label)
        axes[1].plot(df["epoch"], df["metrics/mAP50-95(B)"], color=color, lw=1.7, label=label)
        bi = int(df["metrics/mAP50-95(B)"].idxmax())
        axes[1].scatter([df.loc[bi, "epoch"]], [df.loc[bi, "metrics/mAP50-95(B)"]],
                        color=color, s=18, zorder=5)
    for ax, title in zip(axes, ["(a) mAP@0.5", "(b) mAP@0.5:0.95"]):
        ax.set_xlabel("epoch")
        ax.set_ylabel("mAP")
        ax.set_ylim(0, 1.02)
        ax.set_title(title, loc="left", fontsize=10)
        ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "fig4-2_metric_curves.png", bbox_inches="tight")
    plt.close(fig)


def fig_tradeoff():
    base = json.loads(Path(r"D:/Downloads/ml_m2_data/outputs/baseline_metrics.json")
                      .read_text(encoding="utf-8"))
    pts = [("YOLOv10n\n(M2 baseline)", base["params_million"] * 1e6,
            base["test_clean"]["map50_95"] * 100, base["fps_batch1"], "#7F7F7F")]
    for key, label, color in MODELS:
        d = json.loads((OUT / f"{key}_metrics.json").read_text(encoding="utf-8"))
        pts.append((label, d["params_million"] * 1e6,
                    d["test_clean"]["map50_95"] * 100, d["fps_batch1"], color))
    fig, ax = plt.subplots(figsize=(7.6, 4.9))
    offsets = {"YOLOv10n\n(M2 baseline)": (-20, 20), "YOLOv10s": (-20, 20),
               "YOLOv8s": (8, 12), "RT-DETR-L": (8, 4)}
    for label, params, ap, fps, color in pts:
        ax.scatter(params / 1e6, ap, s=max(40, fps * 2.2), color=color, alpha=0.8,
                   edgecolor="white", linewidth=0.8)
        ax.annotate(label, (params / 1e6, ap), textcoords="offset points",
                    xytext=offsets.get(label, (6, 7)), fontsize=7.8)
    ax.axhline(base["test_clean"]["map50_95"] * 100, color="#7F7F7F", ls="--", lw=0.8, alpha=0.5)
    ax.set_xlabel("参数量 / M")
    ax.set_ylabel("去重测试集 mAP@0.5:0.95 / %")
    ax.set_xlim(0, 38)
    ax.set_ylim(22, 80)
    fig.tight_layout()
    fig.savefig(FIG / "fig4-3_tradeoff.png", bbox_inches="tight")
    plt.close(fig)


def main():
    fig_loss()
    fig_metrics()
    fig_tradeoff()
    print("figures written", FIG)


if __name__ == "__main__":
    main()
