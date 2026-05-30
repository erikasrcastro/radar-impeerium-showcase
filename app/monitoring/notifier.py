from app.core.logger import logger

try:
    from winotify import Notification
except Exception:
    Notification = None


def notify_new_dispatches(total: int) -> None:
    if total <= 0:
        return

    try:
        if Notification:
            toast = Notification(
                app_id="Radar Impeerium",
                title="Radar Impeerium",
                msg=f"Foram encontrados {total} despacho(s) novo(s).",
            )

            toast.show()

    except Exception as exc:
        logger.warning(
            "Falha ao mostrar notificação Windows: %s",
            exc,
        )