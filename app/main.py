import sys
import webbrowser
from datetime import datetime

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.logger import logger
from app.core.paths import BASE_DIR, ensure_directories
from app.db.schema import init_db
from app.db.repositories import upsert_mark
from app.inpi.status_rules import is_process_active
from app.search.normalizer import normalize_text
from app.search.phonetic_ptbr import phonetic_ptbr
from app.web.routes import router

from app.inpi.downloader import download_all
from app.inpi.importer import import_marks, import_enrichment

from app.db.optimizer import optimize_database
from app.search.fts import rebuild_fts_index
from app.monitoring.process_monitor import check_monitored_processes
from app.monitoring.collision_monitor import check_brand_collisions
from app.monitoring.competitor_monitor import check_competitors



def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name)

    static_dir = BASE_DIR / "app" / "web" / "static"
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    app.include_router(router)

    return app


def build_demo_data() -> None:
    demo_marks = [
        {
            "process_number": "900000001",
            "brand_name": "ROSA BATISTA GASTRONOMIA",
            "nice_class": "29",
            "owner_name": "RENATO LUIS ROSA",
            "status_text": "REGISTRO EM VIGOR",
        },
        {
            "process_number": "900000002",
            "brand_name": "ROSA BATISTA",
            "nice_class": "30",
            "owner_name": "OUTRO TITULAR",
            "status_text": "AGUARDANDO EXAME DE MERITO",
        },
        {
            "process_number": "900000003",
            "brand_name": "ROZA BAPTISTA GASTRO",
            "nice_class": "43",
            "owner_name": "TERCEIRO",
            "status_text": "AGUARDANDO PRAZO DE OPOSICAO",
        },
        {
            "process_number": "900000004",
            "brand_name": "BATISTELLA GASTRONOMIA",
            "nice_class": "35",
            "owner_name": "TERCEIRO",
            "status_text": "PEDIDO DEPOSITADO",
        },
        {
            "process_number": "900000005",
            "brand_name": "XPTO ARQUIVADA",
            "nice_class": "30",
            "owner_name": "TERCEIRO",
            "status_text": "PEDIDO DEFINITIVAMENTE ARQUIVADO",
        },
    ]

    for mark in demo_marks:
        brand_norm = normalize_text(mark["brand_name"])
        upsert_mark(
            {
                **mark,
                "brand_name_normalized": brand_norm,
                "brand_name_phonetic": phonetic_ptbr(mark["brand_name"]),
                "is_active": int(is_process_active(mark.get("status_text"))),
                "source_updated_at": datetime.now().isoformat(timespec="seconds"),
            }
        )

    logger.info("Demo data inserted successfully.")
    print("Dados demo inseridos com sucesso.")


def run_web() -> None:
    url = f"http://{settings.app_host}:{settings.app_port}"
    logger.info("Starting web server at %s", url)

    try:
        webbrowser.open(url)
    except Exception as exc:
        logger.warning("Could not open browser automatically: %s", exc)

    uvicorn.run(
        "app.main:create_app",
        factory=True,
        host=settings.app_host,
        port=settings.app_port,
        reload=False,
    )


def main() -> None:
    ensure_directories()
    init_db()

    command = sys.argv[1] if len(sys.argv) > 1 else "web"

    command = sys.argv[1] if len(sys.argv) > 1 else "web"

    if command == "build-demo-data":

        build_demo_data()

        return

    if command == "web":

        run_web()

        return

    if command == "update-base":

        result = download_all(force=False)

        print(result)

        return

    if command == "import-marks":

        result = import_marks()

        print(result)

        return
    
    if command == "db-optimize":
        result = optimize_database()
        print(result)
        return

    if command == "rebuild-fts":
        result = rebuild_fts_index()
        print(result)
        return
    
    if command == "import-enrichment":
        result = import_enrichment()
        print(result)
        return

    if command == "check-processes":
        result = check_monitored_processes()
        print(f"Monitored: {result['monitored']}")
        print(f"Changed: {result['changed']}")
        print(f"Duration: {result['duration']:.1f}s")
        return

    if command == "check-collisions":
        result = check_brand_collisions()
        print(f"Watched Brands: {result['watched_brands']}")
        print(f"Candidates Evaluated: {result['candidates_evaluated']}")
        print(f"New Collisions: {result['new_collisions']}")
        print(f"Duration: {result['duration']:.1f}s")
        return

    if command == "production-audit":
        from app.audit.production_audit import run_production_audit
        run_production_audit()
        return

    if command == "weekly-update":
        print("Starting weekly update sequence...")
        
        print("\n1. Downloading INPI data...")
        download_all(force=False)
        
        print("\n2. Importing marks...")
        import_marks()
        
        print("\n3. Importing enrichment...")
        import_enrichment()
        
        print("\n4. Rebuilding FTS index...")
        rebuild_fts_index()
        
        print("\n5. Optimizing database...")
        optimize_database()
        
        print("\n6. Checking monitored processes...")
        result = check_monitored_processes()
        print(f"Monitored: {result['monitored']}")
        print(f"Changed: {result['changed']}")
        print(f"Duration: {result['duration']:.1f}s")
        
        print("\n7. Checking brand collisions...")
        result = check_brand_collisions()
        print(f"Watched Brands: {result['watched_brands']}")
        print(f"Candidates Evaluated: {result['candidates_evaluated']}")
        print(f"New Collisions: {result['new_collisions']}")
        print(f"Duration: {result['duration']:.1f}s")
        
        print("\n8. Checking competitors...")
        result = check_competitors()
        print(f"Watched Companies: {result['watched_companies']}")
        print(f"New Events: {result['new_events']}")
        print(f"Alerts Created: {result['alerts_created']}")
        
        print("\nWeekly update completed!")
        return

    if command in {
        "check-dispatches",
        "sync-supabase",
    }:
        
        

        print(
            f"Comando '{command}' será implementado nos próximos lotes."
        )

        return

    print(f"Comando desconhecido: {command}")


if __name__ == "__main__":
    main()