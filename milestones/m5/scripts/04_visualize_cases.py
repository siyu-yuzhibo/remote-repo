# -*- coding: utf-8 -*-
"""
M5 失败案例可视化（供第4章归因与第5章图表使用）
================================================
输入
----
configs/m5_cases.yaml            案例列表：每例含 file、要展示的模型面板（key 对应 m5_analysis.yaml）
configs/m5_analysis.yaml         模型 key -> tag / 预测缓存（D:/Downloads/ml_m5_data/preds/<key>_preds.json）
D:/Downloads/ml_m2_data/pest_yolo/images|labels/test
输出
----
figures/fig_case_<id>.png        每例一张组合图：左起 (a) 真实标签，(b)... 各模型预测；
                                 绿框=GT，蓝框=TP 预测（匹配 IoU>=0.5），红框=FP（误检），橙框=FN（漏检 GT）
outputs/case_details.json        每例每面板的 GT、预测、匹配 IoU、TP/FP/FN 计数（报告表格直接引用）
运行
----
python scripts/04_visualize_cases.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from m5_common import load_gt, iou_xyxy, CN  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CFG = ROOT / "configs" / "m5_cases.yaml"
ANA = ROOT / "configs" / "m5_analysis.yaml"
FIG = ROOT / "figures"
OUT = Path(r"D:/Downloads/ml_m5_data/outputs")
PRED = Path(r"D:/Downloads/ml_m5_data/preds")
DATA = Path(r"D:/Downloads/ml_m2_data/pest_yolo")
IMG_DIR, LBL_DIR = DATA / "images" / "test", DATA / "labels" / "test"
FIG.mkdir(parents=True, exist_ok=True)

FONT_PATH = r"C:/Windows/Fonts/msyh.ttc"
F_BIG = ImageFont.truetype(FONT_PATH, 20)
F_MID = ImageFont.truetype(FONT_PATH, 15)
F_SML = ImageFont.truetype(FONT_PATH, 12)
CELL_W, CELL_H = 640, 480


def match_panel(gt: list, preds: list, conf_thr: float = 0.25):
    """对面板内 conf>=conf_thr 的预测做同类贪心匹配，返回带状态的框列表与计数。"""
    ps = sorted([p for p in preds if p["conf"] >= conf_thr], key=lambda x: -x["conf"])
    used = set()
    p_status = []
    tp = fp = 0
    for p in ps:
        best_j, best_iou = -1, 0.0
        for j, g in enumerate(gt):
            if j in used or g["cls"] != p["cls"]:
                continue
            v = iou_xyxy(p["box"], g["box"])
            if v > best_iou:
                best_iou, best_j = v, j
        if best_iou >= 0.5 and best_j >= 0:
            used.add(best_j); tp += 1
            p_status.append({"pred": p, "state": "TP", "iou": round(best_iou, 3), "gt_idx": best_j})
        else:
            fp += 1
            p_status.append({"pred": p, "state": "FP", "iou": round(best_iou, 3), "gt_idx": best_j})
    fn = [j for j in range(len(gt)) if j not in used]
    return p_status, fn, {"tp": tp, "fp": fp, "fn": len(fn), "n_gt": len(gt), "n_pred": len(ps)}


def draw_panel(img: Image.Image, gt: list, p_status: list | None, fn_idx: list | None,
               title: str, conf_thr: float = 0.25) -> Image.Image:
    """在图像副本上绘制 GT 与预测框。p_status=None 表示纯 GT 面板。"""
    im = img.copy().convert("RGB")
    d = ImageDraw.Draw(im)
    # GT：绿色细框 + 类别
    for j, g in enumerate(gt):
        x1, y1, x2, y2 = g["box"]
        d.rectangle([x1, y1, x2, y2], outline=(0, 150, 60), width=2)
        d.text((x1 + 2, max(0, y1 - 17)), f"GT:{CN[g['cls']]}", font=F_SML,
               fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 95, 35))
    if p_status is not None:
        for item in p_status:
            p = item["pred"]; x1, y1, x2, y2 = p["box"]
            if item["state"] == "TP":
                col, tc = (30, 90, 220), "蓝=TP"
                lab = f"TP {CN[p['cls']]} {p['conf']:.2f} IoU={item['iou']:.2f}"
            else:
                col, tc = (220, 45, 45), "红=FP"
                lab = f"FP {CN[p['cls']]} {p['conf']:.2f}"
            d.rectangle([x1, y1, x2, y2], outline=col, width=4)
            ty = y2 + 2 if y2 + 16 < CELL_H else max(0, y1 - 34)
            d.text((x1 + 2, ty), lab, font=F_SML, fill=(255, 255, 255),
                   stroke_width=3, stroke_fill=tuple(int(c * 0.55) for c in col))
        for j in fn_idx or []:
            g = gt[j]; x1, y1, x2, y2 = g["box"]
            d.rectangle([x1 - 3, y1 - 3, x2 + 3, y2 + 3], outline=(255, 140, 0), width=3)
            d.text((x1 + 2, min(CELL_H - 16, y2 + 18)), f"FN {CN[g['cls']]}", font=F_SML,
                   fill=(255, 255, 255), stroke_width=3, stroke_fill=(150, 75, 0))
    # 顶部标题条
    bar = Image.new("RGB", (CELL_W, 30), (245, 245, 245))
    im.paste(bar, (0, 0))
    d = ImageDraw.Draw(im)
    d.text((8, 4), title, font=F_MID, fill=(30, 30, 30))
    return im


def main() -> None:
    cases = yaml.safe_load(CFG.read_text(encoding="utf-8"))["cases"]
    ana = yaml.safe_load(ANA.read_text(encoding="utf-8"))["models"]
    out_details = {}
    for case in cases:
        cid = case["id"]
        rel = case["file"]
        gt = load_gt(LBL_DIR / Path(rel).with_suffix(".txt"))
        img = Image.open(IMG_DIR / rel).convert("RGB")
        panels = [{"label": f"(a) 真实标签（{len(gt)} 个框）", "img": draw_panel(img, gt, None, None, "(a) 真实标签")}]
        detail = {"id": cid, "title": case.get("title", ""), "file": rel, "image_size": list(img.size),
                  "gt": [{"cls": CN[g["cls"]], "box": [round(v, 1) for v in g["box"]],
                          "area_px": round((g["box"][2] - g["box"][0]) * (g["box"][3] - g["box"][1]), 1)} for g in gt],
                  "models": {}}
        for i, mk in enumerate(case["models"]):
            key = mk["key"]
            pj = PRED / f"{key}_preds.json"
            preds_all = json.loads(pj.read_text(encoding="utf-8"))
            preds = preds_all.get(rel, [])
            p_status, fn_idx, cnt = match_panel(gt, preds, conf_thr=float(case.get("conf_thr", 0.25)))
            label = mk.get("label", ana[key]["tag"])
            letter = chr(98 + i)
            title = f"({letter}) {label}  TP={cnt['tp']} FP={cnt['fp']} FN={cnt['fn']}"
            panels.append({"label": title, "img": draw_panel(img, gt, p_status, fn_idx, title)})
            detail["models"][key] = {
                "label": label, "tag": ana[key]["tag"], "counts": cnt,
                "tp": [{"cls": CN[x["pred"]["cls"]], "conf": round(x["pred"]["conf"], 3),
                        "iou": x["iou"], "box": [round(v, 1) for v in x["pred"]["box"]]}
                       for x in p_status if x["state"] == "TP"],
                "fp": [{"cls": CN[x["pred"]["cls"]], "conf": round(x["pred"]["conf"], 3),
                        "box": [round(v, 1) for v in x["pred"]["box"]]}
                       for x in p_status if x["state"] == "FP"],
                "fn": [{"cls": CN[gt[j]["cls"]], "box": [round(v, 1) for v in gt[j]["box"]]}
                       for j in fn_idx],
            }
        # 拼图：面板数 <=3 排一行，否则 2 列
        n = len(panels)
        cols = n if n <= 3 else 2
        rows = (n + cols - 1) // cols
        gap = 10
        canvas = Image.new("RGB", (cols * CELL_W + (cols - 1) * gap,
                                   rows * CELL_H + (rows - 1) * gap), "white")
        for k, pnl in enumerate(panels):
            r, c = divmod(k, cols)
            canvas.paste(pnl["img"], (c * (CELL_W + gap), r * (CELL_H + gap)))
        out_png = FIG / f"fig_case_{cid}.png"
        canvas.save(out_png, dpi=(300, 300))
        detail["figure"] = str(out_png)
        out_details[cid] = detail
        print(f"[case] {cid}: {rel} -> {out_png.name} | " +
              " | ".join(f"{v['label']}:TP={v['counts']['tp']},FP={v['counts']['fp']},FN={v['counts']['fn']}"
                         for v in detail["models"].values()), flush=True)
    (OUT / "case_details.json").write_text(json.dumps(out_details, ensure_ascii=False, indent=2),
                                           encoding="utf-8")
    print("saved", OUT / "case_details.json")


if __name__ == "__main__":
    main()
