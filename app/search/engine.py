from rapidfuzz import fuzz

from app.core.config import settings
from app.db import repositories as repo
from app.search.normalizer import normalize_text, tokenize_brand
from app.search.phonetic_ptbr import phonetic_ptbr
from app.search.risk import classify_risk

EXACT = "exact"
ALL_WORDS = "all_words"
PARTIAL_WORD = "partial_word"
WORD_START = "word_start"
SIMILARITY = "similarity"
PHONETIC = "phonetic"

ALLOWED_MODES = {
    EXACT,
    ALL_WORDS,
    PARTIAL_WORD,
    WORD_START,
    SIMILARITY,
    PHONETIC,
}

FTS_LIMIT = 5000


def _risk_order(risk: str) -> int:
    risk = risk or ""
    if risk.startswith("ALTO"):
        return 1
    if risk == "MODERADO":
        return 2
    if risk == "ATENCAO":
        return 3
    return 4


def _same_class(row: dict, classes: list[str] | None) -> bool:
    if not classes or "ALL" in classes:
        return True

    row_class = str(row.get("nice_class") or "").strip()
    return row_class in classes


def _result(row: dict, match_type: str, score: float, classes: list[str] | None) -> dict:
    same_class = _same_class(row, classes)
    risk = classify_risk(
        match_type=match_type,
        score=score,
        same_class=same_class,
        status_text=row.get("status_text"),
    )

    return {
        "process_number": row.get("process_number"),
        "brand_name": row.get("brand_name"),
        "owner_name": row.get("owner_name"),
        "nice_class": row.get("nice_class"),
        "status_text": row.get("status_text"),
        "last_dispatch_text": row.get("last_dispatch_text"),
        "match_type": match_type,
        "score": round(float(score), 2),
        "risk_level": risk,
        "same_class": same_class,
    }


def _where_filters(classes: list[str] | None, only_active: bool) -> tuple[str, list]:
    where = []
    params = []

    if only_active:
        where.append("m.is_active = 1")

    if classes and "ALL" not in classes:
        placeholders = ",".join("?" for _ in classes)
        where.append(f"m.nice_class IN ({placeholders})")
        params.extend(classes)

    where_sql = f"WHERE {' AND '.join(where)}" if where else ""
    return where_sql, params


def _fts_query_from_text(text: str) -> str:
    tokens = [
        token
        for token in tokenize_brand(text)
        if len(token) >= 3
    ]

    if not tokens:
        return normalize_text(text)

    return " OR ".join(f'"{token}"' for token in tokens[:8])


def _load_candidates(
    query_text: str,
    search_mode: str,
    classes: list[str] | None,
    only_active: bool,
    limit: int = FTS_LIMIT,
) -> list[dict]:
    query_norm = normalize_text(query_text)
    query_phonetic = phonetic_ptbr(query_text)

    where_sql, params = _where_filters(classes, only_active)

    if search_mode == EXACT:
        return repo.fetch_all(
            f"""
            SELECT m.*
            FROM inpi_marks m
            {where_sql}
            {"AND" if where_sql else "WHERE"} m.brand_name_normalized = ?
            LIMIT ?
            """,
            tuple(params + [query_norm, limit]),
        )

    if search_mode == PHONETIC:
        fts_query = _fts_query_from_text(query_phonetic)

        return repo.fetch_all(
            f"""
            SELECT m.*
            FROM inpi_marks_fts f
            JOIN inpi_marks m ON m.id = f.rowid
            {where_sql}
            {"AND" if where_sql else "WHERE"} inpi_marks_fts MATCH ?
            LIMIT ?
            """,
            tuple(params + [fts_query, limit]),
        )

    fts_query = _fts_query_from_text(query_text)

    try:
        return repo.fetch_all(
            f"""
            SELECT m.*
            FROM inpi_marks_fts f
            JOIN inpi_marks m ON m.id = f.rowid
            {where_sql}
            {"AND" if where_sql else "WHERE"} inpi_marks_fts MATCH ?
            LIMIT ?
            """,
            tuple(params + [fts_query, limit]),
        )
    except Exception:
        return repo.fetch_all(
            f"""
            SELECT m.*
            FROM inpi_marks m
            {where_sql}
            {"AND" if where_sql else "WHERE"} m.brand_name_normalized LIKE ?
            LIMIT ?
            """,
            tuple(params + [f"%{query_norm}%", limit]),
        )


