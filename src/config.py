# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""项目全局配置：国家注册表、数据源与路径。

所有常量集中于此，其余模块只引用、不重复定义。
"""
from __future__ import annotations

from pathlib import Path

# ---------------------------------------------------------------------------
# 路径
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = PROJECT_ROOT / "data" / "cache"   # 原始 CSV 缓存
EXPORT_DIR = PROJECT_ROOT / "output"          # 全部产出：14 张图 + 1 张清洗数据表

# ---------------------------------------------------------------------------
# 数据源（FRED CSLT 系列，无需 API key）
# ---------------------------------------------------------------------------
FRED_CSV_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
HTTP_TIMEOUT = 30        # 单次请求超时（秒）
HTTP_RETRIES = 2         # 失败重试次数
REQUEST_INTERVAL = 0.5   # 连续请求间隔（秒）

# CSLT 系列命名族（FORLTTREAS = Foreign Long-Term Treasury）
SERIES_PREFIX = {
    "pos": "FORLTTREASPOS",     # 持仓（市值）
    "net": "FORLTTREASNET",     # 净交易（净买入为正）
    "valchg": "FORLTTREASVALCHG",  # 估值变化
}

# ---------------------------------------------------------------------------
# 国家注册表
# ---------------------------------------------------------------------------
# code 为 FRED CSLT 国家代码；color 为固定配色（12 国，见 theme.COUNTRY_FIXED，
# 与作者 TIC-Table1-Analysis 项目完全一致）。颜色跟随实体而非排序：
# 同一国家在所有图表中永远同色。无 color 的国家由 charts.resolve_slots()
# 分配空闲基础色槽，保证同一图内可区分。
COUNTRIES: dict[str, dict[str, str]] = {
    "42609": {"name_cn": "日本",       "name_en": "Japan",           "color": "#2a78d6"},
    "41408": {"name_cn": "中国",       "name_en": "China, Mainland", "color": "#B82525"},
    "13005": {"name_cn": "英国",       "name_en": "United Kingdom",  "color": "#eb6834"},
    "36137": {"name_cn": "开曼群岛",   "name_en": "Cayman Islands",  "color": "#4a3aa7"},
    "29998": {"name_cn": "加拿大",     "name_en": "Canada",          "color": "#1baf7a"},
    "10251": {"name_cn": "比利时",     "name_en": "Belgium",         "color": "#eda100"},
    "11703": {"name_cn": "卢森堡",     "name_en": "Luxembourg",      "color": "#008300"},
    "11401": {"name_cn": "爱尔兰",     "name_en": "Ireland",         "color": "#9467BD"},
    "12688": {"name_cn": "瑞士",       "name_en": "Switzerland"},
    "10804": {"name_cn": "法国",       "name_en": "France",          "color": "#e87ba4"},
    "11002": {"name_cn": "德国",       "name_en": "Germany"},
    "42005": {"name_cn": "中国香港",   "name_en": "Hong Kong",       "color": "#2FA38F"},
    "46302": {"name_cn": "中国台湾",   "name_en": "Taiwan",          "color": "#17BECF"},
    "42102": {"name_cn": "印度",       "name_en": "India"},
    "30309": {"name_cn": "巴西",       "name_en": "Brazil"},
    "46019": {"name_cn": "新加坡",     "name_en": "Singapore",       "color": "#A6603B"},
    "43001": {"name_cn": "韩国",       "name_en": "Korea, South"},
    "45608": {"name_cn": "沙特阿拉伯", "name_en": "Saudi Arabia"},
}

# 聚合系列：不参与国家排名，用于总览、占比与构成分析
AGGREGATES: dict[str, dict[str, str]] = {
    "69995": {"name_cn": "全部外国", "name_en": "All Countries"},
    "99990": {"name_cn": "外国官方", "name_en": "Foreign Official"},
    "99991": {"name_cn": "外国私人", "name_en": "Foreign Non-Official"},
}

# 聚合系列的语义键（避免在业务代码中散落硬编码）
AGG_ALL = "69995"       # 全部外国
AGG_OFFICIAL = "99990"  # 外国官方
AGG_PRIVATE = "99991"   # 外国私人

# ---------------------------------------------------------------------------
# 分析参数
# ---------------------------------------------------------------------------
WINDOW_MONTHS = 12                            # 滚动分解窗口（月）
DEEP_DIVE_COUNTRIES = ("42609", "41408")       # 深度卡片：日本 / 中国
MAX_LINE_SERIES = 8                            # 多国图最多国家数（色槽上限）

# 单位换算：原始数据为百万美元，展示统一用「亿美元」
USD_PER_100M = 100.0
