# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""数据层：从 FRED 拉取 CSLT 系列、本地缓存、合并为统一长表。

- 原始数据单位：百万美元（FRED 原生口径）
- 缓存：data/cache/<series_id>.csv，内容即 FRED 原始 CSV
- 合并结果长表：date, country, pos, net, valchg

离线时只要缓存存在即可正常使用；缓存缺失会给出明确提示。
"""
from __future__ import annotations

import logging
import os
import time
from pathlib import Path

import pandas as pd
import requests

from src import config

logger = logging.getLogger("tic_cslt.data")

USER_AGENT = "tic-cslt-analyzer/1.0 (open-source data tool)"


def _series_path(series_id: str) -> Path:
    return config.CACHE_DIR / f"{series_id}.csv"


def _read_cache(path: Path, series_id: str) -> pd.DataFrame:
    """读取缓存 CSV，返回 (date, value) 并按日期升序。"""
    df = pd.read_csv(path, parse_dates=["observation_date"])
    df = df.rename(columns={"observation_date": "date", series_id: "value"})
    df = df.dropna(subset=["value"]).sort_values("date").reset_index(drop=True)
    if df.empty:
        raise ValueError(f"缓存文件为空：{path}")
    return df


def fetch_series(series_id: str, *, force: bool = False) -> pd.DataFrame:
    """拉取单个系列（命中缓存直接读盘，force=True 强制重拉）。

    fredgraph.csv 对不存在的系列会返回 HTML 而非 HTTP 错误码，
    因此以首行是否为表头作为有效性校验。
    """
    path = _series_path(series_id)
    if path.exists() and not force:
        return _read_cache(path, series_id)

    config.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    url = config.FRED_CSV_URL.format(series_id=series_id)
    last_err: Exception | None = None
    for attempt in range(config.HTTP_RETRIES + 1):
        try:
            resp = requests.get(url, timeout=config.HTTP_TIMEOUT, headers={"User-Agent": USER_AGENT})
            resp.raise_for_status()
            if not resp.text.startswith("observation_date"):
                raise ValueError(f"响应异常（系列可能不存在）：{series_id}")
            # 原子写入：先落临时文件再替换，避免中断留下半截 CSV 误导后续读取；
            # 写入或替换失败时清理残留临时文件
            tmp = path.with_suffix(".csv.tmp")
            try:
                tmp.write_text(resp.text, encoding="utf-8")
                os.replace(tmp, path)
            except OSError:
                tmp.unlink(missing_ok=True)
                raise
            return _read_cache(path, series_id)
        except (requests.RequestException, ValueError) as err:
            last_err = err
            if attempt < config.HTTP_RETRIES:
                time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"拉取 {series_id} 失败：{last_err}")


def iter_series_ids() -> list[tuple[str, str, str]]:
    """枚举注册表内全部系列：(国家代码, 指标, 系列 ID)。"""
    ids: list[tuple[str, str, str]] = []
    for code in config.COUNTRIES:
        for metric, prefix in config.SERIES_PREFIX.items():
            ids.append((code, metric, f"{prefix}{code}"))
    for code in config.AGGREGATES:
        for metric, prefix in config.SERIES_PREFIX.items():
            ids.append((code, metric, f"{prefix}{code}"))
    return ids


def update_all(*, force: bool = False) -> tuple[int, list[str]]:
    """更新全部系列，返回 (成功数, 失败系列 ID 列表)。

    单点失败不中断整体流程；请求间保留间隔，对 FRED 保持礼貌。
    """
    ids = iter_series_ids()
    total = len(ids)
    failed: list[str] = []
    for idx, (_, _, series_id) in enumerate(ids, start=1):
        try:
            fetch_series(series_id, force=force)
        except RuntimeError as err:
            failed.append(series_id)
            logger.warning("[%d/%d] %s", idx, total, err)
        if idx % 10 == 0:
            logger.info("[%d/%d] 已完成", idx, total)
        if idx < total:
            time.sleep(config.REQUEST_INTERVAL)
    return total - len(failed), failed


def export_clean_csv(df: pd.DataFrame, path: Path) -> None:
    """导出全量清洗数据长表（Excel 友好编码）。

    列：date, country（中文名）, code, pos, net, valchg, other（亿美元，两位小数）。
    other 按恒等式倒轧：Δ持仓 − 净交易 − 估值变化。
    """
    names = {code: meta["name_cn"] for code, meta in config.COUNTRIES.items()}
    names.update({code: meta["name_cn"] for code, meta in config.AGGREGATES.items()})
    g = df.sort_values(["country", "date"]).copy()
    g["dpos"] = g.groupby("country")["pos"].diff()
    g["other"] = g["dpos"] - g["net"] - g["valchg"]
    g = g.dropna(subset=["dpos"])
    out = pd.DataFrame(
        {
            "date": g["date"],
            "country": g["country"].map(names),
            "code": g["country"],
            "pos": (g["pos"] / config.USD_PER_100M).round(2),
            "net": (g["net"] / config.USD_PER_100M).round(2),
            "valchg": (g["valchg"] / config.USD_PER_100M).round(2),
            "other": (g["other"] / config.USD_PER_100M).round(2),
        }
    )
    out.to_csv(path, index=False, encoding="utf-8-sig")


def load_dataset() -> tuple[pd.DataFrame, pd.Timestamp]:
    """合并缓存为长表，返回 (df, 数据截至月)。

    df 列：date, country, pos, net, valchg（单位：百万美元）。
    country 为注册表代码，名称查询走 config.COUNTRIES / config.AGGREGATES。
    持仓序列起始的 0 值段（如中国 2003 年前）会被裁掉。
    """
    frames: list[pd.DataFrame] = []
    for code in list(config.COUNTRIES) + list(config.AGGREGATES):
        cols: dict[str, pd.Series] = {}
        for metric, prefix in config.SERIES_PREFIX.items():
            series_id = f"{prefix}{code}"
            path = _series_path(series_id)
            if not path.exists():
                raise RuntimeError(
                    f"缺少缓存文件 {path.name}，请先运行：python scripts/update_data.py"
                )
            try:
                cols[metric] = _read_cache(path, series_id).set_index("date")["value"]
            except ValueError as err:
                # 损坏/空缓存统一转为 RuntimeError：所有入口（App 侧栏、
                # check_data / gallery / main）都按此类型给出干净提示
                raise RuntimeError(
                    f"缓存文件损坏：{path.name}（{err}），请重新运行 python scripts/update_data.py"
                ) from err
        frame = pd.DataFrame(cols)
        frame["country"] = code
        frames.append(frame.reset_index())

    df = pd.concat(frames, ignore_index=True)
    df = df.dropna(subset=["pos", "net", "valchg"]).sort_values(["country", "date"])

    # 裁掉持仓序列起始的 0 值段（FRED 对无数据月份以 0 填充）
    first_valid = df[df["pos"] > 0].groupby("country")["date"].min().rename("first_valid")
    df = df.merge(first_valid, on="country", how="left")
    df = df[df["date"] >= df["first_valid"]].drop(columns="first_valid")

    df = df.reset_index(drop=True)
    return df, df["date"].max()
