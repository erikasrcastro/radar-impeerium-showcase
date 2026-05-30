from app.db.sqlite import db_connection


def dict_rows(cursor) -> list[dict]:
    return [dict(row) for row in cursor.fetchall()]


def execute(sql: str, params: tuple = ()) -> None:
    with db_connection() as conn:
        conn.execute(sql, params)


def fetch_one(sql: str, params: tuple = ()) -> dict | None:
    with db_connection() as conn:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        return dict(row) if row else None


def fetch_all(sql: str, params: tuple = ()) -> list[dict]:
    with db_connection() as conn:
        cur = conn.execute(sql, params)
        return dict_rows(cur)


def count_table(table_name: str) -> int:
    allowed = {
        "inpi_marks",
        "watched_processes",
        "dispatch_events",
        "consultations",
        "consultation_results",
        "import_runs",
        "process_events",
        "alerts",
        "watched_brands",
        "collision_events",
        "watched_companies",
        "competitor_events",
    }

    if table_name not in allowed:
        raise ValueError("Tabela não permitida.")

    row = fetch_one(
        f"SELECT COUNT(*) AS total FROM {table_name}"
    )

    return int(row["total"] if row else 0)


def upsert_mark(mark: dict) -> None:

    sql = """
    INSERT INTO inpi_marks (
        process_number,
        brand_name,
        brand_name_normalized,
        brand_name_phonetic,
        owner_name,
        owner_document,
        nice_class,
        status_text,
        last_dispatch_code,
        last_dispatch_text,
        deposit_date,
        is_active,
        source_updated_at
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

    ON CONFLICT(process_number) DO UPDATE SET
        brand_name = excluded.brand_name,
        brand_name_normalized = excluded.brand_name_normalized,
        brand_name_phonetic = excluded.brand_name_phonetic,
        owner_name = excluded.owner_name,
        owner_document = excluded.owner_document,
        nice_class = excluded.nice_class,
        status_text = excluded.status_text,
        last_dispatch_code = excluded.last_dispatch_code,
        last_dispatch_text = excluded.last_dispatch_text,
        deposit_date = excluded.deposit_date,
        is_active = excluded.is_active,
        source_updated_at = excluded.source_updated_at,
        updated_at = CURRENT_TIMESTAMP
    """

    params = (
        mark.get("process_number"),
        mark.get("brand_name"),
        mark.get("brand_name_normalized"),
        mark.get("brand_name_phonetic"),
        mark.get("owner_name"),
        mark.get("owner_document"),
        mark.get("nice_class"),
        mark.get("status_text"),
        mark.get("last_dispatch_code"),
        mark.get("last_dispatch_text"),
        mark.get("deposit_date"),
        int(mark.get("is_active", 1)),
        mark.get("source_updated_at"),
    )

    execute(sql, params)


def insert_consultation(
    query_text: str,
    query_normalized: str,
    search_mode: str,
    selected_classes: str,
    only_active: bool,
    threshold: int,
    total_results: int,
) -> int:

    with db_connection() as conn:

        cur = conn.execute(
            """
            INSERT INTO consultations (
                query_text,
                query_normalized,
                search_mode,
                selected_classes,
                only_active,
                threshold,
                total_results
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                query_text,
                query_normalized,
                search_mode,
                selected_classes,
                int(only_active),
                threshold,
                total_results,
            ),
        )

        return int(cur.lastrowid)


def insert_consultation_result(
    consultation_id: int,
    result: dict,
) -> None:

    execute(
        """
        INSERT INTO consultation_results (
            consultation_id,
            process_number,
            brand_name,
            owner_name,
            nice_class,
            status_text,
            last_dispatch_text,
            match_type,
            score,
            risk_level
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            consultation_id,
            result.get("process_number"),
            result.get("brand_name"),
            result.get("owner_name"),
            result.get("nice_class"),
            result.get("status_text"),
            result.get("last_dispatch_text"),
            result.get("match_type"),
            result.get("score"),
            result.get("risk_level"),
        ),
    )


