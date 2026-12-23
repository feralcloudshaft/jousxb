# free signals: https://194-242-56-10.sslip.io/m/gh
"""图表工厂：排名、走势、分解堆叠柱、净交易构成、官方/私人构成、
单国双面板、深度卡片 + 静态 PNG 导出。

除 country_card 与 country_panel 外（卡片式排版自带数据说明 / 头部，
豁免理由见各自 docstring），全部图表基于 theme.fig_base() 的统一底盘：
标题 → 副标题（口径/截至）→ 图 → 脚注（数据源）。
标记规范遵循 dataviz 参考：细标记（线 2px、柱留白）、端点带表面色描边、
选择性直接标注（只标端点/极值）、文字永远不用系列色。
"""
from __future__ import annotations

# 定向忽略 plotly 对 kaleido 0.2.1 的弃用警告：0.2.1 自带 Chromium、
# 无需本机 Chrome，是「开箱即用」的关键；1.x 需外部 Chrome，暂不采用。
# 注意：plotly 6.x 的警告消息以换行开头，filterwarnings 从消息首字符匹配，
# 模式必须以 \s* 开头，否则永不命中。
import warnings as _warnings
from collections.abc import Sequence
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src import config, theme
from src.analysis import decompose

_warnings.filterwarnings(
    "ignore", message=r"\s*Support for Kaleido versions less than 1\.0\.0.*"
)

M100 = config.USD_PER_100M


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------
def resolve_slots(codes: Sequence[str], mode: str) -> dict[str, str]:
    """国家 → 颜色。

    12 个固定配色国家永远使用其专属色（theme.COUNTRY_FIXED，与参考项目
    一致）；未配色国家按稳定顺序占用空闲的基础色槽。8 个基础色槽有剩余时
    同一图内颜色互不重复；当基础色槽被固定配色国家占满后，其余未配色国家
    以弱化灰兜底（有意为之，与参考项目一致——未进入固定配色的国家不参与
    核心叙事）。
    """
    out: dict[str, str] = {}
    used_base: set[int] = set()
    for code in codes:
        if code in theme.COUNTRY_FIXED:
            out[code] = theme.COUNTRY_FIXED[code][mode]
            slot = theme.COUNTRY_FIXED_BASE_SLOT.get(code)
            if slot is not None:
                used_base.add(slot)
    for code in codes:
        if code in out:
            continue
        free = next((i for i in range(len(theme.CATEGORICAL[mode])) if i not in used_base), None)
        if free is None:
            out[code] = theme.GRAY_FALLBACK[mode]
        else:
            out[code] = theme.CATEGORICAL[mode][free]
            used_base.add(free)
    return out


def _ink(mode: str, role: str) -> str:
    return theme.INK[mode][role]


def _y_title(fig: go.Figure, mode: str, text: str, *, axis: str = "yaxis") -> None:
    """坐标轴标题（弱化墨色小字号，参考项目风格）。"""
    fig.update_layout(
        **{
            axis: dict(
                title=dict(
                    text=text,
                    font=dict(size=11, color=_ink(mode, "secondary"), family=theme.FONT_STACK),
                )
            )
        }
    )


def _subtitle_range(latest: pd.Timestamp, years: int | None) -> str:
    """时间范围副标题文案：10 年 / 20 年 / 全历史。"""
    if years is None:
        return f"全历史 · 截至 {latest:%Y-%m} · 单位：亿美元"
    return f"近 {years} 年 · 截至 {latest:%Y-%m} · 单位：亿美元"


def _format_axis(fig: go.Figure) -> None:
    """坐标轴共性：数值轴补整数千分位刻度、隐藏轴线与点击工具条噪音。

    注意：只补未设置的轴——日期轴在工厂内已设 %Y-%m 格式，
    无条件覆写会把它变成字面量 ",.0f" 标签（真实发生过的 bug）。
    """
    for axis in (fig.layout.xaxis, fig.layout.yaxis):
        if axis.tickformat is None:
            axis.tickformat = ",.0f"
        axis.showline = False
    fig.update_layout(modebar_remove=["lasso2d", "select2d"])


