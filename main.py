"""一键全流程：更新数据（强制重拉）→ 质量自检 → 生成全部产出（14 图 + 清洗数据表）。

与作者 TIC-Table1-Analysis 项目相同的使用方式：
在 VSCode 中直接运行本文件（或 python main.py），完成后到 output/ 目录取成果。
本入口始终强制重拉最新数据——避免缓存齐全时静默用旧数据出图。
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # 使 src 可导入

from src import config
from src.analysis import quality_check
from src.data import load_dataset, update_all


def main() -> int:
    # 注意：控制台输出只用 GBK 可编码字符（①②③ 与中文），
    # Windows 中文系统默认 GBK 控制台，⚠/✗ 等符号会触发 UnicodeEncodeError
    print("① 更新数据（强制重拉 FRED CSLT，约 1 分钟，无需 API key）…")
    _, failed = update_all(force=True)
    if failed:
        print(f"   [警告] 失败 {len(failed)} 个系列：{', '.join(failed[:5])}")

    print("② 数据质量自检 …")
    try:
        df, latest = load_dataset()
    except RuntimeError as err:
        print(f"   [错误] 数据不完整，请检查网络后重试：{err}")
        return 1
    report = quality_check(df)
    print(f"   数据截至 {latest:%Y-%m} · {report}")
    if report["gaps"] or report["nan"] or report["neg_pos"]:
        print("   [错误] 自检未通过")
        return 1

    print("③ 生成全部产出（14 张图 + 清洗数据表）…")
    from scripts.export_gallery import main as gallery_main

    gallery_main()

    print(f"\n全部完成。产出目录：{config.EXPORT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
