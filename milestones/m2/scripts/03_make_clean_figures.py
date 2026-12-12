# -*- coding: utf-8 -*-
"""
生成 M2 清洗与特征工程章节的图：
图1-1 清洗前后类别分布对比
图1-2 清洗漏斗与空帧比例变化
图1-3 清洗后各类别目标尺寸分布
图2-1 统一预处理与增强流程
输入：cleaning_stats.json、dataset_clean 标签
输出：figures/*.png（300 dpi）
"""
from __future__ import annotations

import json
from pathlib import Path

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from PIL import Image, ImageDraw, ImageFont

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 120
plt.rcParams["savefig.dpi"] = 300
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False

ROOT = Path(r"D:/Downloads/机器学习/M2-清洗与基线（第12周）")
DATA = Path(r"D:/Downloads/ml_m2_data/pest_yolo")
FIG = ROOT / "figures"
FIG.mkdir(parents=True, exist_ok=True)

C = {"cockroach": "#3B6EA8", "mouse": "#D18B47", "rat": "#5C8F63"}
CN = {"cockroach": "蟑螂", "mouse": "小鼠", "rat": "大鼠"}


def load_stats():
    return json.loads((DATA / "cleaning" / "cleaning_stats.json").read_text(encoding="utf-8"))


def fig_class_distribution(stats):
    keys = ["cockroach", "mouse", "rat"]
    before = stats["total"]["class_boxes_before"]
    after = stats["total"]["class_boxes_after"]
    full = stats["reference_full_annotations"]["class_boxes"]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4), gridspec_kw={"width_ratios": [1, 1.15]})
    x = np.arange(3)
    w = 0.36
    b = axes[0].bar(x - w / 2, [before[k] for k in keys], w, color="#B9CDE2",
                    edgecolor="#6E8FAE", hatch="//", label="清洗前（1,875 帧）")
    a = axes[0].bar(x + w / 2, [after[k] for k in keys], w, color="#3B6EA8",
                    edgecolor="white", label="清洗后（1,059 帧）")
    axes[0].set_xticks(x, [CN[k] for k in keys])
    axes[0].set_ylabel("边界框数量 / 个")
    axes[0].set_ylim(0, max(before.values()) * 1.28)
    for bars in (b, a):
        for rect in bars:
            v = rect.get_height()
            axes[0].text(rect.get_x() + rect.get_width() / 2, v + 18, f"{int(v):,}",
                         ha="center", va="bottom", fontsize=8.5)
    axes[0].legend(frameon=False, loc="upper right", fontsize=8.5)
    axes[0].set_title("(a) 各类别框数", loc="left", fontsize=10.5)

    total_b, total_a, total_f = sum(before.values()), sum(after.values()), sum(full.values())
    sb = [before[k] / total_b * 100 for k in keys]
    sa = [after[k] / total_a * 100 for k in keys]
    sf = [full[k] / total_f * 100 for k in keys]
    x2 = np.arange(3)
    w2 = 0.25
    axes[1].bar(x2 - w2, sb, w2, color="#B9CDE2", edgecolor="#6E8FAE", hatch="//", label="清洗前")
    axes[1].bar(x2, sa, w2, color="#3B6EA8", edgecolor="white", label="清洗后")
    axes[1].bar(x2 + w2, sf, w2, color="#D9D9D9", edgecolor="#8C8C8C", label="全量标注参照")
    for i, (vb, va, vf) in enumerate(zip(sb, sa, sf)):
        axes[1].text(i - w2, vb + 0.6, f"{vb:.1f}", ha="center", fontsize=7.5)
        axes[1].text(i, va + 0.6, f"{va:.1f}", ha="center", fontsize=7.5)
        axes[1].text(i + w2, vf + 0.6, f"{vf:.1f}", ha="center", fontsize=7.5)
    axes[1].set_xticks(x2, [CN[k] for k in keys])
    axes[1].set_ylabel("框占比 / %")
    axes[1].set_ylim(0, 60)
    axes[1].legend(frameon=False, ncol=3, loc="upper right", fontsize=8)
    axes[1].set_title("(b) 类别占比及全量参照", loc="left", fontsize=10.5)
    fig.tight_layout()
    fig.savefig(FIG / "fig1-1_class_distribution.png", bbox_inches="tight")
    plt.close(fig)


