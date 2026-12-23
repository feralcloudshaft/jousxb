# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""数据层单元测试：全部离线，覆盖缓存读写、重试与异常路径。"""
from __future__ import annotations

import pandas as pd
import pytest
import requests

from src import config
from src import data as data_mod
from src.data import _read_cache, fetch_series

SERIES = "FORLTTREASPOS42609"


class FakeResponse:
    """requests.Response 的最小替身。"""

    def __init__(self, text: str, ok: bool = True):
        self.text = text
        self._ok = ok

    def raise_for_status(self):
        if not self._ok:
            raise requests.RequestException("HTTP 500")


def _write_cache(tmp_path, text: str) -> None:
    (tmp_path / f"{SERIES}.csv").write_text(text, encoding="utf-8")


def test_fetch_series_cache_hit(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path)
    _write_cache(
        tmp_path,
        f"observation_date,{SERIES}\n2026-05-01,1049582\n2026-06-01,1046231\n",
    )
    df = fetch_series(SERIES)
    assert list(df["value"]) == [1049582, 1046231]
    assert df["date"].is_monotonic_increasing


def test_fetch_series_download_and_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(config, "HTTP_RETRIES", 0)
    monkeypatch.setattr(
        "src.data.requests.get",
        lambda *a, **k: FakeResponse(f"observation_date,{SERIES}\n2026-06-01,1046231\n"),
    )
    df = fetch_series(SERIES)
    assert df.iloc[0]["value"] == 1046231
    assert (tmp_path / f"{SERIES}.csv").exists()


def test_fetch_series_invalid_response_raises(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(config, "HTTP_RETRIES", 0)
    monkeypatch.setattr("src.data.requests.get", lambda *a, **k: FakeResponse("<html>404</html>"))
    with pytest.raises(RuntimeError, match="失败"):
        fetch_series(SERIES)


def test_read_cache_empty_raises(tmp_path):
    path = tmp_path / "EMPTY.csv"
    path.write_text("observation_date,EMPTY\n", encoding="utf-8")
    with pytest.raises(ValueError, match="为空"):
        _read_cache(path, "EMPTY")


def test_fetch_series_retry_then_success(tmp_path, monkeypatch):
    """前两次请求失败、第三次成功：重试路径返回数据且无残留临时文件。"""
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(config, "HTTP_RETRIES", 2)
    monkeypatch.setattr("src.data.time.sleep", lambda *_: None)
    calls = {"n": 0}

    def flaky(*a, **k):
        calls["n"] += 1
        if calls["n"] <= 2:
            raise requests.ConnectionError("boom")
        return FakeResponse(f"observation_date,{SERIES}\n2026-06-01,1046231\n")

    monkeypatch.setattr("src.data.requests.get", flaky)
    df = fetch_series(SERIES)
    assert df.iloc[0]["value"] == 1046231
    assert calls["n"] == 3
    assert not list(tmp_path.glob("*.tmp"))


def test_fetch_series_replace_failure_cleans_tmp(tmp_path, monkeypatch):
    """os.replace 失败时不残留 .tmp 临时文件。"""
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(config, "HTTP_RETRIES", 0)
    monkeypatch.setattr(
        "src.data.requests.get",
        lambda *a, **k: FakeResponse(f"observation_date,{SERIES}\n2026-06-01,1046231\n"),
    )
    monkeypatch.setattr("src.data.os.replace", lambda *a, **k: (_ for _ in ()).throw(OSError("disk")))
    with pytest.raises(OSError):
        fetch_series(SERIES)
    assert not list(tmp_path.glob("*.tmp"))


def test_export_clean_csv_columns_and_identity(tmp_path, sample_df):
    """清洗数据表：列齐全、中文名、other 与恒等式一致（四舍五入精度内）。"""
    path = tmp_path / "out.csv"
    data_mod.export_clean_csv(sample_df, path)
    out = pd.read_csv(path)
    assert list(out.columns) == ["date", "country", "code", "pos", "net", "valchg", "other"]
    assert {"日本", "中国", "全部外国", "外国官方", "外国私人"} <= set(out["country"])
    g = sample_df.sort_values(["country", "date"])
    dpos = g.groupby("country")["pos"].diff()
    assert out["other"].round(2).equals(
        (dpos.dropna().reset_index(drop=True) / 100 - out["net"] - out["valchg"]).round(2)
    )


def test_load_dataset_corrupt_cache_raises_runtimeerror(tmp_path, monkeypatch):
    """损坏的缓存文件统一转为 RuntimeError：入口层只按此类型给干净提示。"""
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path)
    # 放置占位文件使 load_dataset 走到读取分支（第一个系列：FORLTTREASPOS42609）
    (tmp_path / "FORLTTREASPOS42609.csv").write_text("observation_date,FORLTTREASPOS42609\n", encoding="utf-8")

    def boom(path, series_id):
        raise ValueError("缓存文件为空")

    monkeypatch.setattr(data_mod, "_read_cache", boom)
    with pytest.raises(RuntimeError, match="缓存文件损坏"):
        data_mod.load_dataset()


def test_update_all_partial_failure(tmp_path, monkeypatch):
    """单系列失败不中断整体，返回 (成功数, 失败列表)。"""
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(config, "REQUEST_INTERVAL", 0)

    def stub(series_id, *, force=False):
        if series_id == SERIES:
            raise RuntimeError("boom")

    monkeypatch.setattr(data_mod, "fetch_series", stub)
    total = len(data_mod.iter_series_ids())
    ok, failed = data_mod.update_all()
    assert ok == total - 1
    assert failed == [SERIES]
