from __future__ import annotations

import asyncpg


class DBPool:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn
        self.pool: asyncpg.Pool | None = None

    async def connect(self) -> asyncpg.Pool:
        self.pool = await asyncpg.create_pool(self.dsn, min_size=1, max_size=10)
        return self.pool

    async def migrate(self) -> None:
        if not self.pool:
            raise RuntimeError("pool is not initialized")
        async with self.pool.acquire() as conn:
            await conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
            await conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    user_id TEXT,
                    started_at TIMESTAMPTZ DEFAULT NOW(),
                    ended_at TIMESTAMPTZ,
                    config JSONB DEFAULT '{}'::jsonb
                )
                """
            )
            await conn.execute(
                """
                CREATE TABLE IF NOT EXISTS episodes (
                    id BIGSERIAL PRIMARY KEY,
                    session_id TEXT,
                    timestamp TIMESTAMPTZ DEFAULT NOW(),
                    perceptions JSONB DEFAULT '[]'::jsonb,
                    actions JSONB DEFAULT '[]'::jsonb,
                    brain_outputs JSONB DEFAULT '[]'::jsonb,
                    latencies JSONB DEFAULT '{}'::jsonb
                )
                """
            )
            await conn.execute(
                """
                CREATE TABLE IF NOT EXISTS module_registry (
                    role_name TEXT PRIMARY KEY,
                    impl_class TEXT NOT NULL,
                    config JSONB DEFAULT '{}'::jsonb,
                    active_since TIMESTAMPTZ DEFAULT NOW()
                )
                """
            )

    async def close(self) -> None:
        if self.pool:
            await self.pool.close()