# ---------------------------------------------------------------------------
# 1. 持仓排名
# ---------------------------------------------------------------------------
def ranking_bar(rank: pd.DataFrame, *, mode: str = theme.MODE_LIGHT) -> go.Figure:
    """最新月持仓排名：横向柱 + 柱端数值 + 右列环比 / 同比变动（▲▼ 双色箭头）。

    柱色 = 逐国固定配色（与走势图完全一致，颜色跟国家走、不随排名变化）。
    右列为带列头的两栏：环比（较上月）/ 同比（较去年同期），红▲=增、蓝▼=减。
    """
    latest = rank["date"].max()
    top_n = len(rank)
    colors = resolve_slots(rank["country"].tolist(), mode)

    fig = theme.fig_base(
        mode,
        title="外国持有美国长期国债 · 持仓排名",
        subtitle=f"截至 {latest:%Y-%m} · 单位：亿美元 · 右列：环比 / 同比变动额（红▲=增，蓝▼=减）",
        height=150 + 34 * top_n,
    )
    fig.add_trace(
        go.Bar(
            x=rank["pos"],
            y=rank["name"],
            orientation="h",
            width=0.55,
            marker_color=[colors[c] for c in rank["country"]],
            customdata=rank[["mom", "yoy"]],
            hovertemplate=(
                "持仓 %{x:,.0f} 亿美元<br>"
                "环比 %{customdata[0]:+,.0f} · 同比 %{customdata[1]:+,.0f} 亿美元"
                "<extra></extra>"
            ),
        )
    )

    x_max = float(rank["pos"].max())
    x_mom, x_yoy = x_max * 1.18, x_max * 1.34  # 环比 / 同比两栏的固定列位置
    fig.update_layout(
        barmode="relative",
        yaxis=dict(autorange="reversed", tickfont=dict(size=12)),
        xaxis=dict(range=[0, x_max * 1.5], tickfont=dict(size=13)),
        showlegend=False,
    )
    # 两栏列头（置于最上方国家的上方，弱化墨色）
    for x, label in ((x_mom, "环比"), (x_yoy, "同比")):
        fig.add_annotation(
            x=x, y=rank.iloc[0]["name"], text=label,
            xanchor="left", yshift=28, showarrow=False,
            font=dict(size=10.5, color=_ink(mode, "muted"), family=theme.FONT_STACK),
        )
    # 柱端数值 + 环比/同比两栏（箭头着色、数字用墨色——颜色不单靠色相表意）
    for _, row in rank.iterrows():
        fig.add_annotation(
            x=row["pos"], y=row["name"], text=theme.format_amount(row["pos"]),
            xanchor="left", xshift=8, showarrow=False,
            font=dict(size=12, color=_ink(mode, "primary"), family=theme.FONT_STACK),
        )
        for x, delta in ((x_mom, row["mom"]), (x_yoy, row["yoy"])):
            up = delta >= 0
            fig.add_annotation(
                x=x, y=row["name"],
                text=(
                    f'<span style="color:{theme.DELTA_UP[mode] if up else theme.DELTA_DOWN[mode]}">'
                    f'{"▲" if up else "▼"}</span> {delta:+,.0f}'
                ),
                xanchor="left", showarrow=False,
                font=dict(size=10.5, color=_ink(mode, "secondary"), family=theme.FONT_STACK),
            )
    _format_axis(fig)
    return fig


