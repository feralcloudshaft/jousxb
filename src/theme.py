# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""视觉设计系统：色板、字体与 plotly 模板（亮 / 暗两套）。

风格定位为财经编辑风——克制、留白，数据是唯一主角。
色板取自 dataviz 参考规范中已通过 CVD 与对比度校验的默认值，
并与作者另一项目 TIC-Table1-Analysis 保持一致（同一色板来源、
同一 12 国固定配色、同一「红=增持 / 蓝=减持」符号惯例）。

对比度约定（WCAG）：文字与墨色均 ≥3:1；国家固定色中比利时黄
(#eda100 2.11)、台湾青蓝 (#17BECF 2.20)、法国品红 (#e87ba4 2.62)、
加拿大青 (#1baf7a 2.74)、香港青绿 (#2FA38F 3.03) 在亮面低于 3:1——
按参考色板的 relief 规则处理（配合直接标注与图例使用，不以颜色单独表意），
该组色值已在参考项目实际发布使用，为保证两仓库颜色语言一致不做调深。

约定：标准图表经由 fig_base() 取得底盘，保证标题 / 副标题 / 脚注 /
单位 / 网格在全项目一致；卡片与双面板两个豁免的说明见 charts.py 各工厂 docstring。
"""
from __future__ import annotations

import plotly.graph_objects as go

MODE_LIGHT, MODE_DARK = "light", "dark"

# ---------------------------------------------------------------------------
# 表面与墨色
# ---------------------------------------------------------------------------
SURFACE = {MODE_LIGHT: "#fcfcfb", MODE_DARK: "#1a1a19"}     # 绘图区表面
PAGE = {MODE_LIGHT: "#f9f9f7", MODE_DARK: "#0d0d0d"}        # 页面底色
INK = {
    MODE_LIGHT: {"primary": "#0b0b0b", "secondary": "#52514e", "muted": "#898781"},
    MODE_DARK: {"primary": "#ffffff", "secondary": "#c3c2b7", "muted": "#898781"},
}
GRID = {MODE_LIGHT: "#e1e0d9", MODE_DARK: "#2c2c2a"}        # 细网格线
BASELINE = {MODE_LIGHT: "#c3c2b7", MODE_DARK: "#383835"}    # 零线 / 轴线

# ---------------------------------------------------------------------------
# 分解三色：持仓变化 = 净交易 + 估值变化 + 其他变化
# ---------------------------------------------------------------------------
DECOMPOSITION = {
    "净交易":   {MODE_LIGHT: "#2a78d6", MODE_DARK: "#3987e5"},   # 蓝：真实买卖
    "估值变化": {MODE_LIGHT: "#eb6834", MODE_DARK: "#d95926"},   # 橙：价格重估
    "其他变化": {MODE_LIGHT: "#8a8a85", MODE_DARK: "#c3c2b7"},   # 灰：残差项
}
DECOMP_KEYS = ("净交易", "估值变化", "其他变化")

# 基础 8 色槽：相邻色对已通过 CVD / 正常视力校验（参考色板默认顺序）
CATEGORICAL = {
    MODE_LIGHT: ["#2a78d6", "#eb6834", "#1baf7a", "#eda100",
                 "#e87ba4", "#008300", "#4a3aa7", "#B82525"],
    MODE_DARK: ["#3987e5", "#d95926", "#199e70", "#c98500",
                "#d55181", "#008300", "#9085e9", "#cd2929"],
}

# 12 国固定配色：颜色跟随实体，同一国家在所有图表中永远同色。
# 前 8 国 = 基础色槽；后 4 国 = 参考项目沿相邻顺序再校验过的扩展色。
# 暗色值为同色相提亮步进（暗面 ≥3:1，已在本机复核）。
COUNTRY_FIXED = {
    "42609": {"light": "#2a78d6", "dark": "#3987e5"},   # 日本
    "13005": {"light": "#eb6834", "dark": "#d95926"},   # 英国
    "29998": {"light": "#1baf7a", "dark": "#199e70"},   # 加拿大
    "10251": {"light": "#eda100", "dark": "#c98500"},   # 比利时
    "10804": {"light": "#e87ba4", "dark": "#d55181"},   # 法国
    "11703": {"light": "#008300", "dark": "#008300"},   # 卢森堡
    "36137": {"light": "#4a3aa7", "dark": "#9085e9"},   # 开曼群岛
    "41408": {"light": "#B82525", "dark": "#cd2929"},   # 中国（深红）
    "46302": {"light": "#17BECF", "dark": "#18c2d4"},   # 台湾
    "46019": {"light": "#A6603B", "dark": "#aa623c"},   # 新加坡
    "11401": {"light": "#9467BD", "dark": "#976bbf"},   # 爱尔兰
    "42005": {"light": "#2FA38F", "dark": "#30a792"},   # 中国香港
}

# 前 8 国在基础色槽中的索引（用于兜底国家避让固定色），扩展 4 国不占基础槽
COUNTRY_FIXED_BASE_SLOT = {
    code: i for i, code in enumerate(
        ("42609", "13005", "29998", "10251", "10804", "11703", "36137", "41408")
    )
}

# 未进入固定配色的国家兜底色（与参考项目一致的弱化灰）
GRAY_FALLBACK = {MODE_LIGHT: "#b3b1a8", MODE_DARK: "#8a8a85"}

# 涨跌色（必须伴随 +/− 符号与箭头使用，不单靠颜色表意）。
# 红=增持/上升、蓝=减持/下降：中文市场惯例，与作者 TIC-Table1-Analysis 项目
# 一致；两模式对比度均 ≥3:1（红亮 6.14 / 暗 3.27，蓝亮 4.30 / 暗 4.79）。
DELTA_UP = {MODE_LIGHT: "#B82525", MODE_DARK: "#cd2929"}
DELTA_DOWN = {MODE_LIGHT: "#2a78d6", MODE_DARK: "#3987e5"}

# 官方 / 私人构成的固定两色（相邻色对已校验）
OFFICIAL_COLOR = {MODE_LIGHT: "#2a78d6", MODE_DARK: "#3987e5"}    # 官方：蓝
PRIVATE_COLOR = {MODE_LIGHT: "#eb6834", MODE_DARK: "#d95926"}     # 私人：橙

# 单系列主色（单国面板持仓线、卡片端点）与 sparkline 弱化色
SERIES_MAIN = {MODE_LIGHT: "#2a78d6", MODE_DARK: "#3987e5"}
SERIES_MUTED = {MODE_LIGHT: "#9ec5f4", MODE_DARK: "#256abf"}

# ---------------------------------------------------------------------------
# 字体
# ---------------------------------------------------------------------------
# 静态导出（kaleido）走 Windows 雅黑；浏览器渲染时按序回退。
FONT_STACK = '"Segoe UI", "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", sans-serif'

FOOTNOTE_DEFAULT = "数据源：美国财政部 TIC · FRED CSLT"

# ---------------------------------------------------------------------------
# 模板与底盘
# ---------------------------------------------------------------------------
# 边距常量同时被模板与 edge_offset 使用：修改后必须重新像素校验贴边效果
_TOP_MARGIN = 64
_BOTTOM_MARGIN = 48
_EDGE_TOP_PX = 40
_EDGE_BOTTOM_PX = 49


def _make_template(mode: str) -> go.layout.Template:
    """构建统一 plotly 模板：字体、表面、网格、hover 样式。"""
    layout = go.Layout(
        font=dict(family=FONT_STACK, color=INK[mode]["primary"], size=12),
        paper_bgcolor=PAGE[mode],
        plot_bgcolor=SURFACE[mode],
        hoverlabel=dict(
            bgcolor=SURFACE[mode],
            bordercolor=BASELINE[mode],
            font=dict(family=FONT_STACK, color=INK[mode]["primary"], size=12),
        ),
        xaxis=dict(
            gridcolor=GRID[mode], zerolinecolor=BASELINE[mode],
            zerolinewidth=1, linecolor=BASELINE[mode], linewidth=1,
        ),
        yaxis=dict(
            gridcolor=GRID[mode], zerolinecolor=BASELINE[mode],
            zerolinewidth=1, linecolor=BASELINE[mode], linewidth=1,
        ),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(size=11, color=INK[mode]["secondary"]),
            orientation="h", yanchor="top", y=0.94, x=1.0, xanchor="right",
        ),
        margin=dict(t=_TOP_MARGIN, b=_BOTTOM_MARGIN, l=76, r=24),
    )
    return go.layout.Template(layout=layout)


TEMPLATES = {MODE_LIGHT: _make_template(MODE_LIGHT), MODE_DARK: _make_template(MODE_DARK)}


def edge_offset(height: int, *, top: bool = True) -> float:
    """文字贴住画布边缘的 paper 坐标（标题/副题用 top=True，脚注用 top=False）。

    plotly 的 paper 坐标实际映射到绘图区：y=1 即绘图区顶部。要让文字进入
    上/下边距区并紧贴图片边缘，需把坐标推出 [0,1]。像素级校准（t=64/b=48、
    标题 16px/脚注 10px 字体）：
      上缘：y = 1 + 40 / (H−t−b)   → 标题墨迹顶距图片上边缘 2~4px，字形完整
      下缘：y = −49 / (H−t−b)      → 脚注墨迹底距图片下边缘 2~3px，字形完整
    溢出过大会触发 plotly 的钳制弹回绘图区（字形半截或整体内缩），过小则
    文字落回图片内部；40/49 两值在实测图高 300~560 范围内稳定。
    """
    plot_h = height - _TOP_MARGIN - _BOTTOM_MARGIN
    px = _EDGE_TOP_PX if top else _EDGE_BOTTOM_PX
    return px / plot_h


def fig_base(
    mode: str = MODE_LIGHT,
    *,
    title: str,
    subtitle: str,
    footnote: str = FOOTNOTE_DEFAULT,
    height: int = 420,
) -> go.Figure:
    """返回带统一 chrome 的空图：主标题、副标题（口径/截至）、脚注（数据源）。

    布局约定：标题贴顶部左缘、副标题贴顶部右缘（同一行）、脚注贴底部左缘；
    所有图表工厂必须以此为基础叠加数据，保证全项目视觉一致。
    """
    edge = edge_offset(height)
    fig = go.Figure(layout_template=TEMPLATES[mode])
    fig.update_layout(
        height=height,
        annotations=[
            dict(
                text=f"<b>{title}</b>", x=0.004, y=1 + edge, xref="paper", yref="paper",
                xanchor="left", yanchor="bottom", showarrow=False,
                font=dict(size=16, color=INK[mode]["primary"], family=FONT_STACK),
            ),
            dict(
                text=subtitle, x=0.996, y=1 + edge, xref="paper", yref="paper",
                xanchor="right", yanchor="bottom", showarrow=False,
                font=dict(size=11, color=INK[mode]["secondary"], family=FONT_STACK),
            ),
            dict(
                text=footnote, x=0.004, y=-edge_offset(height, top=False),
                xref="paper", yref="paper",
                xanchor="left", yanchor="bottom", showarrow=False,
                font=dict(size=10, color=INK[mode]["muted"], family=FONT_STACK),
            ),
        ],
    )
    return fig


def format_amount(value: float, decimals: int = 0) -> str:
    """千分位格式化金额（亿美元）。"""
    return f"{value:,.{decimals}f}"