def search_marks(
    query_text: str,
    search_mode: str = SIMILARITY,
    classes: list[str] | None = None,
    only_active: bool = True,
    threshold: int | None = None,
    limit: int | None = None,
    save_history: bool = True,
) -> list[dict]:
    if search_mode not in ALLOWED_MODES:
        search_mode = SIMILARITY

    threshold = threshold or settings.default_similarity_threshold
    limit = limit or settings.default_search_limit

    query_norm = normalize_text(query_text)
    query_tokens = [
        token
        for token in tokenize_brand(query_text)
        if len(token) >= 3
    ]
    query_phonetic = phonetic_ptbr(query_text)
    query_phonetic_tokens = [
        token
        for token in query_phonetic.split()
        if len(token) >= 3
    ]

    candidate_limit = max(FTS_LIMIT, limit * 30)

    candidates = _load_candidates(
        query_text=query_text,
        search_mode=search_mode,
        classes=classes,
        only_active=only_active,
        limit=candidate_limit,
    )

    results = []

    for row in candidates:
        brand_norm = row.get("brand_name_normalized") or ""
        brand_tokens = brand_norm.split()
        brand_phonetic = row.get("brand_name_phonetic") or ""

        score = 0
        match_type = None

        if search_mode == EXACT:
            if brand_norm == query_norm:
                score = 100
                match_type = "EXATA"

        elif search_mode == ALL_WORDS:
            if query_tokens and all(
                token in brand_tokens or token in brand_norm
                for token in query_tokens
            ):
                score = 90
                match_type = "TODAS_AS_PALAVRAS"

        elif search_mode == PARTIAL_WORD:
            if query_tokens and all(token in brand_norm for token in query_tokens):
                score = 75
                match_type = "PARTE_DA_PALAVRA"

        elif search_mode == WORD_START:
            if query_tokens and all(
                any(word.startswith(token) for word in brand_tokens)
                for token in query_tokens
            ):
                score = 80
                match_type = "INICIO_DA_PALAVRA"

        elif search_mode == SIMILARITY:
            score = max(
                fuzz.token_set_ratio(query_norm, brand_norm),
                fuzz.partial_ratio(query_norm, brand_norm),
                fuzz.WRatio(query_norm, brand_norm),
            )

            if score >= threshold:
                match_type = "SIMILARIDADE"

        elif search_mode == PHONETIC:
            if brand_phonetic == query_phonetic:
                score = 95
                match_type = "FONETICA_PTBR"
            elif query_phonetic_tokens and all(
                token in brand_phonetic
                for token in query_phonetic_tokens
            ):
                score = 88
                match_type = "FONETICA_PTBR"
            else:
                score = fuzz.token_set_ratio(query_phonetic, brand_phonetic)

                if score >= 82:
                    match_type = "FONETICA_PTBR"

        if match_type:
            results.append(
                _result(
                    row=row,
                    match_type=match_type,
                    score=score,
                    classes=classes,
                )
            )

    results.sort(
        key=lambda item: (
            _risk_order(item["risk_level"]),
            -float(item["score"]),
            not item["same_class"],
            item["brand_name"] or "",
        )
    )

    results = results[:limit]

    if save_history:
        consultation_id = repo.insert_consultation(
            query_text=query_text,
            query_normalized=query_norm,
            search_mode=search_mode,
            selected_classes=",".join(classes or ["ALL"]),
            only_active=only_active,
            threshold=threshold,
            total_results=len(results),
        )

        for result in results:
            repo.insert_consultation_result(consultation_id, result)

    return results