import keyring

SERVICE_PREFIX = "radar_impeerium_inpi"


def _credential_key(process_number: str) -> str:
    return f"{SERVICE_PREFIX}:{process_number}"


def save_inpi_password(process_number: str, password: str) -> str:
    key = _credential_key(process_number)

    keyring.set_password(
        SERVICE_PREFIX,
        key,
        password,
    )

    return key


def get_inpi_password(process_number: str) -> str | None:
    key = _credential_key(process_number)

    return keyring.get_password(
        SERVICE_PREFIX,
        key,
    )


def delete_inpi_password(process_number: str) -> None:
    key = _credential_key(process_number)

    try:
        keyring.delete_password(
            SERVICE_PREFIX,
            key,
        )
    except Exception:
        pass