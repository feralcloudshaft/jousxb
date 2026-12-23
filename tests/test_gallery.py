# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""export_gallery 冒烟测试（离线：monkeypatch 数据加载与图片导出）。"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import export_gallery

from src.analysis import ranking


def test_panel_filename_sanitized():
    """单国文件名：名次 + 英文名（去逗号/空格转下划线），按持仓从大到小编号。"""
    assert export_gallery.panel_filename("41408", 3) == "5_3_China_Mainland.png"
    assert export_gallery.panel_filename("13005", 2) == "5_2_United_Kingdom.png"
    assert export_gallery.decomp_filename("36137", 5) == "6_5_Cayman_Islands.png"
    assert export_gallery.decomp_filename("42609", 1) == "6_1_Japan.png"


def test_gallery_outputs_all_files(tmp_path, monkeypatch, sample_df):
    monkeypatch.setattr(export_gallery.config, "EXPORT_DIR", tmp_path)
    monkeypatch.setattr(
        export_gallery, "load_dataset", lambda: (sample_df, pd.Timestamp("2026-01-01"))
    )
    written = []
    monkeypatch.setattr(
        export_gallery, "export_png", lambda fig, path, **kw: written.append(Path(path).name)
    )
    assert export_gallery.main() == 0
    # 全局 4 图 + 前 5（合成数据中仅 2 国）逐一生成的单国面板与分解图
    top = ranking(sample_df, top_n=export_gallery.TOP_N)["country"].tolist()
    per_country = []
    for rank, code in enumerate(top, start=1):
        per_country += [export_gallery.panel_filename(code, rank), export_gallery.decomp_filename(code, rank)]
    expected = [
        "1_top_holdings.png",
        "2_holdings_trend.png",
        "3_net_flows.png",
        "4_composition.png",
        *per_country,
    ]
    assert sorted(written) == sorted(expected)
    # 清洗数据表真实落盘且列齐全
    csv = pd.read_csv(tmp_path / "tic_cslt_data.csv")
    assert list(csv.columns) == ["date", "country", "code", "pos", "net", "valchg", "other"]
    assert {"日本", "中国", "全部外国"} <= set(csv["country"])


def test_gallery_cleans_stale_panels(tmp_path, monkeypatch, sample_df):
    """掉出前 5 的旧面板文件被自动清理。"""
    monkeypatch.setattr(export_gallery.config, "EXPORT_DIR", tmp_path)
    monkeypatch.setattr(
        export_gallery, "load_dataset", lambda: (sample_df, pd.Timestamp("2026-01-01"))
    )
    monkeypatch.setattr(export_gallery, "export_png", lambda fig, path, **kw: None)
    (tmp_path / "5_Cayman_Islands.png").write_bytes(b"stale")  # 开曼不在合成数据前 5
    (tmp_path / "6_Cayman_Islands.png").write_bytes(b"stale")
    assert export_gallery.main() == 0
    assert not (tmp_path / "5_Cayman_Islands.png").exists()
    assert not (tmp_path / "6_Cayman_Islands.png").exists()