# ---------------------------------------------------------------------------
# 2. 长周期持仓走势
# ---------------------------------------------------------------------------
def holdings_lines(
    df: pd.DataFrame,
    codes: Sequence[str],
    *,
    mode: str = theme.MODE_LIGHT,
    years: int | None = 10,
    context: str | None = None,
) -> go.Figure:
    """持仓走势：≤4 国时直接端点标注，>4 国退回图例（避免标注碰撞）。

    context 为可选参照系列（如「全部外国」聚合），以弱化虚线绘制在底层。
    """
    latest = df["date"].max()
    start = latest - pd.DateOffset(years=years) if years else df["date"].min()
    colors = resolve_slots(codes, mode)

    fig = theme.fig_base(
        mode,
        title="外国持有美国长期国债 · 持仓走势",
        subtitle=_subtitle_range(latest, years),
        height=470,
    )
    if context:
        grp = df[(df["country"] == context) & (df["date"] >= start)].sort_values("date")
        fig.add_trace(
            go.Scatter(
                x=grp["date"], y=grp["pos"] / M100,
                name=config.AGGREGATES[context]["name_cn"] + "（参照）",
                mode="lines", line=dict(width=1.5, color=_ink(mode, "muted"), dash="dot"),
                hovertemplate="%{y:,.0f} 亿美元<extra>%{fullData.name}</extra>",
            )
        )
    present: list[str] = []  # 时间窗内有数据的国家（缓存不完整时安全跳过）
    for code in codes:
        grp = df[(df["country"] == code) & (df["date"] >= start)].sort_values("date")
        if grp.empty:
            continue
        present.append(code)
        name = config.COUNTRIES[code]["name_cn"]
        fig.add_trace(
            go.Scatter(
                x=grp["date"], y=grp["pos"] / M100, name=name,
                mode="lines", line=dict(width=2, color=colors[code]),
                hovertemplate="%{y:,.0f} 亿美元<extra>%{fullData.name}</extra>",
            )
        )
        # 端点：8px 圆点 + 表面色描边
        last = grp.iloc[-1]
        fig.add_trace(
            go.Scatter(
                x=[last["date"]], y=[last["pos"] / M100], name=name,
                mode="markers", showlegend=False, hoverinfo="skip",
                marker=dict(
                    size=9, color=colors[code],
                    line=dict(width=2, color=theme.SURFACE[mode]),
                ),
            )
        )

    fig.update_layout(
        hovermode="x unified",
        xaxis=dict(tickformat="%Y-%m", dtick="M24", tickfont=dict(size=13)),
        yaxis=dict(tickfont=dict(size=13)),
    )
    _y_title(fig, mode, "持仓（亿美元）")
    # 直接端点标注仅在 ≤4 条线且端点相互分离时启用
    if len(present) <= 4:
        ends = [float(df[df["country"] == c].sort_values("date").iloc[-1]["pos"] / M100) for c in present]
        separated = (max(ends) - min(ends)) / max(ends) >= 0.05 if max(ends) else True
        if separated:
            for code in present:
                grp = df[df["country"] == code].sort_values("date")
                last = grp.iloc[-1]
                fig.add_annotation(
                    x=last["date"], y=last["pos"] / M100,
                    text=f"{config.COUNTRIES[code]['name_cn']} {theme.format_amount(last['pos'] / M100)}",
                    xshift=10, xanchor="left", showarrow=False,
                    font=dict(size=11, color=_ink(mode, "secondary"), family=theme.FONT_STACK),
                )
    _format_axis(fig)
    return fig


