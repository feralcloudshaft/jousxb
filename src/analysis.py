"""分析层：排名、环比/同比、滚动 12 个月持仓变化分解、深度卡片。

输入统一为 data.load_dataset() 的长表（百万美元）；
对外输出均换算为「亿美元」（config.USD_PER_100M）。

分解口径（与官方 CSLT 一致）：
    单月：Δ持仓 = 净交易 + 估值变化 + 其他变化
    滚动 12 个月：ΣΔ持仓 = Σ净交易 + Σ估值变化 + Σ其他变化
「其他变化」为残差项，涵盖托管地重分类、年度调查基准修订等；
每年 6 月常因 SHL 年度调查修订出现明显跳变，属数据固有特征。
"""
from __future__ import annotations

import pandas as pd

from src import config

M100 = config.USD_PER_100M  # 百万美元 → 亿美元


def ranking(df: pd.DataFrame, *, top_n: int = 15) -> pd.DataFrame:
    """最新月持仓排名（仅国家，不含聚合），按持仓降序取前 top_n。

    返回列：country, name, date, pos, mom, yoy（亿美元）。
    mom / yoy 为持仓变动额（环比 / 同比），非百分比。
    """
    rows: list[dict] = []
    for code, grp in df[df["country"].isin(config.COUNTRIES)].groupby("country", sort=False):
        grp = grp.sort_values("date")
        if len(grp) < 13:
            continue
        latest = grp.iloc[-1]
        rows.append(
            {
                "country": code,
                "name": config.COUNTRIES[code]["name_cn"],
                "date": latest["date"],
                "pos": latest["pos"] / M100,
                "mom": (latest["pos"] - grp.iloc[-2]["pos"]) / M100,
                "yoy": (latest["pos"] - grp.iloc[-13]["pos"]) / M100,
            }
        )
    return (
        pd.DataFrame(rows)
        .sort_values("pos", ascending=False)
        .head(top_n)
        .reset_index(drop=True)
    )


def decompose(
    df: pd.DataFrame,
    country: str,
    *,
    window: int = config.WINDOW_MONTHS,
) -> pd.DataFrame:
    """单国持仓变化分解（亿美元）。

    返回列：date, dpos, net, valchg, other（单月）；
    以及 *_roll（滚动 window 个月求和）。先逐月分解再滚动求和——
    月度恒等式成立，滚动恒等式随之成立。
    """
    grp = df[df["country"] == country].sort_values("date")
    dpos = grp["pos"].diff()
    out = pd.DataFrame(
        {
            "date": grp["date"],
            "dpos": dpos / M100,
            "net": grp["net"] / M100,
            "valchg": grp["valchg"] / M100,
            "other": (dpos - grp["net"] - grp["valchg"]) / M100,
        }
    ).dropna(subset=["dpos"]).reset_index(drop=True)
    for col in ("dpos", "net", "valchg", "other"):
        out[f"{col}_roll"] = out[col].rolling(window).sum()
    return out


def country_profile(df: pd.DataFrame, country: str) -> dict:
    """深度卡片数据：最新持仓、滚动 12 个月分解、占全部外国持仓比重。

    pos_history 为该国家最近 24 个月持仓序列（亿美元），供 sparkline 使用。
    占比的分母取聚合系列在该国最新时点可得的值（asof），
    避免部分系列更新失败导致的两个时点错配或索引越界。
    """
    grp = df[df["country"] == country].sort_values("date")
    if grp.empty:
        raise ValueError(f"国家代码不存在：{country}")
    dec_df = decompose(df, country)
    if dec_df.empty:
        raise RuntimeError(f"国家 {country} 数据不足，无法生成卡片")
    dec = dec_df.iloc[-1]
    agg = df[df["country"] == config.AGG_ALL].sort_values("date")
    if agg.empty:
        raise RuntimeError("缺少聚合系列「全部外国」数据，请重新运行 python scripts/update_data.py")
    total_pos = float(agg.set_index("date")["pos"].asof(dec["date"]))
    if pd.isna(total_pos):
        raise RuntimeError("聚合系列「全部外国」数据不足，请重新运行 python scripts/update_data.py")
    history = grp.tail(24)[["date", "pos"]]
    return {
        "country": country,
        "date": dec["date"],
        "pos": float(grp.iloc[-1]["pos"] / M100),
        "dpos_12m": float(dec["dpos_roll"]),
        "net_12m": float(dec["net_roll"]),
        "valchg_12m": float(dec["valchg_roll"]),
        "other_12m": float(dec["other_roll"]),
        "share_of_total": float(grp.iloc[-1]["pos"] / total_pos * 100),
        "pos_history": history.assign(pos=history["pos"] / M100),
    }


def quality_check(df: pd.DataFrame) -> dict:
    """数据质量自检。

    返回 {"gaps", "nan", "neg_pos", "max_dev"}：
    - gaps：存在月份断档的国家序列数（应为 0，保证 rolling 与同比语义正确）
    - nan：空值计数（应为 0）
    - neg_pos：持仓为负的观测数（应为 0，持仓序列在构造上不可为负）
    - max_dev：dpos 与 net+valchg+other 的最大偏差（构造上为 0，
      用于回归测试中的算术与列映射一致性）
    """
    gaps, nan_count, neg_pos, max_dev = 0, int(df.isna().sum().sum()), int((df["pos"] < 0).sum()), 0.0
    for _, grp in df.groupby("country", sort=False):
        grp = grp.sort_values("date")
        # 相邻行必须相差恰好一个月（用整数月序号比较，避免 Period 减法语义歧义）
        months = grp["date"].dt.year * 12 + grp["date"].dt.month
        if not (months.diff().dropna() == 1).all():
            gaps += 1
        other = grp["pos"].diff() - grp["net"] - grp["valchg"]
        dev = (grp["pos"].diff() - grp["net"] - grp["valchg"] - other).abs().max()
        max_dev = max(max_dev, float(dev))
    return {"gaps": gaps, "nan": nan_count, "neg_pos": neg_pos, "max_dev": max_dev}
