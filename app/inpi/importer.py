from datetime import datetime

from app.core.logger import logger
from app.core.paths import RAW_DIR
from app.db import repositories as repo
from app.inpi.csv_reader import (
    find_column,
    read_csv_chunks,
)
from app.inpi.status_rules import is_process_active
from app.search.normalizer import normalize_text
from app.search.phonetic_ptbr import phonetic_ptbr


PROCESS_CANDIDATES = [
    "numero_inpi",
    "processo",
    "numero_processo",
    "num_processo",
    "process_number",
    "pedido",
    "numero",
]

BRAND_CANDIDATES = [
    "elemento_nominativo",
    "marca",
    "nome_marca",
    "denominacao",
    "apresentacao",
    "brand_name",
]

OWNER_CANDIDATES = [
    "titular",
    "depositante",
    "nome_depositante",
    "requerente",
    "owner_name",
]

CLASS_CANDIDATES = [
    "classe_nice",
    "nice",
    "classe",
    "ncl",
    "nice_class",
]

STATUS_CANDIDATES = [
    "descricao_situacao",
    "situacao",
    "status",
    "situacao_pedido",
    "status_text",
]

DEPOSIT_DATE_CANDIDATES = [
    "data_deposito",
    "deposit_date",
]


def import_marks() -> dict:

    csv_path = RAW_DIR / "MARCAS_DADOS_BIBLIOGRAFICOS.csv"

    if not csv_path.exists():

        return {
            "success": False,
            "error": "CSV principal não encontrado.",
        }

    total = 0

    for chunk in read_csv_chunks(str(csv_path)):

        process_col = find_column(
            chunk,
            PROCESS_CANDIDATES,
        )

        brand_col = find_column(
            chunk,
            BRAND_CANDIDATES,
        )

        owner_col = find_column(
            chunk,
            OWNER_CANDIDATES,
        )

        class_col = find_column(
            chunk,
            CLASS_CANDIDATES,
        )

        status_col = find_column(
            chunk,
            STATUS_CANDIDATES,
        )

        deposit_date_col = find_column(
            chunk,
            DEPOSIT_DATE_CANDIDATES,
        )

        if not process_col or not brand_col:
            continue

        for _, row in chunk.iterrows():

            process_number = str(
                row.get(process_col) or ""
            ).strip()

            if not process_number:
                continue

            brand_name = str(
                row.get(brand_col) or ""
            ).strip()

            owner_name = (
                str(row.get(owner_col) or "").strip()
                if owner_col
                else None
            )

            nice_class = (
                str(row.get(class_col) or "").strip()
                if class_col
                else None
            )

            status_text = (
                str(row.get(status_col) or "").strip()
                if status_col
                else None
            )

            deposit_date = (
                str(row.get(deposit_date_col) or "").strip()
                if deposit_date_col
                else None
            )

            brand_norm = normalize_text(
                brand_name
            )

            repo.upsert_mark(
                {
                    "process_number": process_number,
                    "brand_name": brand_name,
                    "brand_name_normalized": brand_norm,
                    "deposit_date": deposit_date,
                    "brand_name_phonetic": phonetic_ptbr(
                        brand_name
                    ),
                    "owner_name": owner_name,
                    "nice_class": nice_class,
                    "status_text": status_text,
                    "is_active": int(
                        is_process_active(status_text)
                    ),
                    "source_updated_at": datetime.now().isoformat(),
                }
            )

            total += 1

            if total % 10000 == 0:

                logger.info(
                    "Importadas %s marcas...",
                    total,
                )

    logger.info(
        "Importação concluída: %s marcas",
        total,
    )

    return {
        "success": True,
        "total_imported": total,
    }

def import_nice_classes() -> dict:
    csv_path = RAW_DIR / "MARCAS_CLASSIFICACOES_NICE.csv"

    if not csv_path.exists():
        return {
            "success": False,
            "error": "CSV de classificações Nice não encontrado.",
        }

    total = 0

    process_candidates = [
        "numero_inpi",
        "processo",
        "numero_processo",
    ]

    class_candidates = [
        "classe_nice",
        "classe",
        "codigo_classe_nice",
        "nice_class",
    ]

    for chunk in read_csv_chunks(str(csv_path), chunksize=100_000):
        process_col = find_column(chunk, process_candidates)
        class_col = find_column(chunk, class_candidates)

        if not process_col or not class_col:
            logger.warning(
                "Colunas de classificação não encontradas. Colunas: %s",
                list(chunk.columns),
            )
            continue

        grouped = {}

        for _, row in chunk.iterrows():
            process_number = str(row.get(process_col) or "").strip()
            nice_class = str(row.get(class_col) or "").strip()

            if not process_number or not nice_class:
                continue

            grouped.setdefault(process_number, set()).add(nice_class)

        updates = []

        for process_number, classes in grouped.items():
            normalized_classes = ",".join(
                sorted(
                    classes,
                    key=lambda item: int(item) if item.isdigit() else 9999,
                )
            )

            updates.append(
                (
                    process_number,
                    normalized_classes,
                )
            )

        total += repo.bulk_update_mark_classes(updates)

        logger.info("Atualizadas classes de %s marcas...", total)

    logger.info("Importação de classes concluída: %s marcas atualizadas", total)

    return {
        "success": True,
        "total_updated": total,
    }

def import_owners() -> dict:
    csv_path = RAW_DIR / "MARCAS_DEPOSITANTES.csv"

    if not csv_path.exists():
        return {
            "success": False,
            "error": "CSV de depositantes não encontrado.",
        }

    total = 0

    process_candidates = [
        "numero_inpi",
        "processo",
        "numero_processo",
    ]

    owner_candidates = [
        "nome",
        "nome_razao_social",
        "nome_depositante",
        "depositante",
        "titular",
        "requerente",
    ]

    document_candidates = [
        "cnpj_cpf_titular",
        "cpf_cnpj",
        "documento",
        "cnpj",
        "cpf",
    ]

    for chunk in read_csv_chunks(str(csv_path), chunksize=100_000):
        process_col = find_column(chunk, process_candidates)
        owner_col = find_column(chunk, owner_candidates)
        document_col = find_column(chunk, document_candidates)

        if not process_col or not owner_col:
            logger.warning(
                "Colunas de depositante não encontradas. Colunas: %s",
                list(chunk.columns),
            )
            continue

        seen_in_chunk = set()
        updates = []

        for _, row in chunk.iterrows():
            process_number = str(row.get(process_col) or "").strip()

            if not process_number or process_number in seen_in_chunk:
                continue

            owner_name = str(row.get(owner_col) or "").strip()
            owner_document = (
                str(row.get(document_col) or "").strip()
                if document_col
                else None
            )

            if not owner_name:
                continue

            updates.append(
                (
                    process_number,
                    owner_name,
                    owner_document,
                )
            )

            seen_in_chunk.add(process_number)

        total += repo.bulk_update_mark_owners(updates)

        logger.info("Atualizados titulares de %s marcas...", total)

    logger.info("Importação de titulares concluída: %s marcas atualizadas", total)

    return {
        "success": True,
        "total_updated": total,
    }


def import_enrichment() -> dict:
    class_result = import_nice_classes()
    owner_result = import_owners()

    return {
        "success": bool(class_result.get("success")) and bool(owner_result.get("success")),
        "classes": class_result,
        "owners": owner_result,
    }