# ---------------------------------------------------------------------------
# 3. 持仓变化分解（滚动 12 个月堆叠柱）
# ---------------------------------------------------------------------------
def decomp_stacked(
    df: pd.DataFrame,
    country: str,
    *,
    mode: str = theme.MODE_LIGHT,
    window: int = config.WINDOW_MONTHS,
) -> go.Figure:
    """滚动 12 个月持仓变化三分分解：净交易 / 估值变化 / 其他变化堆叠柱。

    堆叠柱的轮廓即 Δ持仓；正负贡献分列零线上方与下方。
    """
    dec = decompose(df, country, window=window).dropna(subset=["dpos_roll"])
    name = config.COUNTRIES[country]["name_cn"]
    latest = dec["date"].max()
    fig = theme.fig_base(
        mode,
        title=f"{name} · 持仓变化分解（滚动 {window} 个月）",
        subtitle=f"Δ持仓 = 净交易 + 估值变化 + 其他变化 · 截至 {latest:%Y-%m} · 单位：亿美元",
        footnote=theme.FOOTNOTE_DEFAULT + "；「其他变化」含年度调查基准修订（常见于 6 月），可能出现跳变",
        height=470,
    )
    for key in theme.DECOMP_KEYS:
        fig.add_trace(
            go.Bar(
                x=dec["date"], y=dec[f"{_roll_name(key)}"],
                name=key, marker_color=theme.DECOMPOSITION[key][mode],
                # 段间表面色描边：模拟参考项目的 1px 表面间隙，分隔堆叠段
                marker_line=dict(width=1, color=theme.SURFACE[mode]),
                hovertemplate="%{y:+,.0f} 亿美元<extra>%{fullData.name}</extra>",
            )
        )
    fig.update_layout(
        barmode="relative",
        bargap=0.45,
        hovermode="x unified",
        xaxis=dict(tickformat="%Y-%m", dtick="M24", tickfont=dict(size=13)),
        yaxis=dict(tickfont=dict(size=13)),
    )
    _y_title(fig, mode, "变动（亿美元）")
    _format_axis(fig)
    return fig


def _roll_name(key: str) -> str:
    """分解组件中文名 → 滚动列名。"""
    return {"净交易": "net_roll", "估值变化": "valchg_roll", "其他变化": "other_roll"}[key]


# ---------------------------------------------------------------------------
# 4. 深度卡片（中国 / 日本）
# ---------------------------------------------------------------------------
def country_card(profile: dict, *, mode: str = theme.MODE_LIGHT) -> go.Figure:
    """深度卡片：大数字 + 24 个月 sparkline + 过去 12 个月贡献迷你堆叠条。

    本模块的两个 fig_base 豁免之一（另一个是 country_panel）：
    卡片式排版自带数据说明（大数字 + 两行副标 + 底部合计说明），
    无标题/副标题/脚注底盘；数据源说明由所在页面的页脚统一承担。
    """
    name = config.COUNTRIES[profile["country"]]["name_cn"]
    latest = profile["date"]

    fig = make_subplots(
        rows=2, cols=1, row_heights=[0.38, 0.62],
        vertical_spacing=0.06,
        specs=[[{"type": "xy"}], [{"type": "xy"}]],
    )
    fig.update_layout(template=theme.TEMPLATES[mode], height=330)

    # ---- 上排：大数字 + sparkline ----
    fig.add_annotation(
        text=f'<b style="font-size:40px">{theme.format_amount(profile["pos"])}</b>'
             f'<span style="font-size:14px"> 亿美元</span>',
        x=0.02, y=1.12, xref="paper", yref="paper", xanchor="left", yanchor="top",
        showarrow=False, font=dict(family=theme.FONT_STACK, color=_ink(mode, "primary")),
    )
    fig.add_annotation(
        text=f'{name} · 美国长期国债持仓 · 截至 {latest:%Y-%m}'
             f'<br>占全部外国持仓 {profile["share_of_total"]:.1f}%',
        x=0.02, y=0.72, xref="paper", yref="paper", xanchor="left", yanchor="top",
        showarrow=False, font=dict(size=11, color=_ink(mode, "secondary"), family=theme.FONT_STACK),
    )
    hist = profile["pos_history"]
    fig.add_trace(
        go.Scatter(
            x=hist["date"], y=hist["pos"], mode="lines",
            line=dict(width=1.5, color=theme.SERIES_MUTED[mode]),
            hoverinfo="skip", showlegend=False,
        ),
        row=1, col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=[hist["date"].iloc[-1]], y=[hist["pos"].iloc[-1]], mode="markers",
            marker=dict(
                size=9, color=theme.SERIES_MAIN[mode],
                line=dict(width=2, color=theme.SURFACE[mode]),
            ),
            hoverinfo="skip", showlegend=False,
        ),
        row=1, col=1,
    )
    fig.update_xaxes(domain=[0.44, 0.99], visible=False, row=1, col=1)
    fig.update_yaxes(visible=False, row=1, col=1)

    # ---- 下排：过去 12 个月贡献迷你堆叠条 ----
    fig.add_trace(
        go.Bar(
            x=[profile["net_12m"]], y=[name], orientation="h", width=0.4,
            name="净交易", marker_color=theme.DECOMPOSITION["净交易"][mode],
            hovertemplate="净交易 %{x:+,.0f} 亿美元<extra></extra>",
        ),
        row=2, col=1,
    )
    fig.add_trace(
        go.Bar(
            x=[profile["valchg_12m"]], y=[name], orientation="h", width=0.4,
            name="估值变化", marker_color=theme.DECOMPOSITION["估值变化"][mode],
            hovertemplate="估值变化 %{x:+,.0f} 亿美元<extra></extra>",
        ),
        row=2, col=1,
    )
    fig.add_trace(
        go.Bar(
            x=[profile["other_12m"]], y=[name], orientation="h", width=0.4,
            name="其他变化", marker_color=theme.DECOMPOSITION["其他变化"][mode],
            hovertemplate="其他变化 %{x:+,.0f} 亿美元<extra></extra>",
        ),
        row=2, col=1,
    )
    parts = " · ".join(
        f'<span style="color:{theme.DECOMPOSITION[k][mode]}">■</span> '
        f'{k} {profile[f"{_roll_name(k)[:-5]}_12m"]:+,.0f}'
        for k in theme.DECOMP_KEYS
    )
    fig.add_annotation(
        text=f'过去 12 个月持仓变动 <b>{profile["dpos_12m"]:+,.0f}</b> 亿美元　{parts}',
        x=0.02, y=-0.28, xref="paper", yref="paper", xanchor="left", yanchor="top",
        showarrow=False, font=dict(size=11, color=_ink(mode, "secondary"), family=theme.FONT_STACK),
    )
    fig.update_layout(
        barmode="relative",
        xaxis2=dict(tickformat=",.0f", tickfont=dict(size=13)),
        yaxis2=dict(visible=False),
        showlegend=False,
        margin=dict(t=56, b=40, l=24, r=24),
    )
    return fig


