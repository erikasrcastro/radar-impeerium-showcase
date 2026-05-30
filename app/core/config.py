import os
from dataclasses import dataclass
from dotenv import load_dotenv

from app.core.paths import BASE_DIR

load_dotenv(BASE_DIR / ".env")


def get_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "sim", "on"}


def get_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if not value:
        return default
    try:
        return int(value)
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "Radar Impeerium INPI")
    app_env: str = os.getenv("APP_ENV", "local")
    app_host: str = os.getenv("APP_HOST", "127.0.0.1")
    app_port: int = get_int("APP_PORT", 8000)

    sqlite_db_path: str = os.getenv(
        "SQLITE_DB_PATH",
        "data/db/inpi_local_monitor.db",
    )

    inpi_raw_dir: str = os.getenv("INPI_RAW_DIR", "data/raw")
    inpi_processed_dir: str = os.getenv("INPI_PROCESSED_DIR", "data/processed")

    inpi_marcas_dados_bibliograficos_url: str = os.getenv(
        "INPI_MARCAS_DADOS_BIBLIOGRAFICOS_URL",
        "https://dadosabertos.inpi.gov.br/download/marcas/MARCAS_DADOS_BIBLIOGRAFICOS.csv",
    )
    inpi_marcas_classificacoes_nice_url: str = os.getenv(
        "INPI_MARCAS_CLASSIFICACOES_NICE_URL",
        "https://dadosabertos.inpi.gov.br/download/marcas/MARCAS_CLASSIFICACOES_NICE.csv",
    )
    inpi_marcas_depositantes_url: str = os.getenv(
        "INPI_MARCAS_DEPOSITANTES_URL",
        "https://dadosabertos.inpi.gov.br/download/marcas/MARCAS_DEPOSITANTES.csv",
    )
    inpi_marcas_despachos_url: str = os.getenv(
        "INPI_MARCAS_DESPACHOS_URL",
        "https://dadosabertos.inpi.gov.br/download/marcas/MARCAS_DESPACHOS.csv",
    )

    supabase_enabled: bool = get_bool("SUPABASE_ENABLED", False)
    supabase_url: str = os.getenv("SUPABASE_URL", "")
    supabase_service_role_key: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

    default_similarity_threshold: int = get_int("DEFAULT_SIMILARITY_THRESHOLD", 82)
    default_search_limit: int = get_int("DEFAULT_SEARCH_LIMIT", 100)
    default_only_active: bool = get_bool("DEFAULT_ONLY_ACTIVE", True)


settings = Settings()