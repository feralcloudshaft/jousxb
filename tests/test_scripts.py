"""入口脚本错误路径测试（离线，不依赖网络与本地缓存）。

首次运行（缓存缺失）时应输出干净的错误提示与退出码 1，
而不是抛裸 traceback——发行体验的一部分。
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import check_data
import export_gallery


def _missing_cache():
    raise RuntimeError("缺少缓存文件 X.csv，请先运行：python scripts/update_data.py")


def test_check_data_missing_cache_returns_1(monkeypatch):
    monkeypatch.setattr(check_data, "load_dataset", _missing_cache)
    assert check_data.main() == 1


def test_export_gallery_missing_cache_returns_1(tmp_path, monkeypatch):
    monkeypatch.setattr(export_gallery.config, "EXPORT_DIR", tmp_path)
    monkeypatch.setattr(export_gallery, "load_dataset", _missing_cache)
    assert export_gallery.main() == 1
