# -*- coding: utf-8 -*-
"""内部辅助：从 failure_detail_*.csv 中筛选代表性失败案例候选（不作为报告流程必需脚本）。

输入：D:/Downloads/ml_m5_data/outputs/failure_stats.json、failure_detail_<key>.csv
输出：终端打印各模型 FN/FP/低IoU TP 明细（按文件聚合），供人工挑选 m5_cases.yaml 中的案例。
运行：python scripts/tools_select_cases.py
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import pandas as pd

OUT = Path(r"D:/Downloads/ml_m5_data/outputs")
FS = json.loads((OUT / "failure_stats.json").read_text(encoding="utf-8"))


def show(key: str, max_rows: int = 25):
    s = FS[key]
    print("=" * 100)
    print(key, s["tag"], "| errs:", s["error_counts"], "| empty:", s["empty"])
    df = pd.read_csv(OUT / f"failure_detail_{key}.csv")
    print("total detail rows:", len(df))
    if not len(df):
        return
    # 按文件聚合
    g = df.groupby(["file", "type", "sub", "cls"]).size().reset_index(name="n")
    g = g.sort_values(["n", "file"], ascending=[False, True])
    print(g.head(max_rows).to_string(index=False))
    print("-- FP/FN by file+type --")
    g2 = df[df["type"].isin(["FP", "FN"])].groupby("file")["type"].value_counts().unstack(fill_value=0)
    g2["total"] = g2.sum(axis=1)
    print(g2.sort_values("total", ascending=False).head(10).to_string())
    print("-- lowest-conf FP --")
    fp = df[df["type"] == "FP"].sort_values("conf")
    if len(fp):
        print(fp.head(6).to_string(index=False))
    print("-- FN rows sample --")
    fn = df[df["type"] == "FN"].sort_values(["file", "cls"])
    if len(fn):
        print(fn.head(10).to_string(index=False))


if __name__ == "__main__":
    for k in ["c2_t1", "c1_t1", "c2_t2", "c3_t1", "o1_cos", "o2_800", "wbf_c1", "wbf_hr"]:
        if k in FS:
            show(k, max_rows=18)
