# -*- coding: utf-8 -*-
"""
M5 图表生成
===========
图3-1 优化前后评估指标对比柱状图（指标 + FPS 两面板）
图3-2 优化前后 mAP@0.5:0.95 相对变化图（Δpp vs M4 最优）
图3-3 高分辨率推理扫描图（imgsz—mAP—FPS，若存在 multi-res 结果）
图4-1 各模型错误类型构成堆叠柱状图（conf=0.25，匹配 IoU=0.5）
图4-2 分类别 AP@0.5:0.95 对比图
图5-1 优化前后评估指标对比柱状图（报告第5章引用，同图3-1重绘为单面板）
图5-2 失败案例错误构成与类别 AP 图（引用图4-1/4-2的汇总视角）

输入：outputs/summary_m5.json、D:/Downloads/ml_m5_data/outputs/failure_stats.json、
      configs/m5_analysis.yaml（plot_models 顺序）
输出：figures/*.png
运行：python scripts/06_make_figures.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["savefig.dpi"] = 300
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
ART = ROOT / "outputs"
M5_OUT = Path(r"D:/Downloads/ml_m5_data/outputs")
FIG.mkdir(parents=True, exist_ok=True)

ERR_ORDER = ["无近似预测漏检", "类别混淆漏检", "定位偏差", "类别混淆", "重复框", "背景误检", "tp_loose_iou"]
ERR_LABEL = {"无近似预测漏检": "漏检-无近似预测", "类别混淆漏检": "漏检-类别混淆", "定位偏差": "误检-定位偏差",
             "类别混淆": "误检-类别混淆", "重复框": "误检-重复框", "背景误检": "误检-背景",
             "tp_loose_iou": "TP但IoU<0.75"}
ERR_COLOR = {"无近似预测漏检": "#D9A441", "类别混淆漏检": "#8A3B3B", "定位偏差": "#5B8DB8",
             "类别混淆": "#7B5EA7", "重复框": "#9C9C9C", "背景误检": "#B03A2E", "tp_loose_iou": "#A9C9A4"}
CN = ["蟑螂", "小鼠", "大鼠"]
REF_COLOR = "#3B6EA8"


def load():
    s = json.loads((ART / "summary_m5.json").read_text(encoding="utf-8"))
    fs = json.loads((M5_OUT / "failure_stats.json").read_text(encoding="utf-8")) if (M5_OUT / "failure_stats.json").exists() else {}
    ana = yaml.safe_load((ROOT / "configs" / "m5_analysis.yaml").read_text(encoding="utf-8"))
    return s, fs, ana


def chart_rows(s):
    rows = s["rows"]
    picks = []
    for r in rows:
        if r["kind"] == "M2基线":
            picks.append(r)
    picks.append(s["ref"])
    for r in rows:
        if r["kind"] in ("训练优化",):
            picks.append(r)
    for r in rows:
        if r["kind"] == "推理优化(高分辨率)":
            picks.append(r)
    for r in rows:
        if r["kind"] in ("推理优化(TTA)", "模型融合(WBF)"):
            picks.append(r)
    # 去重（按 tag）
    seen, out = set(), []
    for r in picks:
        if r["tag"] not in seen:
            seen.add(r["tag"]); out.append(r)
    return out


def short_tag(t: str) -> str:
    return (t.replace("（M4最优）", "\n(M4最优)").replace("（", "\n（"))


def fig_metrics_bar(s):
    picks = chart_rows(s)
    tags = [short_tag(r["tag"]) for r in picks]
    metrics = [("map50_95", "mAP@0.5:0.95"), ("map50", "mAP@0.5"), ("f1", "F1")]
    x = np.arange(len(picks)); n = len(metrics); w = 0.8 / n
    fig, axes = plt.subplots(1, 2, figsize=(13.6, 4.8), gridspec_kw={"width_ratios": [2.4, 1.0]})
    ax = axes[0]
    shades = ["#2F5597", "#8FAADC", "#F4B183"]
    for j, (mk, lab) in enumerate(metrics):
        vals = [float(r[mk]) * 100 for r in picks]
        ax.bar(x + (j - (n - 1) / 2) * w, vals, width=w, label=lab, color=shades[j], alpha=0.94)
        for xi, v in zip(x + (j - (n - 1) / 2) * w, vals):
            ax.text(xi, v + 0.35, f"{v:.1f}", ha="center", va="bottom", fontsize=5.8, rotation=90)
    ax.set_xticks(x); ax.set_xticklabels(tags, fontsize=6.8)
    ax.set_ylim(50, 106)
    ax.set_ylabel("指标值 / %")
    ax.set_title("(a) 优化前后评估指标对比柱状图", loc="left", fontsize=10)
    ax.legend(frameon=False, ncol=3, loc="upper right", fontsize=7.6)
    ax.grid(True, axis="y", ls=":", lw=0.45, alpha=0.6)
    ax2 = axes[1]
    fps = [float(r["fps_640"]) if str(r["fps_640"]) not in ("—", "nan") else np.nan for r in picks]
    ypos = np.arange(len(picks))
    cols = ["#8C8C8C" if r["kind"] == "M2基线" else (REF_COLOR if r["kind"] == "M4参考" else "#5C8F63") for r in picks]
    ax2.barh(ypos, fps, color=cols, alpha=0.88)
    for yi, v in zip(ypos, fps):
        if not np.isnan(v):
            ax2.text(v * 1.03, yi, f"{v:.0f}", va="center", fontsize=6.8)
    ax2.set_yticks(ypos); ax2.set_yticklabels([""] * len(picks))
    ax2.invert_yaxis()
    ax2.set_xlim(0, max(fps) * 1.28)
    ax2.set_xlabel("FPS（batch=1，640 输入）")
    ax2.set_title("(b) 推理速度", loc="left", fontsize=10)
    ax2.grid(True, axis="x", ls=":", lw=0.45, alpha=0.6)
    fig.tight_layout()
    fig.savefig(FIG / "fig3-1_opt_metrics_bar.png", bbox_inches="tight")
    fig.savefig(FIG / "fig5-1_opt_metrics_bar.png", bbox_inches="tight")
    plt.close(fig)


def fig_delta(s):
    rows = [r for r in s["rows"] if r["kind"] in ("训练优化", "推理优化(高分辨率)", "推理优化(TTA)", "模型融合(WBF)")]
    if not rows:
        return
    rows = sorted(rows, key=lambda r: r["d_map50_95_vs_m4ref_pp"])
    tags = [r["tag"] for r in rows]
    d95 = [r["d_map50_95_vs_m4ref_pp"] for r in rows]
    d50 = [r["d_map50_vs_m4ref_pp"] for r in rows]
    y = np.arange(len(rows))
    fig, ax = plt.subplots(figsize=(8.8, 0.55 * len(rows) + 2.4))
    cols = ["#2E7D32" if v >= 0 else "#B03A2E" for v in d95]
    ax.barh(y, d95, color=cols, alpha=0.85, height=0.62, label="ΔmAP@0.5:0.95")
    for yi, v, v50 in zip(y, d95, d50):
        ax.text(v + (0.12 if v >= 0 else -0.12), yi, f"{v:+.2f} pp（mAP50 {v50:+.2f}）",
                va="center", ha="left" if v >= 0 else "right", fontsize=7.4)
    ax.axvline(0, color="#333333", lw=0.9)
    ax.set_yticks(y); ax.set_yticklabels(tags, fontsize=8.2)
    lim = max(1.0, max(abs(min(d95)), abs(max(d95))) * 1.45 + 0.4)
    ax.set_xlim(-lim, lim)
    ax.set_xlabel("相对 M4 最优配置的变化 / 百分点（pp）")
    ax.grid(True, axis="x", ls=":", lw=0.45, alpha=0.6)
    fig.tight_layout()
    fig.savefig(FIG / "fig3-2_opt_delta.png", bbox_inches="tight")
    plt.close(fig)


def fig_multires(s):
    inf = s.get("inference_metrics") or {}
    mr = inf.get("multires")
    if not mr:
        return
    sizes = sorted(int(k) for k in mr["entries"])
    m95 = [mr["entries"][str(z)]["metrics"]["map50_95"] * 100 for z in sizes]
    m50 = [mr["entries"][str(z)]["metrics"]["map50"] * 100 for z in sizes]
    fps = [mr["entries"][str(z)]["fps_batch1"] for z in sizes]
    fig, ax = plt.subplots(figsize=(7.6, 4.3))
    ax.plot(sizes, m95, "o-", color="#3B6EA8", lw=1.8, label="mAP@0.5:0.95")
    ax.plot(sizes, m50, "s--", color="#D18B47", lw=1.4, label="mAP@0.5")
    for z, v in zip(sizes, m95):
        ax.annotate(f"{v:.2f}", (z, v), xytext=(0, 8), textcoords="offset points", ha="center", fontsize=7.6)
    ax.set_xlabel("推理输入分辨率 imgsz")
    ax.set_ylabel("测试集指标 / %")
    ax.set_xticks(sizes)
    ax.grid(True, ls=":", lw=0.45, alpha=0.6)
    ax2 = ax.twinx()
    ax2.plot(sizes, fps, "^-.", color="#5C8F63", lw=1.5, label="FPS")
    ax2.set_ylabel("FPS（batch=1）")
    ax2.spines["top"].set_visible(False)
    lines = ax.get_lines() + ax2.get_lines()
    labels = [l.get_label() for l in lines]
    ax.legend(lines, labels, frameon=False, fontsize=8, loc="lower left")
    fig.tight_layout()
    fig.savefig(FIG / "fig3-3_multires.png", bbox_inches="tight")
    plt.close(fig)


def plot_keys(ana):
    return ana.get("plot_models") or []


def fig_error_stacked(fs, ana):
    keys = [k for k in plot_keys(ana) if k in fs]
    if not keys:
        return
    labels = [ana["models"][k]["tag"] for k in keys]
    fig, ax = plt.subplots(figsize=(10.6, 0.62 * len(keys) + 2.4))
    y = np.arange(len(keys))
    left = np.zeros(len(keys))
    totals = [sum(fs[k]["error_counts"].get(c, 0) for c in ERR_ORDER) for k in keys]
    for c in ERR_ORDER:
        vals = np.array([fs[k]["error_counts"].get(c, 0) for k in keys], dtype=float)
        ax.barh(y, vals, left=left, color=ERR_COLOR[c], label=ERR_LABEL[c], height=0.66,
                edgecolor="white", linewidth=0.4)
        left += vals
    for yi, tot in zip(y, totals):
        ax.text(tot + max(totals) * 0.01, yi, f"{int(tot)}", va="center", fontsize=7.8)
    ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=8.2)
    ax.invert_yaxis()
    ax.set_xlabel("错误/低IoU TP 数量（conf=0.25，匹配 IoU=0.5）")
    ax.set_xlim(0, max(totals) * 1.12)
    ax.legend(frameon=False, fontsize=7.4, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.16))
    ax.grid(True, axis="x", ls=":", lw=0.45, alpha=0.6)
    fig.tight_layout()
    fig.savefig(FIG / "fig4-1_error_types.png", bbox_inches="tight")
    plt.close(fig)


def fig_per_class(fs, ana):
    keys = [k for k in plot_keys(ana) if k in fs]
    if not keys:
        return
    labels = [ana["models"][k]["tag"] for k in keys]
    x = np.arange(len(keys)); w = 0.26
    fig, ax = plt.subplots(figsize=(10.6, 4.2))
    for i, cn in enumerate(CN):
        en = ["cockroach", "mouse", "rat"][i]
        vals = [fs[k]["metrics"]["per_class"][en]["ap50_95"] * 100 for k in keys]
        ax.bar(x + (i - 1) * w, vals, width=w, label=cn, color=["#3B6EA8", "#D18B47", "#5C8F63"][i], alpha=0.84)
        for xi, v in zip(x + (i - 1) * w, vals):
            ax.text(xi, v + 0.8, f"{v:.1f}", ha="center", fontsize=6.5)
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=8.2)
    ax.set_ylabel("AP@0.5:0.95 / %")
    ax.set_ylim(0, 96)
    ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.1), fontsize=8)
    ax.grid(True, axis="y", ls=":", lw=0.45, alpha=0.6)
    fig.tight_layout()
    fig.savefig(FIG / "fig4-2_per_class_ap.png", bbox_inches="tight")
    plt.close(fig)


def fig_fn_by_class(fs, ana):
    keys = [k for k in plot_keys(ana) if k in fs]
    if not keys:
        return
    labels = [ana["models"][k]["tag"] for k in keys]
    x = np.arange(len(keys)); w = 0.26
    fig, ax = plt.subplots(figsize=(10.6, 3.8))
    for i, cn in enumerate(CN):
        vals = []
        for k in keys:
            d = fs[k]["gt_error_by_class"].get(cn, {})
            vals.append(sum(d.values()))
        ax.bar(x + (i - 1) * w, vals, width=w, label=cn, color=["#3B6EA8", "#D18B47", "#5C8F63"][i], alpha=0.84)
        for xi, v in zip(x + (i - 1) * w, vals):
            ax.text(xi, v + 0.2, f"{int(v)}", ha="center", fontsize=7)
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=8.2)
    ax.set_ylabel("漏检 FN 数（conf=0.25）")
    ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.1), fontsize=8)
    ax.grid(True, axis="y", ls=":", lw=0.45, alpha=0.6)
    fig.tight_layout()
    fig.savefig(FIG / "fig4-3_fn_by_class.png", bbox_inches="tight")
    plt.close(fig)


def main():
    s, fs, ana = load()
    fig_metrics_bar(s)
    fig_delta(s)
    fig_multires(s)
    if fs:
        fig_error_stacked(fs, ana)
        fig_per_class(fs, ana)
        fig_fn_by_class(fs, ana)
    print("figures written:")
    for p in sorted(FIG.glob("*.png")):
        print(" -", p.name)


if __name__ == "__main__":
    main()
