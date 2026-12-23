# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""分析层单元测试：基于合成离线数据，不依赖网络与本地缓存。"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src import config
from src.analysis import country_profile, decompose, quality_check, ranking

M100 = config.USD_PER_100M


def test_quality_check_clean(sample_df):
    report = quality_check(sample_df)
    assert report["gaps"] == 0
    assert report["nan"] == 0
    assert report["neg_pos"] == 0
    assert report["max_dev"] < 1e-6


def test_ranking_sorted_and_values(sample_df):
    r = ranking(sample_df, top_n=2)
    assert len(r) == 2
    assert r["pos"].is_monotonic_decreasing
    jp = r[r["country"] == "42609"].iloc[0]
    grp = sample_df[sample_df["country"] == "42609"].sort_values("date")
    assert jp["mom"] == pytest.approx((grp.iloc[-1]["pos"] - grp.iloc[-2]["pos"]) / M100)
    assert jp["yoy"] == pytest.approx((grp.iloc[-1]["pos"] - grp.iloc[-13]["pos"]) / M100)
    assert jp["name"] == "日本"


def test_decompose_identity_and_rolling(sample_df):
    dec = decompose(sample_df, "42609")
    # 单月恒等式：Δ持仓 = 净交易 + 估值 + 其他
    assert np.allclose(dec["dpos"], dec["net"] + dec["valchg"] + dec["other"])
    # 滚动 12 个月恒等式
    roll = dec.dropna(subset=["dpos_roll"])
    assert np.allclose(
        roll["dpos_roll"], roll["net_roll"] + roll["valchg_roll"] + roll["other_roll"]
    )
    # 滚动 Δ 与期初期末差一致
    grp = sample_df[sample_df["country"] == "42609"].sort_values("date")
    assert roll.iloc[-1]["dpos_roll"] == pytest.approx(
        (grp.iloc[-1]["pos"] - grp.iloc[-13]["pos"]) / M100
    )
    # 调查基准修订应体现在「其他变化」中（+500 亿美元跳变；
    # diff 去掉首行，跳变发生在月份索引 24 → dec.iloc[23]）
    assert dec.iloc[23]["other"] > 400


def test_decompose_units_in_100m(sample_df):
    """输出单位为亿美元：月净交易 10 亿美元 → 10 亿美元。"""
    dec = decompose(sample_df, "42609")
    assert dec.iloc[1]["net"] == pytest.approx(1_000 / M100)


def test_country_profile(sample_df):
    p = country_profile(sample_df, "42609")
    grp = sample_df[sample_df["country"] == "42609"].sort_values("date")
    assert p["pos"] == pytest.approx(grp.iloc[-1]["pos"] / M100)
    assert 0 < p["share_of_total"] < 100
    dec = decompose(sample_df, "42609").iloc[-1]
    assert p["net_12m"] == pytest.approx(dec["net_roll"])
    assert p["valchg_12m"] == pytest.approx(dec["valchg_roll"])
    assert p["dpos_12m"] == pytest.approx(dec["dpos_roll"])
    assert len(p["pos_history"]) == 24


def test_country_profile_aggregate_lagging(sample_df):
    """聚合系列滞后一个月（部分更新失败的场景）：不崩溃，占比按可得值计算。"""
    lagged = sample_df[sample_df["country"] != "69995"].copy()
    agg_row = sample_df[sample_df["country"] == "69995"].iloc[-1:].copy()
    agg_row["date"] = agg_row["date"] - pd.DateOffset(months=1)
    df = pd.concat([lagged, agg_row], ignore_index=True)
    p = country_profile(df, "42609")
    assert p["share_of_total"] > 0


def test_country_profile_missing_aggregate(sample_df):
    """聚合系列缺失时给出明确错误而非索引越界。"""
    df = sample_df[sample_df["country"] != "69995"]
    with pytest.raises(RuntimeError, match="聚合系列"):
        country_profile(df, "42609")


def test_ranking_excludes_aggregates(sample_df):
    extra = pd.DataFrame(
        {
            "date": [sample_df["date"].max()],
            "country": ["69995"],
            "pos": [5_000_000.0],
            "net": [0.0],
            "valchg": [0.0],
        }
    )
    df = pd.concat([sample_df, extra], ignore_index=True)
    assert "69995" not in ranking(df)["country"].values
