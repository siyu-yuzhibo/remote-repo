# -*- coding: utf-8 -*-
"""
M1-EDA 图表生成脚本
输出：figures/fig4-1 ... fig4-7（PNG, 300 dpi）
运行：python scripts/03_figures.py
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import numpy as np
import pandas as pd
from matplotlib.patches import Rectangle
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(ROOT, "data", "processed")
RAW = os.path.join(ROOT, "data", "raw")
FIG = os.path.join(ROOT, "figures")
os.makedirs(FIG, exist_ok=True)

plt.rcParams.update({
    "font.family": "Microsoft YaHei",
    "font.size": 10,
    "axes.titlesize": 10,
    "axes.labelsize": 10,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 9,
    "axes.edgecolor": "#c2c2c2",
    "axes.linewidth": 0.8,
    "axes.labelcolor": "#191919",
    "xtick.color": "#666666",
    "ytick.color": "#666666",
    "text.color": "#191919",
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": "#e7e7e7",
    "grid.linewidth": 0.6,
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "axes.unicode_minus": False,
})

C = {"cockroach": "#257de0", "mouse": "#f47230", "rat": "#00b894"}
CN = {"cockroach": "蟑螂", "mouse": "小鼠", "rat": "大鼠"}
SPLIT_C = {"train": "#1757ac", "val": "#257de0", "test": "#84b9f3"}
SPLIT_CN = {"train": "训练集", "val": "验证集", "test": "测试集"}
TXT2 = "#666666"


def panel(ax, s):
    ax.text(-0.02, 1.04, s, transform=ax.transAxes, fontsize=11,
            fontweight="bold", va="bottom", ha="right")


def save(fig, name):
    path = os.path.join(FIG, name)
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    print("saved", path)


def fig41(stats):
    classes = ["cockroach", "mouse", "rat"]
    splits = ["train", "val", "test"]
    data = {sp: [stats["summary"][sp][f"{c}_boxes"] for c in classes] for sp in splits}
    fig, ax = plt.subplots(figsize=(6.6, 3.6))
    y = np.arange(len(classes))[::-1]
    left = np.zeros(len(classes))
    for sp in splits:
        vals = np.array(data[sp])
        ax.barh(y, vals, left=left, height=0.58, color=SPLIT_C[sp],
                edgecolor="white", linewidth=1.5, label=SPLIT_CN[sp])
        left += vals
    for i, c in enumerate(classes):
        total = left[i]
        ax.text(total + 500, y[i], f"{int(total):,}（{total/79525*100:.1f}%）",
                va="center", fontsize=9, color="#191919")
    ax.set_yticks(y)
    ax.set_yticklabels([CN[c] for c in classes])
    ax.set_xlabel("标注框数量（个）")
    ax.set_xlim(0, 48000)
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right", frameon=False)
    save(fig, "fig4-1_class_distribution.png")


def fig42(img_df):
    vc = img_df.n_boxes.value_counts().sort_index()
    total = len(img_df)
    xs = list(range(0, 7))
    ys = [vc.get(x, 0) / total * 100 for x in xs]
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    colors = ["#c2c2c2"] + ["#257de0"] * 6
    bars = ax.bar(xs, ys, color=colors, width=0.62, edgecolor="white", linewidth=1.2)
    for b, v in zip(bars, ys):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.5, f"{v:.1f}%",
                ha="center", va="bottom", fontsize=9)
    ax.set_xlabel("每张图像中的目标框数量")
    ax.set_ylabel("图像占比（%）")
    ax.set_xticks(xs)
    ax.set_ylim(0, 36)
    ax.grid(axis="x", visible=False)
    save(fig, "fig4-2_boxes_per_image.png")


def fig43(box_df):
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.3))
    ax = axes[0]
    for c in ["cockroach", "mouse", "rat"]:
        g = box_df[box_df.category == c]
        ax.hist(g.size_px, bins=np.arange(14, 72, 1.5), density=True,
                histtype="step", linewidth=1.6, color=C[c],
                label=f"{CN[c]}（中位数 {g.size_px.median():.0f} px）")
    ax.set_xlabel("目标框等效边长 $\\sqrt{area}$（像素）")
    ax.set_ylabel("概率密度")
    ax.set_xlim(14, 72)
    ax.legend(frameon=False, loc="upper right", fontsize=8)
    ax.grid(axis="x", visible=False)
    panel(ax, "(a)")

    ax = axes[1]
    sample = box_df.sample(min(4000, len(box_df)), random_state=1)
    for c in ["cockroach", "mouse", "rat"]:
        g = sample[sample.category == c]
        ax.scatter(g.w, g.h, s=7, alpha=0.35, color=C[c], edgecolors="none",
                   label=CN[c])
    lim = [16, 104]
    ax.plot(lim, lim, color="#9c9c9c", linewidth=0.8, linestyle="--")
    ax.set_xlim(lim)
    ax.set_ylim(lim)
    ax.set_aspect("equal")
    ax.set_xlabel("目标框宽度 $w$（像素）")
    ax.set_ylabel("目标框高度 $h$（像素）")
    ax.legend(frameon=False, loc="upper left", fontsize=8, markerscale=2)
    panel(ax, "(b)")
    fig.tight_layout()
    save(fig, "fig4-6_box_size.png")


def fig44(box_df):
    fig, axes = plt.subplots(1, 3, figsize=(7.4, 2.7), sharey=True)
    bins = [np.linspace(0, 1, 33), np.linspace(0, 1, 25)]
    for ax, c in zip(axes, ["cockroach", "mouse", "rat"]):
        g = box_df[box_df.category == c]
        h = ax.hist2d(g.cx_norm, g.cy_norm, bins=bins,
                      cmap="Blues", norm=matplotlib.colors.LogNorm(vmin=1))[3]
        ax.set_title(CN[c], fontsize=9)
        ax.set_xlabel("归一化中心 $x$")
        ax.invert_yaxis()
        ax.grid(False)
        ax.set_xticks([0, 0.5, 1])
        ax.set_yticks([0, 0.5, 1])
    axes[0].set_ylabel("归一化中心 $y$")
    cbar = fig.colorbar(h, ax=axes, fraction=0.025, pad=0.02)
    cbar.set_label("目标框数量（对数刻度）")
    cbar.ax.tick_params(labelsize=8)
    save(fig, "fig4-7_center_heatmap.png")


def load_boxes_by_file():
    img = pd.read_csv(os.path.join(PROC, "image_level.csv"))
    box = pd.read_csv(os.path.join(PROC, "box_level.csv"))
    m = box.merge(img[["split", "image_id", "file_name"]],
                  on=["split", "image_id"], how="left")
    out = {}
    for (sp, fn), g in m.groupby(["split", "file_name"]):
        out[(sp, fn)] = g[["category", "x", "y", "w", "h"]].values.tolist()
    return out


def fig45():
    boxes = load_boxes_by_file()
    picks = [
        ("train", "1d920ee8/frame_0001.png", "(a) 蟑螂单目标"),
        ("train", "53b4053d/frame_0001.png", "(b) 小鼠单目标"),
        ("train", "37d251ee/frame_0001.png", "(c) 大鼠单目标"),
        ("train", "31b9957e/frame_0001.png", "(d) 多类别共存"),
        ("train", "716937d4/frame_0001.png", "(e) 空场景（无目标）"),
    ]
    fig, axes = plt.subplots(3, 2, figsize=(7.2, 8.2))
    axes = axes.ravel()
    for ax, (sp, fn, title) in zip(axes[:5], picks):
        img = Image.open(os.path.join(RAW, "images", sp, fn)).convert("RGB")
        ax.imshow(img)
        for cat, x, y, w, h in boxes.get((sp, fn), []):
            rect = Rectangle((x, y), w, h, fill=False, edgecolor=C[cat],
                             linewidth=1.4)
            rect.set_path_effects([pe.withStroke(linewidth=2.6, foreground="white")])
            ax.add_patch(rect)
        ax.set_xticks([]); ax.set_yticks([])
        ax.text(0.01, 0.98, title, transform=ax.transAxes, va="top", ha="left",
                fontsize=9, color="white",
                bbox=dict(facecolor="black", alpha=0.55, pad=2, edgecolor="none"))
        ax.grid(False)
        for s in ax.spines.values():
            s.set_visible(False)

    # (f) 蟑螂局部放大
    ax = axes[5]
    sp, fn = "train", "1d920ee8/frame_0001.png"
    img = Image.open(os.path.join(RAW, "images", sp, fn)).convert("RGB")
    cat, x, y, w, h = boxes[(sp, fn)][0]
    pad = 26
    x0, y0 = max(0, x - pad), max(0, y - pad)
    x1, y1 = min(img.width, x + w + pad), min(img.height, y + h + pad)
    crop = img.crop((x0, y0, x1, y1)).resize(((x1 - x0) * 5, (y1 - y0) * 5),
                                             Image.Resampling.LANCZOS)
    ax.imshow(crop)
    rect = Rectangle(((x - x0) * 5, (y - y0) * 5), w * 5, h * 5, fill=False,
                     edgecolor=C[cat], linewidth=1.4)
    rect.set_path_effects([pe.withStroke(linewidth=2.6, foreground="white")])
    ax.add_patch(rect)
    ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.text(0.01, 0.98, "(f) 蟑螂局部 5× 放大", transform=ax.transAxes, va="top",
            fontsize=9, color="white",
            bbox=dict(facecolor="black", alpha=0.55, pad=2, edgecolor="none"))
    fig.tight_layout(h_pad=0.6, w_pad=0.6)
    save(fig, "fig4-3_samples.png")


def fig46(sample):
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.2))
    has = sample.n_boxes > 0
    ax = axes[0]
    bins = np.arange(60, 191, 5)
    ax.hist(sample.loc[has, "brightness"], bins=bins, density=True,
            histtype="stepfilled", color="#257de0", alpha=0.35, label="有目标")
    ax.hist(sample.loc[has, "brightness"], bins=bins, density=True,
            histtype="step", color="#257de0", linewidth=1.4)
    ax.hist(sample.loc[~has, "brightness"], bins=bins, density=True,
            histtype="stepfilled", color="#8a8a8a", alpha=0.22, label="空场景")
    ax.hist(sample.loc[~has, "brightness"], bins=bins, density=True,
            histtype="step", color="#8a8a8a", linewidth=1.4)
    ax.set_xlabel("图像平均亮度（灰度 0–255）")
    ax.set_ylabel("概率密度")
    ax.yaxis.set_label_coords(-0.19, 0.5)
    ax.legend(frameon=False, loc="upper left")
    ax.grid(axis="x", visible=False)
    panel(ax, "(a)")

    ax = axes[1]
    bins = np.arange(0, 231, 6)
    ax.hist(sample.loc[has, "blur_lap"], bins=bins, density=True,
            histtype="stepfilled", color="#257de0", alpha=0.35, label="有目标")
    ax.hist(sample.loc[has, "blur_lap"], bins=bins, density=True,
            histtype="step", color="#257de0", linewidth=1.4)
    ax.hist(sample.loc[~has, "blur_lap"], bins=bins, density=True,
            histtype="stepfilled", color="#8a8a8a", alpha=0.22, label="空场景")
    ax.hist(sample.loc[~has, "blur_lap"], bins=bins, density=True,
            histtype="step", color="#8a8a8a", linewidth=1.4)
    ax.axvline(50, color="#dc3c3d", linewidth=0.8, linestyle=":")
    ax.text(52, ax.get_ylim()[1] * 0.9, "阈值 50", fontsize=8, color="#dc3c3d")
    ax.set_xlabel("Laplacian 方差（清晰度）")
    ax.legend(frameon=False, loc="upper right")
    ax.grid(axis="x", visible=False)
    panel(ax, "(b)")
    fig.tight_layout()
    fig.subplots_adjust(left=0.15)
    save(fig, "fig4-4_brightness_blur.png")


def fig47(sample, box_df):
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.2),
                             gridspec_kw={"width_ratios": [1.15, 1]})
    ax = axes[0]
    splits = ["train", "val", "test"]
    uniq, dup = [], []
    for sp in splits:
        g = sample[sample.split == sp]
        u = g.md5.nunique()
        uniq.append(u)
        dup.append(len(g) - u)
    y = np.arange(3)
    ax.barh(y, uniq, color="#257de0", height=0.55, edgecolor="white",
            linewidth=1.5, label="唯一帧")
    ax.barh(y, dup, left=uniq, color="#d9d9d9", height=0.55,
            edgecolor="white", linewidth=1.5, label="重复帧（MD5 相同）")
    for i in range(3):
        n = uniq[i] + dup[i]
        ax.text(n + 12, y[i], f"重复率 {dup[i]/n*100:.1f}%", va="center", fontsize=8.5)
    ax.set_yticks(y)
    ax.set_yticklabels([SPLIT_CN[s] for s in splits])
    ax.set_xlabel("抽样帧数（帧）")
    ax.set_xlim(0, 760)
    ax.grid(axis="y", visible=False)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.16),
              ncol=2, fontsize=8)
    panel(ax, "(a)")

    ax = axes[1]
    classes = ["cockroach", "mouse", "rat"]
    vals = [box_df[box_df.category == c].eval("area < 1024").mean() * 100
            for c in classes]
    bars = ax.bar([CN[c] for c in classes], vals, color=[C[c] for c in classes],
                  width=0.55, edgecolor="white", linewidth=1.2)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 2, f"{v:.1f}%",
                ha="center", va="bottom", fontsize=9)
    ax.set_ylim(0, 112)
    ax.set_ylabel("COCO 小目标占比（%）")
    ax.set_xlabel("类别")
    ax.grid(axis="x", visible=False)
    panel(ax, "(b)")
    fig.tight_layout()
    save(fig, "fig4-5_quality.png")


def main():
    with open(os.path.join(PROC, "stats.json"), encoding="utf-8") as f:
        stats = json.load(f)
    img_df = pd.read_csv(os.path.join(PROC, "image_level.csv"))
    box_df = pd.read_csv(os.path.join(PROC, "box_level.csv"))
    sample = pd.read_csv(os.path.join(PROC, "sample_merged.csv"))

    fig41(stats)
    fig42(img_df)
    fig43(box_df)
    fig44(box_df)
    fig45()
    fig46(sample)
    fig47(sample, box_df)


if __name__ == "__main__":
    main()
