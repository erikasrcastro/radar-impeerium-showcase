from app.inpi.status_rules import has_attention_status

HIGH = "ALTO"
MODERATE = "MODERADO"
LOW = "BAIXO"
ATTENTION = "ATENCAO"


def classify_risk(
    match_type: str,
    score: float,
    same_class: bool,
    status_text: str | None = None,
) -> str:
    match_type = (match_type or "").upper()

    if match_type == "EXATA":
        risk = HIGH
    elif same_class and score >= 90 and match_type in {"SIMILARIDADE", "FONETICA_PTBR"}:
        risk = HIGH
    elif same_class and match_type == "TODAS_AS_PALAVRAS":
        risk = HIGH
    elif 82 <= score <= 89 and match_type in {"SIMILARIDADE", "FONETICA_PTBR"}:
        risk = MODERATE
    elif match_type in {"INICIO_DA_PALAVRA", "PARTE_DA_PALAVRA"} and score >= 75:
        risk = MODERATE
    else:
        risk = LOW

    if has_attention_status(status_text):
        if risk == HIGH:
            return "ALTO COM ATENCAO"
        return ATTENTION

    return risk