# ---------------------------------------------------------------------------
# 5. 月度净交易构成（多国堆叠柱）
# ---------------------------------------------------------------------------
def net_flows_by_country(
    df: pd.DataFrame,
    codes: Sequence[str],
    *,
    mode: str = theme.MODE_LIGHT,
    months: int = 24,
) -> go.Figure:
    """主要国家月度净交易构成：近 N 个月堆叠柱，逐国固定色，正负分列零线两侧。"""
    latest = df["date"].max()
    start = latest - pd.DateOffset(months=months - 1)
    colors = resolve_slots(codes, mode)

    fig = theme.fig_base(
        mode,
        title="主要国家月度净交易构成",
        subtitle=f"近 {months} 个月 · 截至 {latest:%Y-%m} · 正值=增持，负值=减持 · 单位：亿美元",
        height=470,
    )
    for code in codes:
        grp = df[(df["country"] == code) & (df["date"] >= start)].sort_values("date")
        if grp.empty:
            continue  # 缓存不完整时安全跳过
        fig.add_trace(
            go.Bar(
                x=grp["date"], y=grp["net"] / M100,
                name=config.COUNTRIES[code]["name_cn"],
                marker_color=colors[code],
                marker_line=dict(width=1, color=theme.SURFACE[mode]),
                hovertemplate="%{y:+,.0f} 亿美元<extra>%{fullData.name}</extra>",
            )
        )
    fig.update_layout(
        barmode="relative",
        bargap=0.35,
        hovermode="x unified",
        xaxis=dict(tickformat="%Y-%m", dtick="M6", tickfont=dict(size=13)),
        yaxis=dict(tickfont=dict(size=13)),
    )
    _y_title(fig, mode, "净交易（亿美元）")
    _format_axis(fig)
    return fig