def fig_cleaning_funnel(stats):
    splits = ["train", "val", "test"]
    labels = ["训练集", "验证集", "测试集"]
    before = [stats["splits"][s]["local_before"] for s in splits]
    after = [stats["splits"][s]["local_after"] for s in splits]
    empty_b = [stats["splits"][s]["empty_before"] / stats["splits"][s]["local_before"] * 100 for s in splits]
    empty_a = [stats["splits"][s]["empty_ratio_after"] * 100 for s in splits]
    total_b = stats["total"]["local_before"]
    total_a = stats["total"]["local_after"]

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.3), gridspec_kw={"width_ratios": [1.25, 1]})
    x = np.arange(3)
    w = 0.36
    bars_b = axes[0].bar(x - w / 2, before, w, color="#B9CDE2", edgecolor="#6E8FAE",
                         hatch="//", label="清洗前")
    bars_a = axes[0].bar(x + w / 2, after, w, color="#3B6EA8", edgecolor="white", label="清洗后")
    for i, (vb, va) in enumerate(zip(before, after)):
        axes[0].text(i - w / 2, vb + 8, str(vb), ha="center", fontsize=8.5)
        axes[0].text(i + w / 2, va + 8, str(va), ha="center", fontsize=8.5)
        axes[0].text(i, max(vb, va) + 45, f"去重 {vb-va} 帧\n({(vb-va)/vb*100:.1f}%)",
                     ha="center", va="bottom", fontsize=8, color="#8A3B3B")
    axes[0].set_xticks(x, labels)
    axes[0].set_ylabel("图像数量 / 帧")
    axes[0].set_ylim(0, 860)
    axes[0].legend(frameon=False, loc="upper center", ncol=2, fontsize=8.5)
    axes[0].set_title(f"(a) 各划分清洗前后样本量（合计 {total_b:,}→{total_a:,}）",
                      loc="left", fontsize=10)

    axes[1].plot(x, empty_b, "o--", color="#B07A3B", lw=1.5, ms=5, label="清洗前")
    axes[1].plot(x, empty_a, "s-", color="#3B6EA8", lw=1.8, ms=5, label="清洗后")
    for i, (vb, va) in enumerate(zip(empty_b, empty_a)):
        axes[1].annotate(f"{vb:.1f}%", (i, vb), textcoords="offset points", xytext=(0, 7),
                         ha="center", fontsize=8, color="#8A5A25")
        axes[1].annotate(f"{va:.2f}%", (i, va), textcoords="offset points", xytext=(0, -14),
                         ha="center", fontsize=8, color="#3B6EA8")
    axes[1].set_xticks(x, labels)
    axes[1].set_ylim(-2, 28)
    axes[1].set_ylabel("空帧比例 / %")
    axes[1].legend(frameon=False, loc="center right", fontsize=8.5)
    axes[1].set_title("(b) 去重导致空帧比例骤降", loc="left", fontsize=10)
    fig.tight_layout()
    fig.savefig(FIG / "fig1-2_cleaning_funnel.png", bbox_inches="tight")
    plt.close(fig)


