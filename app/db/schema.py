from app.core.logger import logger
from app.db.sqlite import db_connection


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS inpi_marks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    process_number TEXT NOT NULL UNIQUE,
    brand_name TEXT,
    brand_name_normalized TEXT,
    brand_name_phonetic TEXT,
    owner_name TEXT,
    owner_document TEXT,
    nice_class TEXT,
    status_text TEXT,
    last_dispatch_code TEXT,
    last_dispatch_text TEXT,
    deposit_date TEXT,
    is_active INTEGER DEFAULT 1,
    source_updated_at TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_inpi_marks_process_number
ON inpi_marks(process_number);

CREATE INDEX IF NOT EXISTS idx_inpi_marks_brand_norm
ON inpi_marks(brand_name_normalized);

CREATE INDEX IF NOT EXISTS idx_inpi_marks_phonetic
ON inpi_marks(brand_name_phonetic);

CREATE INDEX IF NOT EXISTS idx_inpi_marks_nice_class
ON inpi_marks(nice_class);

CREATE INDEX IF NOT EXISTS idx_inpi_marks_is_active
ON inpi_marks(is_active);

CREATE TABLE IF NOT EXISTS watched_processes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    process_number TEXT NOT NULL UNIQUE,
    brand_name TEXT,
    owner_name TEXT,
    contact_phone TEXT,
    contact_email TEXT,
    inpi_username TEXT,
    credential_ref TEXT,
    notes TEXT,
    active INTEGER DEFAULT 1,
    last_known_status TEXT,
    last_checked_at TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    synced_at TEXT
);

CREATE TABLE IF NOT EXISTS dispatch_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    process_number TEXT NOT NULL,
    brand_name TEXT,
    dispatch_date TEXT,
    rpi_number TEXT,
    dispatch_code TEXT,
    dispatch_text TEXT,
    event_signature TEXT NOT NULL UNIQUE,
    detected_at TEXT DEFAULT CURRENT_TIMESTAMP,
    seen INTEGER DEFAULT 0,
    synced_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_dispatch_process
ON dispatch_events(process_number);

CREATE INDEX IF NOT EXISTS idx_dispatch_seen
ON dispatch_events(seen);

CREATE INDEX IF NOT EXISTS idx_dispatch_date
ON dispatch_events(dispatch_date);

CREATE TABLE IF NOT EXISTS consultations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    query_text TEXT NOT NULL,
    query_normalized TEXT,
    search_mode TEXT NOT NULL,
    selected_classes TEXT,
    only_active INTEGER DEFAULT 1,
    threshold INTEGER,
    total_results INTEGER DEFAULT 0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    synced_at TEXT
);

CREATE TABLE IF NOT EXISTS consultation_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    consultation_id INTEGER NOT NULL,
    process_number TEXT,
    brand_name TEXT,
    owner_name TEXT,
    nice_class TEXT,
    status_text TEXT,
    last_dispatch_text TEXT,
    match_type TEXT,
    score REAL,
    risk_level TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    synced_at TEXT,
    FOREIGN KEY (consultation_id) REFERENCES consultations(id)
);

CREATE TABLE IF NOT EXISTS import_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_type TEXT NOT NULL,
    source_file TEXT,
    status TEXT NOT NULL,
    total_rows INTEGER DEFAULT 0,
    imported_rows INTEGER DEFAULT 0,
    error_message TEXT,
    started_at TEXT DEFAULT CURRENT_TIMESTAMP,
    finished_at TEXT
);

CREATE TABLE IF NOT EXISTS process_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    process_number TEXT NOT NULL,
    old_status TEXT,
    new_status TEXT,
    event_date TEXT DEFAULT CURRENT_TIMESTAMP,
    seen INTEGER DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_process_events_process_number
ON process_events(process_number);

CREATE INDEX IF NOT EXISTS idx_process_events_event_date
ON process_events(event_date);

CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    process_number TEXT,
    event_type TEXT,
    seen INTEGER DEFAULT 0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_alerts_seen
ON alerts(seen);

CREATE INDEX IF NOT EXISTS idx_alerts_created_at
ON alerts(created_at);

CREATE TABLE IF NOT EXISTS watched_brands (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    brand_name TEXT NOT NULL,
    brand_name_normalized TEXT,
    brand_name_phonetic TEXT,
    nice_class TEXT,
    similarity_threshold INTEGER DEFAULT 85,
    active INTEGER DEFAULT 1,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    last_scan_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_watched_brands_active
ON watched_brands(active);

CREATE TABLE IF NOT EXISTS collision_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    watched_brand_id INTEGER NOT NULL,
    watched_brand_name TEXT NOT NULL,
    candidate_process_number TEXT NOT NULL,
    candidate_brand_name TEXT NOT NULL,
    candidate_owner_name TEXT,
    candidate_nice_class TEXT,
    similarity_score REAL,
    phonetic_match INTEGER DEFAULT 0,
    collision_score REAL,
    collision_level TEXT,
    event_date TEXT DEFAULT CURRENT_TIMESTAMP,
    seen INTEGER DEFAULT 0,
    UNIQUE(watched_brand_id, candidate_process_number)
);

CREATE INDEX IF NOT EXISTS idx_collision_events_watched_brand
ON collision_events(watched_brand_id);

CREATE INDEX IF NOT EXISTS idx_collision_events_seen
ON collision_events(seen);

CREATE INDEX IF NOT EXISTS idx_collision_events_event_date
ON collision_events(event_date);

CREATE TABLE IF NOT EXISTS watched_companies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_name TEXT NOT NULL,
    active INTEGER DEFAULT 1,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_watched_companies_active
ON watched_companies(active);

CREATE TABLE IF NOT EXISTS competitor_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    watched_company_id INTEGER NOT NULL,
    company_name TEXT NOT NULL,
    process_number TEXT NOT NULL,
    brand_name TEXT NOT NULL,
    nice_class TEXT,
    status_text TEXT,
    deposit_date TEXT,
    event_date TEXT DEFAULT CURRENT_TIMESTAMP,
    seen INTEGER DEFAULT 0,
    UNIQUE(watched_company_id, process_number)
);

CREATE INDEX IF NOT EXISTS idx_competitor_events_company
ON competitor_events(watched_company_id);

CREATE INDEX IF NOT EXISTS idx_competitor_events_seen
ON competitor_events(seen);

CREATE INDEX IF NOT EXISTS idx_competitor_events_event_date
ON competitor_events(event_date);
"""


def init_db() -> None:
    with db_connection() as conn:
        conn.executescript(SCHEMA_SQL)

    logger.info("SQLite schema initialized successfully.")