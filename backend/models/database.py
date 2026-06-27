import aiosqlite
import json
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "seo_jobs.db")


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                url TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL,
                completed_at TEXT,
                result TEXT,
                error TEXT
            )
        """)
        await db.commit()


async def create_job(job_id: str, url: str, created_at: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO jobs (id, url, status, created_at) VALUES (?, ?, 'pending', ?)",
            (job_id, url, created_at)
        )
        await db.commit()


async def update_job_status(job_id: str, status: str, result: dict = None, error: str = None, completed_at: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE jobs SET status=?, result=?, error=?, completed_at=? WHERE id=?",
            (status, json.dumps(result) if result else None, error, completed_at, job_id)
        )
        await db.commit()


async def get_job(job_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)) as cursor:
            row = await cursor.fetchone()
            if row:
                data = dict(row)
                if data.get("result"):
                    data["result"] = json.loads(data["result"])
                return data
    return None
