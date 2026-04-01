from __future__ import annotations

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT_DIR = ROOT / "cerebra"
# 将源码目录插入模块搜索路径，支持直接从仓库根运行脚本。
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from brain.rag import RAGRetriever
from config.settings import Settings


async def main(file_path: Path) -> None:
    # 读取文本文件后按空行切分，逐块入库为 RAG 文档。
    settings = Settings()
    rag = RAGRetriever(settings.postgres_dsn, embedding_dim=settings.rag_embedding_dim)
    await rag.initialize()

    content = file_path.read_text(encoding="utf-8")
    chunks = [s.strip() for s in content.split("\n\n") if s.strip()]

    for chunk in chunks:
        emb = await rag._embed(chunk)
        vector = "[" + ",".join(f"{x:.6f}" for x in emb) + "]"
        async with rag.pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO documents(content, embedding, metadata) VALUES($1, $2::vector, '{}'::jsonb)",
                chunk,
                vector,
            )
    await rag.close()
    print(f"ingested {len(chunks)} chunks")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: python bin/ingest_docs.py <text-file>")
    asyncio.run(main(Path(sys.argv[1]).resolve()))
