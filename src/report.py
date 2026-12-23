# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""报告生成：Markdown 分析摘要（Streamlit 下载用）。"""
from __future__ import annotations


def build_markdown(name: str, profile: dict) -> str:
    """生成 Markdown 摘要（纯文字版，图表另行下载 PNG）。"""
    latest = profile["date"]
    return f"""# {name} · 美国长期国债持仓分析

> 数据源：美国财政部 TIC · FRED CSLT（长期国债，市值口径）｜数据截至 {latest:%Y-%m}

## 关键数字

| 指标 | 数值 |
|---|---|
| 持仓 | {profile["pos"]:,.0f} 亿美元 |
| 占全部外国持仓 | {profile["share_of_total"]:.1f}% |
| 过去 12 个月持仓变动 | {profile["dpos_12m"]:+,.0f} 亿美元 |
| 　· 净交易 | {profile["net_12m"]:+,.0f} 亿美元 |
| 　· 估值变化 | {profile["valchg_12m"]:+,.0f} 亿美元 |
| 　· 其他变化 | {profile["other_12m"]:+,.0f} 亿美元 |

## 口径说明

- 持仓变化 = 净交易 + 估值变化 + 其他变化（滚动 12 个月口径）
- 「其他变化」为残差项：托管地重分类、年度调查基准修订等，跳变常见于每年 6 月
- CSLT 覆盖原期限 >1 年的长期国债，与媒体常引的「长期 + 短期」总量略有差异
- 持仓按交易对手国法律居所归集，经托管中心（比利时、卢森堡等）中转的持仓
  可能未被归入最终持有国（如中国的实际持有或高于账面）

*本报告由 TIC-CSLT-Analyzer 自动生成，仅供研究参考，不构成投资建议。*
"""
