import requests

from app.core.config import settings
from app.core.logger import logger
from app.core.paths import RAW_DIR


FILES = {
    "MARCAS_DADOS_BIBLIOGRAFICOS.csv":
        settings.inpi_marcas_dados_bibliograficos_url,

    "MARCAS_CLASSIFICACOES_NICE.csv":
        settings.inpi_marcas_classificacoes_nice_url,

    "MARCAS_DEPOSITANTES.csv":
        settings.inpi_marcas_depositantes_url,

    "MARCAS_DESPACHOS.csv":
        settings.inpi_marcas_despachos_url,
}


def download_file(
    url: str,
    dest_path,
    force: bool = False,
) -> bool:

    if dest_path.exists() and not force:

        logger.info(
            "Arquivo já existe, ignorando download: %s",
            dest_path,
        )

        return False

    temp_path = dest_path.with_suffix(".part")

    logger.info("Baixando %s", url)

    response = requests.get(
        url,
        stream=True,
        timeout=30,
    )

    response.raise_for_status()

    total = 0

    with open(temp_path, "wb") as file:

        for chunk in response.iter_content(chunk_size=8192):

            if chunk:
                file.write(chunk)
                total += len(chunk)

    temp_path.replace(dest_path)

    logger.info(
        "Download concluído: %s (%s bytes)",
        dest_path,
        total,
    )

    return True


def download_all(force: bool = False) -> dict:

    results = {}

    for filename, url in FILES.items():

        dest_path = RAW_DIR / filename

        try:

            downloaded = download_file(
                url=url,
                dest_path=dest_path,
                force=force,
            )

            results[filename] = {
                "success": True,
                "downloaded": downloaded,
            }

        except Exception as exc:

            logger.exception(
                "Erro download %s",
                filename,
            )

            results[filename] = {
                "success": False,
                "error": str(exc),
            }

    return results