# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""数据质量自检（可集成 CI）：加载本地缓存并运行 quality_check。

用法：
    python scripts/check_data.py
退出码：0 = 通过；1 = 缓存缺失 / 不完整，或存在月份断档 / 空值 / 负持仓。
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # 使 src 可导入

from src.analysis import quality_check
from src.data import load_dataset


def main() -> int:
    try:
        df, latest = load_dataset()
    except RuntimeError as err:
        print(f"数据不可用：{err}")
        return 1
    report = quality_check(df)
    print(f"数据截至 {latest:%Y-%m} · 自检：{report}")
    if report["gaps"] or report["nan"] or report["neg_pos"]:
        print("自检未通过")
        return 1
    print("自检通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
