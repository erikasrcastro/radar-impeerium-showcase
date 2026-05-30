import csv
import sys

import pandas as pd

from app.core.logger import logger


try:
    csv.field_size_limit(sys.maxsize)
except OverflowError:
    csv.field_size_limit(2_147_483_647)


READ_ATTEMPTS = [
    {"sep": ",", "encoding": "utf-8-sig"},
    {"sep": ",", "encoding": "latin1"},
    {"sep": ";", "encoding": "utf-8-sig"},
    {"sep": ";", "encoding": "latin1"},
    {"sep": "|", "encoding": "utf-8-sig"},
    {"sep": "|", "encoding": "latin1"},
]


def read_csv_chunks(path: str, chunksize: int = 100_000):
    last_error = None

    for attempt in READ_ATTEMPTS:
        try:
            logger.info(
                "Tentando abrir CSV %s com sep=%s encoding=%s",
                path,
                attempt["sep"],
                attempt["encoding"],
            )

            reader = pd.read_csv(
                path,
                sep=attempt["sep"],
                encoding=attempt["encoding"],
                chunksize=chunksize,
                dtype=str,
                engine="python",
                on_bad_lines="skip",
            )

            for chunk in reader:
                yield chunk

            return

        except Exception as exc:
            last_error = exc
            logger.warning("Falha leitura CSV %s: %s", path, exc)

    raise RuntimeError(f"Não foi possível ler CSV {path}: {last_error}")


def find_column(df, candidates: list[str]) -> str | None:
    normalized_columns = {
        str(col).strip().lower(): col
        for col in df.columns
    }

    for candidate in candidates:
        candidate_norm = candidate.strip().lower()

        if candidate_norm in normalized_columns:
            return normalized_columns[candidate_norm]

    return None