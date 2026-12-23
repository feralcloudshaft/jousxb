"""共享测试夹具（离线，不依赖网络与本地缓存）。"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def sample_df() -> pd.DataFrame:
    """2 国 × 61 个月合成长表（百万美元）+ 3 个聚合系列各 2 个月。

    持仓按几何序列增长，第 25 个月起发生一次 +500 亿美元的水平跳变
    （模拟年度调查基准修订）；净交易为常数；估值变化为常数正贡献。
    「其他变化」由分析层按残差计算。
    """
    months = pd.date_range("2021-01-01", periods=61, freq="MS")
    frames = []
    for i, code in enumerate(("42609", "41408")):
        pos = (800_000 + i * 200_000) * (1.005 ** np.arange(61))
        pos[24:] += 50_000
        frames.append(
            pd.DataFrame(
                {
                    "date": months,
                    "country": code,
                    "pos": pos,
                    "net": 1_000 + i * 500,
                    "valchg": 500.0,
                }
            )
        )
    # 聚合行：全部外国 + 官方 + 私人（官方+私人 = 全部外国，供占比与构成使用）。
    # 各给最近两个月，保证差分可计算（与真实数据一致，CSV 导出可保留聚合行）
    agg_rows = [
        ("69995", 2_950_000.0, 3_000_000.0),
        ("99990", 1_180_000.0, 1_200_000.0),
        ("99991", 1_770_000.0, 1_800_000.0),
    ]
    for code, val_prev, val in agg_rows:
        frames.append(
            pd.DataFrame(
                {
                    "date": [months[-2], months[-1]],
                    "country": [code, code],
                    "pos": [val_prev, val],
                    "net": [0.0, 0.0],
                    "valchg": [0.0, 0.0],
                }
            )
        )
    return pd.concat(frames, ignore_index=True)