def create_watched_process(data: dict) -> None:

    execute(
        """
        INSERT INTO watched_processes (
            process_number,
            brand_name,
            owner_name,
            contact_phone,
            contact_email,
            inpi_username,
            credential_ref,
            notes,
            active
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            data.get("process_number"),
            data.get("brand_name"),
            data.get("owner_name"),
            data.get("contact_phone"),
            data.get("contact_email"),
            data.get("inpi_username"),
            data.get("credential_ref"),
            data.get("notes"),
            int(data.get("active", 1)),
        ),
    )


def get_watched_process(process_id: int) -> dict | None:

    return fetch_one(
        """
        SELECT *
        FROM watched_processes
        WHERE id = ?
        """,
        (process_id,),
    )


def deactivate_watched_process(process_id: int) -> None:

    execute(
        """
        UPDATE watched_processes
        SET active = 0,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (process_id,),
    )


def create_dispatch_event(data: dict) -> None:

    execute(
        """
        INSERT OR IGNORE INTO dispatch_events (
            process_number,
            brand_name,
            dispatch_date,
            rpi_number,
            dispatch_code,
            dispatch_text,
            event_signature,
            seen
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            data.get("process_number"),
            data.get("brand_name"),
            data.get("dispatch_date"),
            data.get("rpi_number"),
            data.get("dispatch_code"),
            data.get("dispatch_text"),
            data.get("event_signature"),
            int(data.get("seen", 0)),
        ),
    )

    def update_mark_class(process_number: str, nice_class: str | None) -> None:
        execute(
            """
            UPDATE inpi_marks
            SET nice_class = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE process_number = ?
            """,
            (
                nice_class,
                process_number,
        ),
    )


def update_mark_owner(
    process_number: str,
    owner_name: str | None,
    owner_document: str | None,
) -> None:
    execute(
        """
        UPDATE inpi_marks
        SET owner_name = ?,
            owner_document = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE process_number = ?
        """,
        (
            owner_name,
            owner_document,
            process_number,
        ),
    )
def update_mark_class(process_number: str, nice_class: str | None) -> None:
    execute(
        """
        UPDATE inpi_marks
        SET nice_class = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE process_number = ?
        """,
        (
            nice_class,
            process_number,
        ),
    )

def bulk_update_mark_classes(items: list[tuple[str, str]]) -> int:
    if not items:
        return 0

    with db_connection() as conn:
        conn.executemany(
            """
            UPDATE inpi_marks
            SET nice_class = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE process_number = ?
            """,
            [
                (
                    nice_class,
                    process_number,
                )
                for process_number, nice_class in items
            ],
        )

    return len(items)


def bulk_update_mark_owners(items: list[tuple[str, str | None, str | None]]) -> int:
    if not items:
        return 0

    with db_connection() as conn:
        conn.executemany(
            """
            UPDATE inpi_marks
            SET owner_name = ?,
                owner_document = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE process_number = ?
            """,
            [
                (
                    owner_name,
                    owner_document,
                    process_number,
                )
                for process_number, owner_name, owner_document in items
            ],
        )

    return len(items)


def update_watched_process(process_id: int, data: dict) -> None:
    fields = []
    params = []

    for key in ["brand_name", "owner_name", "contact_phone", "contact_email", 
                "inpi_username", "notes", "active", "last_known_status"]:
        if key in data:
            fields.append(f"{key} = ?")
            params.append(data[key])

    if not fields:
        return

    params.append(process_id)

    execute(
        f"""
        UPDATE watched_processes
        SET {', '.join(fields)}, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        tuple(params),
    )


def delete_watched_process(process_id: int) -> None:
    execute(
        "DELETE FROM watched_processes WHERE id = ?",
        (process_id,),
    )


