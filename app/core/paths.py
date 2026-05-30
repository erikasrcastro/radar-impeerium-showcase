from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]

APP_DIR = BASE_DIR / "app"
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
DB_DIR = DATA_DIR / "db"
LOGS_DIR = DATA_DIR / "logs"
EXPORTS_DIR = DATA_DIR / "exports"

SQL_DIR = BASE_DIR / "sql"
SCRIPTS_DIR = BASE_DIR / "scripts"

SQLITE_DB_PATH = DB_DIR / "inpi_local_monitor.db"
LOG_FILE_PATH = LOGS_DIR / "app.log"


def ensure_directories() -> None:
    for path in [
        DATA_DIR,
        RAW_DIR,
        PROCESSED_DIR,
        DB_DIR,
        LOGS_DIR,
        EXPORTS_DIR,
    ]:
        path.mkdir(parents=True, exist_ok=True)