def fig_box_size():
    sizes = {"cockroach": [], "mouse": [], "rat": []}
    for split in ("train", "val", "test"):
        for p in (DATA / "labels" / split).rglob("*.txt"):
            for line in p.read_text(encoding="utf-8").splitlines():
                parts = line.split()
                if len(parts) != 5:
                    continue
                c = int(parts[0])
                w, h = float(parts[3]) * 640, float(parts[4]) * 480
                sizes[["cockroach", "mouse", "rat"][c]].append(np.sqrt(w * h))
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.2), gridspec_kw={"width_ratios": [1.1, 1]})
    keys = ["cockroach", "mouse", "rat"]
    data = [sizes[k] for k in keys]
    bp = axes[0].boxplot(data, orientation="horizontal", widths=0.5, patch_artist=True,
                         medianprops=dict(color="#222222", lw=1.2),
                         flierprops=dict(marker=".", markersize=2, alpha=0.25))
    for patch, k in zip(bp["boxes"], keys):
        patch.set_facecolor(C[k])
        patch.set_alpha(0.72)
    axes[0].axvline(32, color="#B03A2E", ls="--", lw=1)
    axes[0].text(32.8, 3.42, "COCO 小目标阈值 32 px", color="#B03A2E", fontsize=8)
    axes[0].set_yticks([1, 2, 3], [CN[k] for k in keys])
    axes[0].set_xlabel("等效边长 √area / px")
    axes[0].set_xlim(15, 65)
    axes[0].set_title("(a) 各类别框尺寸箱线图", loc="left", fontsize=10)
    for i, k in enumerate(keys, 1):
        med = np.median(sizes[k])
        axes[0].text(med + 0.8, i + 0.18, f"中位数 {med:.0f} px", fontsize=7.5, color="#333333")

    # 小/中/大目标占比
    cats = ["小目标\n(<32²)", "中目标\n(32²—96²)", "大目标\n(>96²)"]
    small = []
    medium = []
    large = []
    for k in keys:
        a = np.array(sizes[k]) ** 2
        small.append((a < 32 ** 2).mean() * 100)
        medium.append(((a >= 32 ** 2) & (a < 96 ** 2)).mean() * 100)
        large.append((a >= 96 ** 2).mean() * 100)
    x = np.arange(3)
    w = 0.24
    axes[1].bar(x - w, small, w, color="#B03A2E", label="小目标")
    axes[1].bar(x, medium, w, color="#D9A441", label="中目标")
    axes[1].bar(x + w, large, w, color="#6C8EAD", label="大目标")
    for i in range(3):
        for j, vals in enumerate((small, medium, large)):
            axes[1].text(i + (j - 1) * w, vals[i] + 1.5, f"{vals[i]:.1f}", ha="center", fontsize=7.5)
    axes[1].set_xticks(x, [CN[k] for k in keys])
    axes[1].set_ylabel("框占比 / %")
    axes[1].set_ylim(0, 112)
    axes[1].legend(frameon=False, ncol=3, loc="upper right", fontsize=8)
    axes[1].set_title("(b) COCO 尺寸分级占比", loc="left", fontsize=10)
    fig.tight_layout()
    fig.savefig(FIG / "fig1-3_box_size.png", bbox_inches="tight")
    plt.close(fig)


def box(ax, xy, w, h, text, fc="#EAF1F8", ec="#3B6EA8", fs=9):
    x, y = xy
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.015",
                       linewidth=1.0, edgecolor=ec, facecolor=fc)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            color="#1F2933", linespacing=1.35)


def arrow(ax, p1, p2, color="#6B7C8F"):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=11,
                                 linewidth=1.0, color=color, shrinkA=2, shrinkB=2))


