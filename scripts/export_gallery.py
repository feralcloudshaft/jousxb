# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""生成全部产出到 output/：14 张图 + 1 张全量清洗数据表（README 与文章配图共用）。

图 2 / 图 3 与单国系列（5_ 面板、6_ 分解）遵循同一固定逻辑：
按最新月持仓排名自动取前 TOP_N 个国家、按持仓从大到小依次编号，
数据驱动、不写死——数据更新后选择自动跟随；掉出前 5 或名次变动的旧文件会被清理。

用法：
    python scripts/export_gallery.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # 使 src 可导入

from src import config
from src.analysis import ranking
from src.charts import (
    composition_official_private,
    country_panel,
    decomp_stacked,
    export_png,
    holdings_lines,
    net_flows_by_country,
    ranking_bar,
)
from src.data import export_clean_csv, load_dataset

TOP_N = 5


def series_filename(prefix: str, code: str, rank: int) -> str:
    """单国系列文件名：<前缀>_<名次>_<英文名>.png（按持仓从大到小依次编号）。"""
    name = re.sub(r"[ ,]+", "_", config.COUNTRIES[code]["name_en"])
    return f"{prefix}_{rank}_{name}.png"


def panel_filename(code: str, rank: int) -> str:
    """单国面板文件名（5_ 系列），如 5_1_Japan.png。"""
    return series_filename("5", code, rank)


def decomp_filename(code: str, rank: int) -> str:
    """持仓变化分解文件名（6_ 系列），如 6_3_China_Mainland.png。"""
    return series_filename("6", code, rank)


def main() -> int:
    config.EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    try:
        df, latest = load_dataset()
    except RuntimeError as err:
        print(f"数据不可用：{err}")
        return 1
    out = config.EXPORT_DIR
    top = ranking(df, top_n=TOP_N)["country"].tolist()
    top_names = " / ".join(config.COUNTRIES[c]["name_cn"] for c in top)
    print(f"数据截至 {latest:%Y-%m}，持仓前 {TOP_N}：{top_names}，生成产出 -> {out}")

    export_png(ranking_bar(ranking(df, top_n=12)), out / "1_top_holdings.png")
    export_png(holdings_lines(df, top, years=10), out / "2_holdings_trend.png")
    export_png(net_flows_by_country(df, top), out / "3_net_flows.png")
    export_png(composition_official_private(df), out / "4_composition.png")
    for rank, code in enumerate(top, start=1):  # 按持仓从大到小依次编号
        export_png(country_panel(df, code), out / panel_filename(code, rank))
        export_png(decomp_stacked(df, code), out / decomp_filename(code, rank))

    export_clean_csv(df, out / "tic_cslt_data.csv")

    # 清理已掉出前 5 或名次变动的旧单国文件（固定逻辑的必然产物：旧选择不残留）
    wanted = {panel_filename(code, rank) for rank, code in enumerate(top, start=1)}
    wanted |= {decomp_filename(code, rank) for rank, code in enumerate(top, start=1)}
    for stale in sorted(list(out.glob("5_*.png")) + list(out.glob("6_*.png"))):
        if stale.name not in wanted:
            stale.unlink()
            print(f"  [清理] {stale.name}（已不在前 {TOP_N}）")

    for f in sorted(out.iterdir()):
        print(f"  - {f.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
