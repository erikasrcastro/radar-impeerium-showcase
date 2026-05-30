from app.search.normalizer import normalize_text

INACTIVE_TERMS = {
    "ARQUIVADO",
    "ARQUIVAMENTO",
    "DEFINITIVAMENTE ARQUIVADO",
    "EXTINTO",
    "EXTINCAO",
    "EXTINÇÃO",
    "CADUCIDADE",
    "CADUCA",
    "NULO",
    "NULIDADE",
    "CANCELADO",
    "CANCELAMENTO",
    "REGISTRO EXTINTO",
    "PEDIDO DEFINITIVAMENTE ARQUIVADO",
}

ATTENTION_TERMS = {
    "INDEFERIDO",
    "RECURSO",
    "SOBRESTADO",
    "EXIGENCIA",
    "EXIGÊNCIA",
    "OPOSICAO",
    "OPOSIÇÃO",
}

ACTIVE_HINTS = {
    "PEDIDO DE REGISTRO",
    "PEDIDO DEPOSITADO",
    "AGUARDANDO EXAME",
    "AGUARDANDO EXAME FORMAL",
    "AGUARDANDO PUBLICACAO",
    "AGUARDANDO PUBLICAÇÃO",
    "AGUARDANDO PRAZO DE OPOSICAO",
    "AGUARDANDO PRAZO DE OPOSIÇÃO",
    "AGUARDANDO EXAME DE OPOSICAO",
    "AGUARDANDO EXAME DE OPOSIÇÃO",
    "AGUARDANDO EXAME DE MERITO",
    "AGUARDANDO EXAME DE MÉRITO",
    "DEFERIDO",
    "AGUARDANDO PAGAMENTO",
    "REGISTRO EM VIGOR",
    "CONCESSAO",
    "CONCESSÃO",
    "EM VIGOR",
}


def is_process_active(status_text: str | None, last_dispatch_text: str | None = None) -> bool:
    combined = normalize_text(f"{status_text or ''} {last_dispatch_text or ''}")

    for term in INACTIVE_TERMS:
        if normalize_text(term) in combined:
            return False

    return True


def has_attention_status(status_text: str | None, last_dispatch_text: str | None = None) -> bool:
    combined = normalize_text(f"{status_text or ''} {last_dispatch_text or ''}")

    for term in ATTENTION_TERMS:
        if normalize_text(term) in combined:
            return True

    return False