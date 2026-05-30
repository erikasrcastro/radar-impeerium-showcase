import hashlib
from datetime import datetime

from app.db import repositories as repo
from app.monitoring.notifier import notify_new_dispatches


def create_event_signature(
    process_number: str,
    rpi_number: str,
    dispatch_date: str,
    dispatch_code: str,
    dispatch_text: str,
) -> str:
    raw = (
        f"{process_number}|"
        f"{rpi_number}|"
        f"{dispatch_date}|"
        f"{dispatch_code}|"
        f"{dispatch_text}"
    )

    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def create_demo_dispatches() -> int:
    watched = repo.fetch_all(
        """
        SELECT *
        FROM watched_processes
        WHERE active = 1
        """
    )

    total_new = 0

    for item in watched:
        signature = create_event_signature(
            item["process_number"],
            "RPI-TESTE-001",
            "2026-05-28",
            "301",
            "PUBLICAÇÃO DE PEDIDO DE REGISTRO",
        )

        existing = repo.fetch_one(
            """
            SELECT id
            FROM dispatch_events
            WHERE event_signature = ?
            """,
            (signature,),
        )

        if existing:
            continue

        repo.create_dispatch_event(
            {
                "process_number": item["process_number"],
                "brand_name": item["brand_name"],
                "dispatch_date": "2026-05-28",
                "rpi_number": "RPI-TESTE-001",
                "dispatch_code": "301",
                "dispatch_text": "PUBLICAÇÃO DE PEDIDO DE REGISTRO",
                "event_signature": signature,
                "seen": 0,
            }
        )

        total_new += 1

    notify_new_dispatches(total_new)

    return total_new