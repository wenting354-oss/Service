from __future__ import annotations

import asyncpg


class VectorStore:
    def __init__(self, pool: asyncpg.Pool, embedding_dim: int) -> None:
        self.pool = pool
        self.embedding_dim = embedding_dim

    async def upsert_document(self, content: str, embedding: list[float], metadata: dict | None = None) -> None:
        vector_text = "[" + ",".join(f"{x:.6f}" for x in embedding) + "]"
        async with self.pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO documents(content, embedding, metadata)
                VALUES($1, $2::vector, COALESCE($3::jsonb, '{}'::jsonb))
                """,
                content,
                vector_text,
                metadata,
            )

    async def search(self, embedding: list[float], top_k: int = 3):
        vector_text = "[" + ",".join(f"{x:.6f}" for x in embedding) + "]"
        async with self.pool.acquire() as conn:
            return await conn.fetch(
                """
                SELECT content, metadata, 1 - (embedding <=> $1::vector) AS similarity
                FROM documents
                ORDER BY embedding <=> $1::vector
                LIMIT $2
                """,
                vector_text,
                top_k,
            )
