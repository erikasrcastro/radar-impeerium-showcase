import re
from unidecode import unidecode

WEAK_CONNECTORS = {
    "DE", "DA", "DO", "DAS", "DOS", "E", "A", "O", "AS", "OS",
    "LTDA", "ME", "EPP", "SA", "S", "S.A"
}

GENERIC_TERMS = {
    "GASTRONOMIA",
    "ALIMENTOS",
    "COMERCIO",
    "INDUSTRIA",
    "SERVICOS",
    "PRODUTOS",
    "RESTAURANTE",
    "LANCHONETE",
    "BAR",
    "CAFE",
    "DELIVERY",
    "DIGITAL",
    "TECNOLOGIA",
}


def normalize_text(value: object) -> str:
    text = "" if value is None else str(value)
    text = text.strip().upper()
    text = text.replace("&", " E ")
    text = unidecode(text)
    text = re.sub(r"[^A-Z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def tokenize_brand(value: object, remove_weak_connectors: bool = True) -> list[str]:
    normalized = normalize_text(value)
    tokens = [token for token in normalized.split(" ") if token]

    if remove_weak_connectors:
        tokens = [token for token in tokens if token not in WEAK_CONNECTORS]

    return tokens