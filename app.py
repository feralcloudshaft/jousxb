"""TIC-CSLT-Analyzer · Streamlit 应用入口。

启动：streamlit run app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))  # 使 src 可导入

from src import config, theme
from src.analysis import (
    country_profile,
    decompose,
    quality_check,
    ranking,
)
from src.charts import (
    composition_official_private,
    country_card,
    decomp_stacked,
    holdings_lines,
    net_flows_by_country,
    ranking_bar,
)
from src.data import load_dataset, update_all
from src.report import build_markdown

M100 = config.USD_PER_100M


@st.cache_data(show_spinner="读取本地缓存…")
def get_dataset() -> tuple[pd.DataFrame, pd.Timestamp]:
    return load_dataset()


@st.cache_data(show_spinner=False)
def render_decomp_png(dec_code: str, data_date: pd.Timestamp) -> bytes:
    """分解图 PNG 字节（导出统一亮色）。

    按国家与数据版本缓存——避免每次界面交互都即时渲染（实测约 2 秒/次）。
    """
    df, _ = get_dataset()
    return decomp_stacked(df, dec_code, mode=theme.MODE_LIGHT).to_image(
        format="png", width=1400, scale=2
    )


def country_label(code: str) -> str:
    meta = config.COUNTRIES[code]
    return f"{meta['name_cn']}（{meta['name_en']}）"


def main() -> None:
    st.set_page_config(page_title="TIC-CSLT-Analyzer", layout="wide")

    # ---------------------------------------------------------------- 页头
    st.title("TIC-CSLT-Analyzer")
    st.caption("外国持有美国长期国债 · 抓取 · 清洗 · 分解 · 可视化　｜　数据源：美国财政部 TIC / FRED CSLT")

    # ---------------------------------------------------------------- 侧栏
    with st.sidebar:
        st.subheader("数据")
        try:
            df, latest = get_dataset()
            report = quality_check(df)
            healthy = (
                report["gaps"] == 0 and report["nan"] == 0 and report["neg_pos"] == 0
            )
            if healthy:
                st.success(f"缓存就绪 · 数据截至 {latest:%Y-%m} · 自检通过")
            else:
                st.warning(f"缓存就绪 · 数据截至 {latest:%Y-%m} · 自检异常：{report}")
        except RuntimeError as err:
            df, latest = None, None
            st.warning(str(err))
        if st.button("更新数据（重新拉取 FRED）", width="stretch"):
            with st.spinner("正在拉取全部系列（约 1 分钟）…"):
                ok, failed = update_all(force=True)
            get_dataset.clear()
            # PNG 缓存键为 (国家, 数据截至月)：同月回溯修订时键不变，
            # 必须显式清除，否则下载的是旧图
            render_decomp_png.clear()
            if failed:
                st.error(f"成功 {ok}，失败 {len(failed)}：{', '.join(failed[:5])}")
            else:
                st.success(f"全部 {ok} 个系列更新完成")
            st.rerun()

        st.subheader("显示")
        mode = theme.MODE_DARK if st.radio("图表主题", ["亮色", "暗色"], index=0) == "暗色" else theme.MODE_LIGHT
        time_label = st.radio("时间范围", ["10 年", "20 年", "全历史"], index=0)
        years = {"10 年": 10, "20 年": 20, "全历史": None}[time_label]
        # 默认选择 = 最新持仓前 5（与图册同一套固定逻辑）
        top5_default = list(ranking(df, top_n=5)["country"]) if df is not None else []
        selected = st.multiselect(
            "走势图国家（最多 8 个）",
            options=list(config.COUNTRIES),
            default=top5_default,
            format_func=country_label,
            max_selections=config.MAX_LINE_SERIES,
        )
        dec_code = st.selectbox(
            "分解图国家",
            options=list(config.COUNTRIES),
            index=list(config.COUNTRIES).index(config.DEEP_DIVE_COUNTRIES[0]),
            format_func=country_label,
        )

    if df is None:
        st.info("请先在侧栏点击「更新数据」拉取 FRED CSLT 数据（无需 API key）。")
        return

    # ---------------------------------------------------------------- 总览
    agg = df[df["country"] == config.AGG_ALL].sort_values("date")
    agg_latest = agg.iloc[-1]
    # 聚合数据不足 13 个月时（缓存不完整）放弃同比，而非越界崩溃
    agg_yoy = agg_latest["pos"] - agg.iloc[-13]["pos"] if len(agg) >= 13 else None
    top1 = ranking(df, top_n=1).iloc[0]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(
        "全部外国持仓",
        f"{agg_latest['pos'] / M100:,.0f} 亿美元",
        delta=f"同比 {agg_yoy / M100:+,.0f}" if agg_yoy is not None else None,
        delta_color="off",
    )
    c2.metric("最大持仓国", top1["name"], delta=f"{top1['pos']:,.0f} 亿美元", delta_color="off")
    c3.metric("数据截至", f"{latest:%Y-%m}", delta="CSLT · 长期国债", delta_color="off")
    c4.metric("覆盖国家", f"{len(config.COUNTRIES)} 个", delta="1985 年至今", delta_color="off")

    st.divider()

    # ---------------------------------------------------------------- 排名
    st.subheader("持仓排名")
    top_n = st.slider("显示国家数", min_value=5, max_value=len(config.COUNTRIES), value=12)
    st.plotly_chart(ranking_bar(ranking(df, top_n=top_n), mode=mode), width="stretch")

    # ---------------------------------------------------------------- 走势
    st.subheader("长周期持仓走势")
    st.plotly_chart(
        holdings_lines(df, selected, mode=mode, years=years),
        width="stretch",
    )

    # ---------------------------------------------------------------- 分解
    st.subheader("持仓变化分解")
    st.caption("滚动 12 个月 · Δ持仓 = 净交易 + 估值变化 + 其他变化（「其他变化」含托管重分类与年度调查基准修订）")
    st.plotly_chart(decomp_stacked(df, dec_code, mode=mode), width="stretch")

    # ---------------------------------------------------------------- 净交易构成
    st.subheader("月度净交易构成")
    st.caption("主要国家月度净买入堆叠柱 · 正值=增持，负值=减持")
    flow_codes = st.multiselect(
        "构成图国家（最多 8 个）",
        options=list(config.COUNTRIES),
        default=top5_default,
        format_func=country_label,
        max_selections=config.MAX_LINE_SERIES,
        key="flow_codes",
    )
    if flow_codes:
        st.plotly_chart(net_flows_by_country(df, flow_codes, mode=mode), width="stretch")
    else:
        st.info("请选择至少一个国家。")

    # ---------------------------------------------------------------- 官方/私人构成
    st.subheader("外国官方与私人持仓构成")
    st.plotly_chart(composition_official_private(df, mode=mode), width="stretch")

    # ---------------------------------------------------------------- 深度卡片
    st.subheader("深度卡片 · 日本 / 中国")
    cols = st.columns(2)
    for col, code in zip(cols, config.DEEP_DIVE_COUNTRIES):
        with col:
            st.plotly_chart(country_card(country_profile(df, code), mode=mode), width="stretch")

    # ---------------------------------------------------------------- 导出
    st.subheader("数据导出")
    exp_cols = st.columns(3)
    dec = decompose(df, dec_code)
    with exp_cols[0]:
        st.download_button(
            "下载分解图 PNG（@2x）",
            data=render_decomp_png(dec_code, latest),
            file_name=f"{config.COUNTRIES[dec_code]['name_cn']}_变化分解.png",
            mime="image/png",
            width="stretch",
        )
    with exp_cols[1]:
        st.download_button(
            "下载持仓变化 CSV",
            data=dec.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"{config.COUNTRIES[dec_code]['name_cn']}_持仓变化.csv",
            mime="text/csv",
            width="stretch",
        )
    with exp_cols[2]:
        st.download_button(
            "下载 Markdown 摘要",
            data=build_markdown(
                config.COUNTRIES[dec_code]["name_cn"], country_profile(df, dec_code)
            ).encode("utf-8"),
            file_name=f"{config.COUNTRIES[dec_code]['name_cn']}_摘要.md",
            mime="text/markdown",
            width="stretch",
        )

    st.divider()
    st.caption(
        "数据说明：CSLT（Continuous Securities Long Term）为美国财政部 TIC 与美联储合并发布的月度国别数据，"
        "覆盖原期限 >1 年的长期国债，按市值计。持仓变化 = 净交易 + 估值变化 + 其他变化。"
        "本项目仅供研究参考，不构成投资建议。"
    )


if __name__ == "__main__":
    # 裸运行引导：在 VSCode / 终端直接运行本文件时，自动以 Streamlit 服务方式
    # 启动（等价 streamlit run app.py），浏览器将自动打开；
    # 已在 Streamlit 运行时中（streamlit run / run.bat）则正常执行 main()。
    if not st.runtime.exists():
        import subprocess

        print("正在以 Streamlit 方式启动 TIC-CSLT-Analyzer（浏览器将自动打开，Ctrl+C 退出）…")
        sys.exit(subprocess.call([sys.executable, "-m", "streamlit", "run", str(Path(__file__).resolve())]))
    main()
