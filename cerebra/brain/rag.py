from __future__ import annotations

import asyncpg


class RAGRetriever:
    def __init__(self, dsn: str, embedding_dim: int = 768) -> None:
        self.dsn = dsn
        self.embedding_dim = embedding_dim
        self.pool: asyncpg.Pool | None = None

    async def initialize(self) -> None:
        self.pool = await asyncpg.create_pool(self.dsn, min_size=1, max_size=5)
        async with self.pool.acquire() as conn:
            await conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
            await conn.execute(
                f"""
                CREATE TABLE IF NOT EXISTS documents (
                    id SERIAL PRIMARY KEY,
                    content TEXT NOT NULL,
                    embedding vector({self.embedding_dim}),
                    metadata JSONB DEFAULT '{{}}'::jsonb,
                    created_at TIMESTAMPTZ DEFAULT NOW()
                )
                """
            )
            await conn.execute(
                """
                CREATE INDEX IF NOT EXISTS docs_embedding_idx
                ON documents USING hnsw (embedding vector_cosine_ops)
                """
            )

    async def retrieve(self, query: str, top_k: int = 3) -> str:
        if not self.pool:
            return ""
        query_embedding = await self._embed(query)
        vector_text = "[" + ",".join(f"{x:.6f}" for x in query_embedding) + "]"
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT content
                FROM documents
                ORDER BY embedding <=> $1::vector
                LIMIT $2
                """,
                vector_text,
                top_k,
            )
        return "\n---\n".join(r["content"] for r in rows)

    async def _embed(self, text: str) -> list[float]:
        # Lightweight deterministic embedding placeholder.
        vec = [0.0] * self.embedding_dim
        if not text:
            return vec
        for i, b in enumerate(text.encode("utf-8")):
            vec[i % self.embedding_dim] += (b / 255.0)
        norm = sum(v * v for v in vec) ** 0.5 or 1.0
        return [v / norm for v in vec]

    async def close(self) -> None:
        if self.pool:
            await self.pool.close()