def activate_watched_process(process_id: int) -> None:
    execute(
        """
        UPDATE watched_processes
        SET active = 1, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (process_id,),
    )


def get_active_watched_processes() -> list[dict]:
    return fetch_all(
        "SELECT * FROM watched_processes WHERE active = 1"
    )


def update_watched_process_status(process_id: int, status: str) -> None:
    execute(
        """
        UPDATE watched_processes
        SET last_known_status = ?,
            last_checked_at = CURRENT_TIMESTAMP,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (status, process_id),
    )


def create_process_event(data: dict) -> None:
    execute(
        """
        INSERT INTO process_events (
            process_number,
            old_status,
            new_status,
            seen
        )
        VALUES (?, ?, ?, ?)
        """,
        (
            data.get("process_number"),
            data.get("old_status"),
            data.get("new_status"),
            int(data.get("seen", 0)),
        ),
    )


def get_process_events(process_number: str) -> list[dict]:
    return fetch_all(
        """
        SELECT * FROM process_events
        WHERE process_number = ?
        ORDER BY event_date DESC
        """,
        (process_number,),
    )


def create_alert(data: dict) -> None:
    execute(
        """
        INSERT INTO alerts (
            title,
            description,
            process_number,
            event_type,
            seen
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            data.get("title"),
            data.get("description"),
            data.get("process_number"),
            data.get("event_type"),
            int(data.get("seen", 0)),
        ),
    )


def get_unseen_alerts() -> list[dict]:
    return fetch_all(
        "SELECT * FROM alerts WHERE seen = 0 ORDER BY created_at DESC"
    )


def mark_alert_seen(alert_id: int) -> None:
    execute(
        "UPDATE alerts SET seen = 1 WHERE id = ?",
        (alert_id,),
    )


def mark_all_alerts_seen() -> None:
    execute("UPDATE alerts SET seen = 1 WHERE seen = 0")


def create_watched_brand(data: dict) -> None:
    execute(
        """
        INSERT INTO watched_brands (
            brand_name,
            brand_name_normalized,
            brand_name_phonetic,
            nice_class,
            similarity_threshold,
            active
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            data.get("brand_name"),
            data.get("brand_name_normalized"),
            data.get("brand_name_phonetic"),
            data.get("nice_class"),
            int(data.get("similarity_threshold", 85)),
            int(data.get("active", 1)),
        ),
    )


def get_watched_brand(brand_id: int) -> dict | None:
    return fetch_one(
        "SELECT * FROM watched_brands WHERE id = ?",
        (brand_id,),
    )


def get_active_watched_brands() -> list[dict]:
    return fetch_all(
        "SELECT * FROM watched_brands WHERE active = 1"
    )


def update_watched_brand(brand_id: int, data: dict) -> None:
    fields = []
    params = []

    for key in ["brand_name", "brand_name_normalized", "brand_name_phonetic",
                "nice_class", "similarity_threshold", "active"]:
        if key in data:
            fields.append(f"{key} = ?")
            params.append(data[key])

    if not fields:
        return

    params.append(brand_id)

    execute(
        f"""
        UPDATE watched_brands
        SET {', '.join(fields)}, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        tuple(params),
    )


def delete_watched_brand(brand_id: int) -> None:
    execute(
        "DELETE FROM watched_brands WHERE id = ?",
        (brand_id,),
    )


def activate_watched_brand(brand_id: int) -> None:
    execute(
        """
        UPDATE watched_brands
        SET active = 1, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (brand_id,),
    )


def deactivate_watched_brand(brand_id: int) -> None:
    execute(
        """
        UPDATE watched_brands
        SET active = 0, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (brand_id,),
    )


def update_watched_brand_scan_time(brand_id: int) -> None:
    execute(
        """
        UPDATE watched_brands
        SET last_scan_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (brand_id,),
    )