# ---------------------------------------------------------------------------
# 6. 官方 / 私人持仓构成（堆叠面积）
# ---------------------------------------------------------------------------
def composition_official_private(
    df: pd.DataFrame,
    *,
    mode: str = theme.MODE_LIGHT,
    years: int | None = None,
) -> go.Figure:
    """外国官方 vs 外国私人持有美国长期国债的构成（堆叠面积）。"""
    latest = df["date"].max()
    start = latest - pd.DateOffset(years=years) if years else df["date"].min()
    range_note = (
        f"全历史 · 截至 {latest:%Y-%m}" if years is None
        else f"近 {years} 年 · 截至 {latest:%Y-%m}"
    )

    fig = theme.fig_base(
        mode,
        title="外国官方与私人持仓构成",
        subtitle=f"{range_note} · 单位：亿美元",
        footnote=theme.FOOTNOTE_DEFAULT + "；官方与私人合计与「全部外国」存在小额口径差",
        height=470,
    )
    for code, label, color in (
        (config.AGG_OFFICIAL, "外国官方", theme.OFFICIAL_COLOR[mode]),
        (config.AGG_PRIVATE, "外国私人", theme.PRIVATE_COLOR[mode]),
    ):
        grp = df[(df["country"] == code) & (df["date"] >= start)].sort_values("date")
        fig.add_trace(
            go.Scatter(
                x=grp["date"], y=grp["pos"] / M100, name=label,
                mode="lines", stackgroup="one", fill="tonexty",
                line=dict(width=1, color=color), fillcolor=color,
                hovertemplate="%{y:,.0f} 亿美元<extra>%{fullData.name}</extra>",
            )
        )
    fig.update_layout(
        hovermode="x unified",
        xaxis=dict(tickformat="%Y-%m", dtick="M60", tickfont=dict(size=13)),
        yaxis=dict(tickfont=dict(size=13)),
    )
    _y_title(fig, mode, "持仓（亿美元）")
    _format_axis(fig)
    return fig


