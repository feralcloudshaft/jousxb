# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""图表层与报告生成测试（离线合成数据）。"""
from __future__ import annotations

import pytest

from src import theme
from src.analysis import country_profile, ranking
from src.charts import (
    composition_official_private,
    country_card,
    country_panel,
    decomp_stacked,
    holdings_lines,
    net_flows_by_country,
    ranking_bar,
    resolve_slots,
)
from src.report import build_markdown


def test_resolve_slots_conflict_moves_to_free_slot():
    """固定色国家保持专属色；未配色国家占用空闲基础色槽，同图内不重复。"""
    colors = resolve_slots(["42609", "12688", "10804", "11002"], theme.MODE_LIGHT)
    assert len(set(colors.values())) == 4
    assert colors["42609"] == theme.COUNTRY_FIXED["42609"]["light"]
    assert colors["12688"] != colors["42609"]


def test_resolve_slots_eight_unique():
    codes = ["42609", "41408", "13005", "36137", "29998", "10251", "11703", "11401"]
    assert len(set(resolve_slots(codes, theme.MODE_LIGHT).values())) == 8
    assert len(set(resolve_slots(codes, theme.MODE_DARK).values())) == 8


def test_decomp_stacked_traces_and_chrome(sample_df):
    fig = decomp_stacked(sample_df, "42609")
    assert [t.name for t in fig.data] == ["净交易", "估值变化", "其他变化"]
    # 3 条堆叠柱 + 标题/副标题/脚注共 3 个标注
    assert len(fig.layout.annotations) == 3


def test_holdings_lines_traces_and_context(sample_df):
    fig = holdings_lines(sample_df, ["42609", "41408"], context="69995")
    # 端点标记显式关闭图例；其余轨迹图例默认开启（showlegend 为 None）
    names = [t.name for t in fig.data if t.showlegend is not False]
    assert names[0] == "全部外国（参照）"
    assert "日本" in names and "中国" in names
    # 2 国：线 + 端点标记各 2 条，加 1 条参照线
    assert len(fig.data) == 5


def test_ranking_bar_annotations(sample_df):
    fig = ranking_bar(ranking(sample_df, top_n=2))
    assert len(fig.data) == 1
    # 标题/副标题/脚注 3 + 环比/同比列头 2 + 2 国 ×（柱端数值 + 环比 + 同比）= 11
    assert len(fig.layout.annotations) == 11
    texts = "".join(a.text for a in fig.layout.annotations)
    assert "环比" in texts and "同比" in texts


def test_ranking_bar_per_country_colors(sample_df):
    """柱色 = 逐国固定配色（颜色跟国家走，不随排名变化）。"""
    r = ranking(sample_df, top_n=2)
    fig = ranking_bar(r)
    # plotly 会把颜色序列归一化为元组
    colors = list(fig.data[0].marker.color)
    expected = [theme.COUNTRY_FIXED[c]["light"] for c in r["country"]]
    assert colors == expected


def test_net_flows_by_country(sample_df):
    fig = net_flows_by_country(sample_df, ["42609", "41408"], months=12)
    names = [t.name for t in fig.data]
    assert names == ["日本", "中国"]
    # 段间表面色描边已设置
    assert fig.data[0].marker.line.color == theme.SURFACE[theme.MODE_LIGHT]
    assert fig.layout.yaxis.title.text == "净交易（亿美元）"


def test_composition_official_private(sample_df):
    fig = composition_official_private(sample_df)
    names = [t.name for t in fig.data]
    assert names == ["外国官方", "外国私人"]
    assert all(t.stackgroup == "one" for t in fig.data)


def test_date_axes_keep_tickformat(sample_df):
    """日期轴统一 %Y-%m，且不得被 _format_axis 覆写为 ",.0f"（回归：曾真实发生）。"""
    assert holdings_lines(sample_df, ["42609", "41408"]).layout.xaxis.tickformat == "%Y-%m"
    assert net_flows_by_country(sample_df, ["42609", "41408"], months=12).layout.xaxis.tickformat == "%Y-%m"
    assert decomp_stacked(sample_df, "42609").layout.xaxis.tickformat == "%Y-%m"
    assert composition_official_private(sample_df).layout.xaxis.tickformat == "%Y-%m"
    # 数值轴（排名图 x 轴）仍应补上千分位格式
    assert ranking_bar(ranking(sample_df, top_n=2)).layout.xaxis.tickformat == ",.0f"


def test_country_panel_no_data_raises(sample_df):
    """时间窗内无数据时给出明确错误（与其他工厂的跳过策略不同：面板为单国专图）。"""
    empty = sample_df[sample_df["country"] != "42609"]
    with pytest.raises(RuntimeError, match="无数据"):
        country_panel(empty, "42609")


def test_country_panel(sample_df):
    fig = country_panel(sample_df, "42609", years=10)
    # 上：持仓线 + 端点标记；下：月度净交易柱
    assert [t.type for t in fig.data] == ["scatter", "scatter", "bar"]
    texts = "".join(a.text for a in fig.layout.annotations)
    assert "持仓（亿美元）" in texts
    assert "红=增持，蓝=减持" in texts
    # 下排 y 轴对称（±1.18 × 最大净交易）
    rng = fig.layout.yaxis2.range
    assert rng[0] == -rng[1]


def test_country_card_builds_without_crash(sample_df):
    fig = country_card(country_profile(sample_df, "42609"))
    assert len(fig.data) >= 4  # sparkline + 端点 + 3 段堆叠条


def test_build_markdown_contains_key_numbers(sample_df):
    p = country_profile(sample_df, "42609")
    md = build_markdown("日本", p)
    assert f"{p['pos']:,.0f}" in md
    assert "净交易" in md and "估值变化" in md and "其他变化" in md
    # 纯文字摘要：不引用任何图片文件（图片另行下载 PNG）
    assert ".png" not in md