def create_collision_event(data: dict) -> bool:
    with db_connection() as conn:
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO collision_events (
                watched_brand_id,
                watched_brand_name,
                candidate_process_number,
                candidate_brand_name,
                candidate_owner_name,
                candidate_nice_class,
                similarity_score,
                phonetic_match,
                collision_score,
                collision_level,
                seen
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data.get("watched_brand_id"),
                data.get("watched_brand_name"),
                data.get("candidate_process_number"),
                data.get("candidate_brand_name"),
                data.get("candidate_owner_name"),
                data.get("candidate_nice_class"),
                data.get("similarity_score"),
                int(data.get("phonetic_match", 0)),
                data.get("collision_score"),
                data.get("collision_level"),
                int(data.get("seen", 0)),
            ),
        )
        return cur.rowcount > 0


def create_watched_company(company_name: str) -> int:
    execute(
        """
        INSERT INTO watched_companies (company_name)
        VALUES (?)
        """,
        (company_name,),
    )
    result = fetch_one("SELECT last_insert_rowid() as id")
    return result["id"] if result else 0


def get_watched_company(company_id: int) -> dict | None:
    return fetch_one(
        "SELECT * FROM watched_companies WHERE id = ?",
        (company_id,),
    )


def get_active_watched_companies() -> list[dict]:
    return fetch_all(
        "SELECT * FROM watched_companies WHERE active = 1 ORDER BY company_name"
    )


def get_all_watched_companies() -> list[dict]:
    return fetch_all("SELECT * FROM watched_companies ORDER BY company_name")


def update_watched_company(company_id: int, company_name: str) -> None:
    execute(
        """
        UPDATE watched_companies
        SET company_name = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (company_name, company_id),
    )


def delete_watched_company(company_id: int) -> None:
    execute("DELETE FROM watched_companies WHERE id = ?", (company_id,))


def activate_watched_company(company_id: int) -> None:
    execute(
        """
        UPDATE watched_companies
        SET active = 1, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (company_id,),
    )


def deactivate_watched_company(company_id: int) -> None:
    execute(
        """
        UPDATE watched_companies
        SET active = 0, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (company_id,),
    )


def create_competitor_event(data: dict) -> bool:
    with db_connection() as conn:
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO competitor_events (
                watched_company_id,
                company_name,
                process_number,
                brand_name,
                nice_class,
                status_text,
                deposit_date,
                seen
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data.get("watched_company_id"),
                data.get("company_name"),
                data.get("process_number"),
                data.get("brand_name"),
                data.get("nice_class"),
                data.get("status_text"),
                data.get("deposit_date"),
                int(data.get("seen", 0)),
            ),
        )
        return cur.rowcount > 0


def get_competitor_events(company_id: int | None = None, unseen_only: bool = False) -> list[dict]:
    query = "SELECT * FROM competitor_events"
    params = []
    conditions = []

    if company_id:
        conditions.append("watched_company_id = ?")
        params.append(company_id)

    if unseen_only:
        conditions.append("seen = 0")

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY event_date DESC"

    return fetch_all(query, tuple(params))


def mark_competitor_event_seen(event_id: int) -> None:
    execute(
        "UPDATE competitor_events SET seen = 1 WHERE id = ?",
        (event_id,),
    )


def mark_all_competitor_events_seen(company_id: int | None = None) -> None:
    if company_id:
        execute(
            "UPDATE competitor_events SET seen = 1 WHERE watched_company_id = ?",
            (company_id,),
        )
    else:
        execute("UPDATE competitor_events SET seen = 1")


def get_collision_events(filters: dict | None = None) -> list[dict]:
    query = "SELECT * FROM collision_events"
    params = []
    conditions = []

    if filters:
        if filters.get("unseen_only"):
            conditions.append("seen = 0")
        if filters.get("min_score"):
            conditions.append("collision_score >= ?")
            params.append(filters["min_score"])
        if filters.get("nice_class"):
            conditions.append("candidate_nice_class = ?")
            params.append(filters["nice_class"])

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY event_date DESC"

    return fetch_all(query, tuple(params))


def mark_collision_seen(event_id: int) -> None:
    execute(
        "UPDATE collision_events SET seen = 1 WHERE id = ?",
        (event_id,),
    )


def mark_all_collisions_seen() -> None:
    execute("UPDATE collision_events SET seen = 1 WHERE seen = 0")