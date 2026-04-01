from __future__ import annotations

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT_DIR = ROOT / "cerebra"
# 将源码目录插入模块搜索路径，避免依赖安装前导入失败。
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from memory.db import DBPool
from config.settings import Settings


async def main() -> None:
    # 读取统一配置并执行幂等迁移。
    settings = Settings()
    db = DBPool(settings.postgres_dsn)
    await db.connect()
    await db.migrate()
    await db.close()
    print("database initialized")


if __name__ == "__main__":
    asyncio.run(main())
