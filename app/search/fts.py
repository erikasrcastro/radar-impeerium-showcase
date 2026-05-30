from app.core.logger import logger
from app.db.sqlite import db_connection


def rebuild_fts_index() -> dict:
    with db_connection() as conn:
        conn.execute("DROP TABLE IF EXISTS inpi_marks_fts;")

        conn.execute(
            """
            CREATE VIRTUAL TABLE inpi_marks_fts
            USING fts5(
                process_number,
                brand_name,
                brand_name_normalized,
                brand_name_phonetic,
                owner_name,
                nice_class,
                status_text,
                content=''
            );
            """
        )

        conn.execute(
            """
            INSERT INTO inpi_marks_fts (
                rowid,
                process_number,
                brand_name,
                brand_name_normalized,
                brand_name_phonetic,
                owner_name,
                nice_class,
                status_text
            )
            SELECT
                id,
                process_number,
                brand_name,
                brand_name_normalized,
                brand_name_phonetic,
                owner_name,
                nice_class,
                status_text
            FROM inpi_marks;
            """
        )

    logger.info("FTS index rebuilt successfully.")
    return {"success": True, "message": "FTS index rebuilt successfully."}