def fig_aug_examples():
    """按表2-2参数复现 6 种增强示意，避免直接使用训练批次截图。"""
    root = DATA / "images" / "train"
    lroot = DATA / "labels" / "train"
    cand = []
    for lp in lroot.rglob("*.txt"):
        rel = lp.relative_to(lroot).with_suffix(".png")
        if not (root / rel).exists():
            continue
        boxes = []
        for line in lp.read_text(encoding="utf-8").splitlines():
            p = line.split()
            if len(p) != 5:
                continue
            c = int(p[0]); cx, cy, w, h = map(float, p[1:])
            boxes.append((c, [(cx - w / 2) * 640, (cy - h / 2) * 480,
                              (cx + w / 2) * 640, (cy + h / 2) * 480]))
        if len(boxes) >= 2:
            cand.append((rel, boxes))
    picked, jobs = [], set()
    for rel, boxes in cand:
        job = str(rel).split("\\")[0]
        if job not in jobs:
            jobs.add(job); picked.append((rel, boxes))
        if len(picked) == 4:
            break

    def load(item):
        rel, boxes = item
        return Image.open(root / rel).convert("RGB").resize((640, 480)), boxes

    def hsv(img):
        arr = np.asarray(img).astype(np.uint8)
        hsv = cv2.cvtColor(arr, cv2.COLOR_RGB2HSV)
        hsv[..., 0] = (hsv[..., 0].astype(np.int16) + 3) % 180
        hsv[..., 1] = np.clip(hsv[..., 1] * 1.2, 0, 255)
        hsv[..., 2] = np.clip(hsv[..., 2] * 1.05, 0, 255)
        return Image.fromarray(cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB))

    def draw_boxes(img, boxes, font):
        d = ImageDraw.Draw(img)
        for c, (x1, y1, x2, y2) in boxes:
            if x2 < 0 or y2 < 0 or x1 > 640 or y1 > 480:
                continue
            x1, y1 = max(0, x1), max(0, y1); x2, y2 = min(640, x2), min(480, y2)
            col = [(59, 110, 168), (209, 139, 71), (92, 143, 99)][c]
            d.rectangle([x1, y1, x2, y2], outline=col, width=3)
            d.text((x1 + 2, max(0, y1 - 16)), CN[["cockroach", "mouse", "rat"][c]],
                   font=font, fill=(255, 255, 255), stroke_width=2, stroke_fill=col)
        return img

    font = ImageFont.truetype(r"C:/Windows/Fonts/msyh.ttc", 13)
    panels = []
    img, boxes = load(picked[0])
    panels.append((draw_boxes(img.copy(), boxes, font), "原图"))
    panels.append((draw_boxes(hsv(img), boxes, font), "HSV 扰动"))
    # 缩放+平移：中心裁剪 80% 后放大，坐标同步变换
    crop = img.crop((64, 48, 576, 432)).resize((640, 480))
    b2 = []
    for c, (x1, y1, x2, y2) in boxes:
        b2.append((c, [(x1 - 64) * 640 / 512, (y1 - 48) * 480 / 384,
                       (x2 - 64) * 640 / 512, (y2 - 48) * 480 / 384]))
    panels.append((draw_boxes(crop, b2, font), "缩放 + 平移"))
    # 水平翻转
    flip = img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    b3 = [(c, [640 - x2, y1, 640 - x1, y2]) for c, (x1, y1, x2, y2) in boxes]
    panels.append((draw_boxes(flip, b3, font), "水平翻转"))
    # Mosaic 2×2
    mos = Image.new("RGB", (640, 480), (114, 114, 114))
    for i, item in enumerate(picked):
        im, bx = load(item)
        im = im.resize((320, 240))
        bx2 = [(c, [x * 0.5 + (i % 2) * 320, y * 0.5 + (i // 2) * 240,
                    x2 * 0.5 + (i % 2) * 320, y2 * 0.5 + (i // 2) * 240])
               for c, (x, y, x2, y2) in bx]
        draw_boxes(im, bx2, font)
        mos.paste(im, ((i % 2) * 320, (i // 2) * 240))
    panels.append((mos, "Mosaic 2×2"))
    # MixUp 0.1
    im2, _ = load(picked[1])
    mix = Image.blend(img, im2.resize((640, 480)), 0.1)
    panels.append((draw_boxes(mix, boxes, font), "MixUp 0.1"))

    canvas = Image.new("RGB", (960, 1140), "white")
    draw = ImageDraw.Draw(canvas)
    lab_font = ImageFont.truetype(r"C:/Windows/Fonts/msyh.ttc", 15)
    for k, (im, lab) in enumerate(panels):
        x, y = (k % 2) * 480, (k // 2) * 390
        canvas.paste(im.resize((480, 360)), (x, y))
        draw.rectangle([x, y, x + 480, y + 360], outline=(180, 180, 180), width=1)
        draw.text((x + 8, y + 363), f"({chr(97+k)}) {lab}", font=lab_font, fill=(35, 35, 35))
    canvas.save(FIG / "fig2-2_aug_batch.jpg", dpi=(300, 300))


def fig_pipeline():
    """三阶段流程图：清洗建集 -> 固定契约 -> 双分支预处理。"""
    fig, ax = plt.subplots(figsize=(8.6, 5.4))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")

    # 第一行：三个主步骤
    y1, h, w = 0.73, 0.18, 0.30
    xs = [0.02, 0.35, 0.68]
    texts = [
        "① 清洗建集\n52,000 帧标注参照\n1,875 → 1,059 帧",
        "② 固定数据契约\n359 / 364 / 336 帧\n640×640，seed 42",
        "③ 双分支预处理\n训练：在线增强\n验证/测试：仅 letterbox",
    ]
    for x, t in zip(xs, texts):
        box(ax, (x, y1), w, h, t, fs=10.2)
    for i in range(2):
        arrow(ax, (xs[i] + w, y1 + h / 2), (xs[i + 1], y1 + h / 2))

    # 第二行：训练/评估分支
    y2, h2 = 0.40, 0.20
    box(ax, (0.06, y2), 0.40, h2,
        "训练分支（仅训练集）\nMosaic 1.0、MixUp 0.1、HSV\n平移 0.1、缩放 0.5、水平翻转 0.5",
        fc="#EAF4EC", ec="#5C8F63", fs=9.6)
    box(ax, (0.54, y2), 0.40, h2,
        "验证/测试分支（不增强）\nRGB → Letterbox 640×640\n→ /255 → 标准化",
        fc="#EAF1F8", ec="#3B6EA8", fs=9.6)
    ax.plot([0.83, 0.83], [y1, 0.665], color="#6B7C8F", lw=1.0)
    arrow(ax, (0.83, 0.665), (0.26, 0.665))
    arrow(ax, (0.83, 0.665), (0.74, 0.665))
    arrow(ax, (0.26, 0.665), (0.26, y2 + h2))
    arrow(ax, (0.74, 0.665), (0.74, y2 + h2))

    # 底部：统一契约
    box(ax, (0.08, 0.10), 0.84, 0.14,
        "统一契约：同一 data.yaml、同一类别顺序、同一 640 输入、同一随机种子 42\n第 13—14 周沿用，不得改测试集或重新划分",
        fc="#F2F2F2", ec="#7F7F7F", fs=9.4)
    arrow(ax, (0.26, y2), (0.26, 0.24))
    arrow(ax, (0.74, y2), (0.74, 0.24))
    fig.savefig(FIG / "fig2-1_pipeline.png", bbox_inches="tight")
    plt.close(fig)


def fig_samples():
    """从清洗后测试集抽取 8 帧，画 GT 框，供人工核对标注。"""
    lbl_root = DATA / "labels" / "test"
    img_root = DATA / "images" / "test"
    cand = []
    for lp in lbl_root.rglob("*.txt"):
        rel = lp.relative_to(lbl_root).with_suffix(".png")
        ip = img_root / rel
        if not ip.exists():
            continue
        cls = []
        for line in lp.read_text(encoding="utf-8").splitlines():
            p = line.split()
            if len(p) == 5:
                cls.append(int(p[0]))
        cand.append((rel, sorted(set(cls)), len(cls)))
    picks = []
    rules = [lambda c, n: c == [0], lambda c, n: c == [1], lambda c, n: c == [2],
             lambda c, n: c == [0, 1, 2], lambda c, n: len(c) == 0, lambda c, n: n >= 3]
    for rule in rules:
        for rel, c, n in cand:
            if rule(c, n) and rel not in [x[0] for x in picks]:
                picks.append((rel, c, n))
                break
    while len(picks) < 6 and cand:
        for rel, c, n in cand:
            if rel not in [x[0] for x in picks]:
                picks.append((rel, c, n))
                break
    font_path = r"C:/Windows/Fonts/msyh.ttc"
    font = ImageFont.truetype(font_path, 15)
    canvas = Image.new("RGB", (960, 1170), "white")
    draw = ImageDraw.Draw(canvas)
    for k, (rel, c, n) in enumerate(picks[:6]):
        img = Image.open(img_root / rel).convert("RGB")
        d = ImageDraw.Draw(img)
        lp = lbl_root / rel.with_suffix(".txt")
        for line in lp.read_text(encoding="utf-8").splitlines():
            p = line.split()
            if len(p) != 5:
                continue
            ci = int(p[0]); cx, cy, bw, bh = map(float, p[1:])
            x1, y1 = (cx - bw / 2) * 640, (cy - bh / 2) * 480
            x2, y2 = (cx + bw / 2) * 640, (cy + bh / 2) * 480
            col = [(59, 110, 168), (209, 139, 71), (92, 143, 99)][ci]
            d.rectangle([x1, y1, x2, y2], outline=col, width=3)
            d.text((x1 + 2, max(0, y1 - 18)), CN[["cockroach", "mouse", "rat"][ci]],
                   font=font, fill=(255, 255, 255), stroke_width=2, stroke_fill=col)
        x, y = (k % 2) * 480, (k // 2) * 392
        canvas.paste(img.resize((480, 360)), (x, y))
        lab = "空帧（负样本）" if not c else "+".join(CN[["cockroach", "mouse", "rat"][i]] for i in c)
        draw.text((x + 6, y + 362), f"({chr(97+k)}) {lab}", font=font, fill=(35, 35, 35))
    canvas = canvas.crop((0, 0, 960, 1170))
    canvas.save(FIG / "fig1-1_samples.png", dpi=(300, 300))


def main():
    stats = load_stats()
    fig_class_distribution(stats)
    fig_cleaning_funnel(stats)
    fig_box_size()
    fig_samples()
    fig_aug_examples()
    fig_pipeline()
    print("figures written to", FIG)


if __name__ == "__main__":
    main()
