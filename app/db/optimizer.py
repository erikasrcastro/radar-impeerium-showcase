from app.core.logger import logger
from app.db.sqlite import db_connection


def optimize_database() -> dict:
    with db_connection() as conn:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA temp_store=MEMORY;")
        conn.execute("PRAGMA cache_size=-200000;")
        conn.execute("ANALYZE;")
        conn.execute("VACUUM;")

    logger.info("Database optimized successfully.")
    return {"success": True, "message": "Database optimized successfully."}