# ---------------------------------------------------------------------------
# 7. 单国双面板（持仓 + 月度净交易，共享 x 轴）
# ---------------------------------------------------------------------------
def country_panel(
    df: pd.DataFrame,
    country: str,
    *,
    mode: str = theme.MODE_LIGHT,
    years: int | None = 10,
) -> go.Figure:
    """单国双面板：上=持仓走势，下=月度净交易（红=增持 / 蓝=减持），共享 x 轴。

    面板标题置于绘图区内左上角（参考项目样式）；years=None 表示全历史。
    """
    name = config.COUNTRIES[country]["name_cn"]
    latest = df["date"].max()
    start = latest - pd.DateOffset(years=years) if years else df["date"].min()
    range_note = "全历史" if years is None else f"近 {years} 年"
    g = df[df["country"] == country].sort_values("date")
    g = g[g["date"] >= start]
    if g.empty:
        raise RuntimeError(f"国家 {country} 在时间窗内无数据，无法生成面板")

    fig = make_subplots(
        rows=2, cols=1, shared_xaxes=True,
        row_heights=[0.58, 0.42], vertical_spacing=0.06,
    )
    edge = theme.edge_offset(560)
    edge_bot = theme.edge_offset(560, top=False)
    fig.update_layout(
        template=theme.TEMPLATES[mode],
        height=560,
        margin=dict(t=64, b=48, l=76, r=24),
        annotations=[  # 头部（与 fig_base 同一几何约定：标题贴顶左、副标题贴顶右、脚注贴底左）
            dict(
                text=f"<b>{name} · 美国长期国债持仓与月度净交易</b>", x=0.004, y=1 + edge, xref="paper", yref="paper",
                xanchor="left", yanchor="bottom", showarrow=False,
                font=dict(size=16, color=_ink(mode, "primary"), family=theme.FONT_STACK),
            ),
            dict(
                text=f"{range_note} · 截至 {latest:%Y-%m} · 上下双面板共享时间轴", x=0.996, y=1 + edge, xref="paper", yref="paper",
                xanchor="right", yanchor="bottom", showarrow=False,
                font=dict(size=11, color=_ink(mode, "secondary"), family=theme.FONT_STACK),
            ),
            dict(
                text=theme.FOOTNOTE_DEFAULT, x=0.004, y=-edge_bot, xref="paper", yref="paper",
                xanchor="left", yanchor="bottom", showarrow=False,
                font=dict(size=10, color=_ink(mode, "muted"), family=theme.FONT_STACK),
            ),
        ],
    )

    # ---- 上：持仓走势（单系列，无需图例） ----
    fig.add_trace(
        go.Scatter(
            x=g["date"], y=g["pos"] / M100, name=name, mode="lines",
            line=dict(width=2, color=theme.SERIES_MAIN[mode]),
            hovertemplate="%{y:,.0f} 亿美元<extra></extra>",
        ),
        row=1, col=1,
    )
    last = g.iloc[-1]
    fig.add_trace(
        go.Scatter(
            x=[last["date"]], y=[last["pos"] / M100], mode="markers",
            showlegend=False, hoverinfo="skip",
            marker=dict(size=9, color=theme.SERIES_MAIN[mode],
                        line=dict(width=2, color=theme.SURFACE[mode])),
        ),
        row=1, col=1,
    )
    fig.add_annotation(
        x=last["date"], y=last["pos"] / M100,
        text=f"{theme.format_amount(last['pos'] / M100)} 亿美元",
        xshift=10, xanchor="left", showarrow=False, row=1, col=1,
        font=dict(size=11, color=_ink(mode, "secondary"), family=theme.FONT_STACK),
    )
    fig.update_yaxes(range=[0, float(g["pos"].max() / M100) * 1.18], row=1, col=1)

    # ---- 下：月度净交易（红=增持，蓝=减持） ----
    nets = (g["net"] / M100).tolist()
    fig.add_trace(
        go.Bar(
            x=g["date"], y=nets, name="月度净交易", showlegend=False,
            marker_color=[theme.DELTA_UP[mode] if v >= 0 else theme.DELTA_DOWN[mode] for v in nets],
            marker_line=dict(width=1, color=theme.SURFACE[mode]),
            hovertemplate="%{y:+,.0f} 亿美元<extra>月度净交易</extra>",
        ),
        row=2, col=1,
    )
    span = max(abs(min(nets)), abs(max(nets))) * 1.18 if nets else 1.0
    fig.update_yaxes(range=[-span, span], row=2, col=1)

    # ---- 面板内标题（绘图区左上角） ----
    fig.add_annotation(
        text="持仓（亿美元）", x=0.008, y=0.97, xref="x domain", yref="y domain",
        xanchor="left", yanchor="top", showarrow=False, row=1, col=1,
        font=dict(size=10, color=_ink(mode, "secondary"), family=theme.FONT_STACK),
    )
    fig.add_annotation(
        text="月度净交易（亿美元）· 红=增持，蓝=减持", x=0.008, y=0.97,
        xref="x domain", yref="y domain", xanchor="left", yanchor="top",
        showarrow=False, row=2, col=1,
        font=dict(size=10, color=_ink(mode, "secondary"), family=theme.FONT_STACK),
    )

    # ---- 坐标轴 ----
    fig.update_xaxes(tickformat="%Y-%m", dtick="M12", tickfont=dict(size=13), row=2, col=1)
    fig.update_yaxes(tickformat=",.0f", tickfont=dict(size=13), row=1, col=1)
    fig.update_yaxes(tickformat=",.0f", tickfont=dict(size=13), row=2, col=1)
    fig.update_layout(hovermode="x unified", showlegend=False)
    return fig


# ---------------------------------------------------------------------------
# 静态导出
# ---------------------------------------------------------------------------
def export_png(
    fig: go.Figure,
    path: str | Path,
    *,
    width: int = 1400,
    height: int | None = None,
    scale: int = 2,
) -> None:
    """导出高质量静态 PNG（文章配图用，kaleido 渲染，@2x）。"""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.write_image(str(out), width=width, height=height, scale=scale)
