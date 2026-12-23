"""一键更新本地数据缓存（FRED 直连，无需 API key）。

用法：
    python scripts/update_data.py            # 仅补齐缺失系列
    python scripts/update_data.py --force    # 强制重拉全部系列
"""
from __future__ import annotations

import argparse
import logging
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # 使 src 可导入

from src import config
from src.data import iter_series_ids, update_all


def main() -> int:
    parser = argparse.ArgumentParser(description="更新 TIC CSLT 数据缓存")
    parser.add_argument("--force", action="store_true", help="忽略本地缓存，强制重新拉取")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logger = logging.getLogger("update_data")

    total = len(iter_series_ids())
    logger.info("开始更新 %d 个系列（FRED CSLT，缓存目录 %s）", total, config.CACHE_DIR)
    t0 = time.time()

    ok, failed = update_all(force=args.force)
    elapsed = time.time() - t0

    if failed:
        logger.error("完成，用时 %.0f 秒；成功 %d，失败 %d：%s", elapsed, ok, len(failed), ", ".join(failed))
        return 1
    logger.info("全部 %d 个系列更新完成，用时 %.0f 秒", ok, elapsed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
