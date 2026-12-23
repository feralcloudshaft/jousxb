# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""配置与系列命名完整性测试。"""
from __future__ import annotations

from src import config, theme
from src.data import iter_series_ids


def test_country_codes_and_fixed_colors():
    """12 个固定配色国家的 color 与 theme.COUNTRY_FIXED 一一对应。"""
    for code, meta in config.COUNTRIES.items():
        assert code.isdigit() and len(code) == 5
        assert meta["name_cn"] and meta["name_en"]
    colored = {code for code, meta in config.COUNTRIES.items() if "color" in meta}
    assert colored == set(theme.COUNTRY_FIXED)
    for code in colored:
        assert config.COUNTRIES[code]["color"] == theme.COUNTRY_FIXED[code]["light"]


def test_series_ids_wellformed():
    """系列 ID 必须形如 FORLTTREAS(POS|NET|VALCHG)<5 位国家代码>。"""
    valid_codes = tuple(config.COUNTRIES) + tuple(config.AGGREGATES)
    for _, _, sid in iter_series_ids():
        assert sid.startswith("FORLTTREAS")
        assert sid.endswith(valid_codes)
        assert sid[10:-5] in ("POS", "NET", "VALCHG")


def test_deep_dive_countries_registered():
    for code in config.DEEP_DIVE_COUNTRIES:
        assert code in config.COUNTRIES


def test_aggregate_keys_registered():
    """语义键必须存在于注册表，防止改注册表时失联。"""
    for key in (config.AGG_ALL, config.AGG_OFFICIAL, config.AGG_PRIVATE):
        assert key in config.AGGREGATES
