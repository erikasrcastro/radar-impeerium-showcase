from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app.core.config import settings
from app.core.paths import BASE_DIR, RAW_DIR, SQLITE_DB_PATH
from app.db import repositories as repo
from app.search.engine import search_marks

from app.monitoring.dispatch_checker import create_demo_dispatches
from app.security.credentials import save_inpi_password

from app.inpi.downloader import download_all
from app.inpi.importer import import_marks

router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR / "app" / "web" / "templates"))


@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    total_marks = repo.count_table("inpi_marks")
    total_watched_processes = repo.fetch_one(
        "SELECT COUNT(*) AS total FROM watched_processes WHERE active = 1"
    )["total"]
    total_watched_brands = repo.fetch_one(
        "SELECT COUNT(*) AS total FROM watched_brands WHERE active = 1"
    )["total"]
    total_unseen_dispatches = repo.fetch_one(
        "SELECT COUNT(*) AS total FROM dispatch_events WHERE seen = 0"
    )["total"]
    total_unseen_alerts = repo.fetch_one(
        "SELECT COUNT(*) AS total FROM alerts WHERE seen = 0"
    )["total"]
    total_unseen_collisions = repo.fetch_one(
        "SELECT COUNT(*) AS total FROM collision_events WHERE seen = 0"
    )["total"]
    total_process_events = repo.count_table("process_events")
    total_dispatch_events = repo.count_table("dispatch_events")
    total_watched_companies = repo.fetch_one(
        "SELECT COUNT(*) AS total FROM watched_companies WHERE active = 1"
    )["total"]
    total_unseen_competitor_events = repo.fetch_one(
        "SELECT COUNT(*) AS total FROM competitor_events WHERE seen = 0"
    )["total"]
    
    last_import = repo.fetch_one(
        "SELECT * FROM import_runs ORDER BY id DESC LIMIT 1"
    )
    
    # Database size and record counts
    db_size = repo.fetch_one("PRAGMA page_count")
    page_size = repo.fetch_one("PRAGMA page_size")
    table_count = repo.fetch_one("SELECT COUNT(*) as total FROM sqlite_master WHERE type='table'")
    
    database_size_kb = 0
    if db_size and page_size:
        database_size_kb = (db_size["page_count"] * page_size["page_size"]) // 1024
    
    # Chart data for last 30 days
    chart_data = {
        "monitored_processes": _get_chart_data("watched_processes", "created_at"),
        "collisions": _get_chart_data("collision_events", "event_date"),
        "alerts": _get_chart_data("alerts", "created_at"),
    }

    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "app_name": settings.app_name,
            "total_marks": total_marks,
            "total_watched_processes": total_watched_processes,
            "total_watched_brands": total_watched_brands,
            "total_unseen_dispatches": total_unseen_dispatches,
            "total_unseen_alerts": total_unseen_alerts,
            "total_unseen_collisions": total_unseen_collisions,
            "total_process_events": total_process_events,
            "total_dispatch_events": total_dispatch_events,
            "total_watched_companies": total_watched_companies,
            "total_unseen_competitor_events": total_unseen_competitor_events,
            "last_import": last_import,
            "database_size_kb": database_size_kb,
            "table_count": table_count["total"] if table_count else 0,
            "chart_data": chart_data,
        },
    )


def _get_chart_data(table_name: str, date_column: str) -> dict:
    """Get chart data for the last 30 days."""
    import datetime
    
    dates = []
    counts = []
    
    for i in range(30, 0, -1):
        date = datetime.datetime.now() - datetime.timedelta(days=i)
        date_str = date.strftime("%Y-%m-%d")
        dates.append(date.strftime("%d/%m"))
        
        count = repo.fetch_one(
            f"""
            SELECT COUNT(*) as total 
            FROM {table_name} 
            WHERE DATE({date_column}) = ?
            """,
            (date_str,)
        )
        counts.append(count["total"] if count else 0)
    
    return {
        "labels": dates,
        "data": counts,
    }


@router.get("/search", response_class=HTMLResponse)
def search_page(request: Request):
    return templates.TemplateResponse(
        "search.html",
        {
            "request": request,
            "app_name": settings.app_name,
            "results": [],
            "query_text": "",
            "search_mode": "similarity",
            "classes": "",
            "only_active": True,
            "threshold": settings.default_similarity_threshold,
            "limit": settings.default_search_limit,
        },
    )

@router.post("/settings/download")
def settings_download():

    download_all(force=False)

    return RedirectResponse(
        "/settings",
        status_code=303,
    )

@router.post("/settings/import")
def settings_import():

    import_marks()

    return RedirectResponse(
        "/settings",
        status_code=303,
    )


@router.post("/search", response_class=HTMLResponse)
async def search_post(request: Request):
    form = await request.form()

    query_text = str(form.get("query_text") or "").strip()
    search_mode = str(form.get("search_mode") or "similarity")
    classes = str(form.get("classes") or "").strip()

    only_active = form.get("only_active") == "1"

    try:
        threshold = int(form.get("threshold") or settings.default_similarity_threshold)
    except ValueError:
        threshold = settings.default_similarity_threshold

    try:
        limit = int(form.get("limit") or settings.default_search_limit)
    except ValueError:
        limit = settings.default_search_limit

    parsed_classes = ["ALL"]
    if classes:
        parsed_classes = [
            item.strip()
            for item in classes.split(",")
            if item.strip()
        ]

    results = []
    if query_text:
        results = search_marks(
            query_text=query_text,
            search_mode=search_mode,
            classes=parsed_classes,
            only_active=only_active,
            threshold=threshold,
            limit=limit,
            save_history=True,
        )
    
    # Perform risk analysis
    risk_analysis = None
    opinion = None
    if query_text:
        from app.analysis.registration_risk import analyze_registration_risk
        from app.analysis.opinion_builder import build_preliminary_opinion
        
        if results:
            risk_analysis = analyze_registration_risk(query_text, parsed_classes, results)
            opinion = build_preliminary_opinion(
                query_text=query_text,
                results=results,
                risk_score=risk_analysis["score"],
                risk_level=risk_analysis["risk_level"],
                reasons=risk_analysis["reasons"],
                recommendation=risk_analysis["recommendation"],
            )
        else:
            # Default risk analysis for zero results
            risk_analysis = {
                "query_text": query_text,
                "risk_level": "BAIXO",
                "score": 10,
                "summary": "Nenhuma marca idêntica foi localizada na base consultada com os critérios informados.",
                "reasons": ["Nenhum resultado encontrado na base consultada."],
                "recommendation": "O cenário preliminar é favorável quanto à identidade exata. Ainda assim, recomenda-se análise complementar por similaridade, fonética, classe e afinidade mercadológica.",
                "audit_trail": ["Zero resultados: Score base = 10"],
            }

    return templates.TemplateResponse(
        "search.html",
        {
            "request": request,
            "app_name": settings.app_name,
            "results": results,
            "query_text": query_text,
            "search_mode": search_mode,
            "classes": classes,
            "only_active": only_active,
            "threshold": threshold,
            "limit": limit,
            "risk_analysis": risk_analysis,
            "opinion": opinion,
        },
    )


@router.get("/process-monitor", response_class=HTMLResponse)
def process_monitor_page(request: Request):
    watched = repo.fetch_all(
        """
        SELECT wp.*, 
               im.status_text as current_status
        FROM watched_processes wp
        LEFT JOIN inpi_marks im ON wp.process_number = im.process_number
        ORDER BY wp.active DESC, wp.brand_name ASC
        """
    )

    return templates.TemplateResponse(
        "process_monitor.html",
        {
            "request": request,
            "app_name": settings.app_name,
            "watched": watched,
        },
    )


@router.get("/process-monitor/{process_id}", response_class=HTMLResponse)
def process_monitor_history(request: Request, process_id: int):
    watched = repo.get_watched_process(process_id)
    if not watched:
        return RedirectResponse("/process-monitor", status_code=303)
    
    events = repo.get_process_events(watched["process_number"])

    return templates.TemplateResponse(
        "process_monitor_history.html",
        {
            "request": request,
            "app_name": settings.app_name,
            "watched": watched,
            "events": events,
        },
    )


@router.get("/process-monitor/edit/{process_id}", response_class=HTMLResponse)
def process_monitor_edit(request: Request, process_id: int):
    watched = repo.get_watched_process(process_id)
    if not watched:
        return RedirectResponse("/process-monitor", status_code=303)

    return templates.TemplateResponse(
        "process_monitor_edit.html",
        {
            "request": request,
            "app_name": settings.app_name,
            "watched": watched,
        },
    )


@router.post("/process-monitor/create")
async def process_monitor_create(request: Request):

    form = await request.form()

    process_number = str(form.get("process_number") or "").strip()

    credential_ref = None

    password = str(form.get("inpi_password") or "").strip()

    if password:
        from app.security.credentials import save_inpi_password
        credential_ref = save_inpi_password(
            process_number,
            password,
        )

    repo.create_watched_process(
        {
            "process_number": process_number,
            "brand_name": form.get("brand_name"),
            "owner_name": form.get("owner_name"),
            "contact_phone": form.get("contact_phone"),
            "contact_email": form.get("contact_email"),
            "inpi_username": form.get("inpi_username"),
            "credential_ref": credential_ref,
            "notes": form.get("notes"),
            "active": 1 if form.get("active") == "1" else 0,
        }
    )

    return RedirectResponse("/process-monitor", status_code=303)


@router.post("/process-monitor/update/{process_id}")
async def process_monitor_update(request: Request, process_id: int):
    form = await request.form()
    
    repo.update_watched_process(
        process_id,
        {
            "brand_name": form.get("brand_name"),
            "owner_name": form.get("owner_name"),
            "contact_phone": form.get("contact_phone"),
            "contact_email": form.get("contact_email"),
            "inpi_username": form.get("inpi_username"),
            "notes": form.get("notes"),
            "active": 1 if form.get("active") == "1" else 0,
        }
    )

    return RedirectResponse("/process-monitor", status_code=303)


@router.post("/process-monitor/delete/{process_id}")
def process_monitor_delete(process_id: int):
    repo.delete_watched_process(process_id)
    return RedirectResponse("/process-monitor", status_code=303)


@router.post("/process-monitor/activate/{process_id}")
def process_monitor_activate(process_id: int):
    repo.activate_watched_process(process_id)
    return RedirectResponse("/process-monitor", status_code=303)


@router.post("/process-monitor/deactivate/{process_id}")
def process_monitor_deactivate(process_id: int):
    repo.deactivate_watched_process(process_id)
    return RedirectResponse("/process-monitor", status_code=303)


@router.get("/brand-monitor", response_class=HTMLResponse)
def brand_monitor_page(request: Request):
    watched = repo.fetch_all(
        "SELECT * FROM watched_brands ORDER BY active DESC, brand_name ASC"
    )

    return templates.TemplateResponse(
        "brand_monitor.html",
        {
            "request": request,
            "app_name": settings.app_name,
            "watched": watched,
        },
    )


@router.post("/brand-monitor/create")
async def brand_monitor_create(request: Request):
    from app.search.normalizer import normalize_text
    from app.search.phonetic_ptbr import phonetic_ptbr
    
    form = await request.form()
    
    brand_name = str(form.get("brand_name") or "").strip()
    brand_norm = normalize_text(brand_name)
    brand_phonetic = phonetic_ptbr(brand_name)
    
    repo.create_watched_brand({
        "brand_name": brand_name,
        "brand_name_normalized": brand_norm,
        "brand_name_phonetic": brand_phonetic,
        "nice_class": form.get("nice_class"),
        "similarity_threshold": int(form.get("similarity_threshold") or 85),
        "active": 1 if form.get("active") == "1" else 0,
    })

    return RedirectResponse("/brand-monitor", status_code=303)


@router.get("/brand-monitor/edit/{brand_id}", response_class=HTMLResponse)
def brand_monitor_edit(request: Request, brand_id: int):
    watched = repo.get_watched_brand(brand_id)
    if not watched:
        return RedirectResponse("/brand-monitor", status_code=303)

    return templates.TemplateResponse(
        "brand_monitor_edit.html",
        {
            "request": request,
            "app_name": settings.app_name,
            "watched": watched,
        },
    )


@router.post("/brand-monitor/update/{brand_id}")
async def brand_monitor_update(request: Request, brand_id: int):
    from app.search.normalizer import normalize_text
    from app.search.phonetic_ptbr import phonetic_ptbr
    
    form = await request.form()
    
    brand_name = str(form.get("brand_name") or "").strip()
    brand_norm = normalize_text(brand_name)
    brand_phonetic = phonetic_ptbr(brand_name)
    
    repo.update_watched_brand(
        brand_id,
        {
            "brand_name": brand_name,
            "brand_name_normalized": brand_norm,
            "brand_name_phonetic": brand_phonetic,
            "nice_class": form.get("nice_class"),
            "similarity_threshold": int(form.get("similarity_threshold") or 85),
            "active": 1 if form.get("active") == "1" else 0,
        }
    )

    return RedirectResponse("/brand-monitor", status_code=303)


@router.post("/brand-monitor/delete/{brand_id}")
def brand_monitor_delete(brand_id: int):
    repo.delete_watched_brand(brand_id)
    return RedirectResponse("/brand-monitor", status_code=303)


@router.post("/brand-monitor/activate/{brand_id}")
def brand_monitor_activate(brand_id: int):
    repo.activate_watched_brand(brand_id)
    return RedirectResponse("/brand-monitor", status_code=303)


@router.post("/brand-monitor/deactivate/{brand_id}")
def brand_monitor_deactivate(brand_id: int):
    repo.deactivate_watched_brand(brand_id)
    return RedirectResponse("/brand-monitor", status_code=303)


@router.get("/collisions", response_class=HTMLResponse)
def collisions_page(request: Request):
    from urllib.parse import parse_qs
    
    # Get query parameters for filtering
    query_params = parse_qs(str(request.url.query))
    unseen_only = query_params.get("unseen_only") == ["1"]
    min_score = None
    if query_params.get("min_score"):
        try:
            min_score = float(query_params["min_score"][0])
        except ValueError:
            pass
    nice_class = query_params.get("nice_class", [None])[0]
    
    filters = {}
    if unseen_only:
        filters["unseen_only"] = True
    if min_score:
        filters["min_score"] = min_score
    if nice_class:
        filters["nice_class"] = nice_class
    
    collisions = repo.get_collision_events(filters if filters else None)

    return templates.TemplateResponse(
        "collisions.html",
        {
            "request": request,
            "app_name": settings.app_name,
            "collisions": collisions,
            "unseen_only": unseen_only,
            "min_score": min_score,
            "nice_class": nice_class,
        },
    )


@router.post("/collisions/mark-seen/{event_id}")
def mark_collision_seen_route(event_id: int):
    repo.mark_collision_seen(event_id)
    return RedirectResponse("/collisions", status_code=303)


@router.post("/collisions/mark-all-seen")
def mark_all_collisions_seen():
    repo.mark_all_collisions_seen()
    return RedirectResponse("/collisions", status_code=303)


@router.get("/competitors", response_class=HTMLResponse)
def competitors_page(request: Request):
    companies = repo.get_all_watched_companies()
    return templates.TemplateResponse(
        "competitors.html",
        {
            "request": request,
            "app_name": settings.app_name,
            "companies": companies,
        },
    )


@router.post("/competitors/create")
async def competitors_create(request: Request):
    form = await request.form()
    company_name = str(form.get("company_name") or "").strip()
    
    if company_name:
        repo.create_watched_company(company_name)
    
    return RedirectResponse("/competitors", status_code=303)


@router.post("/competitors/delete/{company_id}")
def competitors_delete(company_id: int):
    repo.delete_watched_company(company_id)
    return RedirectResponse("/competitors", status_code=303)


@router.post("/competitors/activate/{company_id}")
def competitors_activate(company_id: int):
    repo.activate_watched_company(company_id)
    return RedirectResponse("/competitors", status_code=303)


@router.post("/competitors/deactivate/{company_id}")
def competitors_deactivate(company_id: int):
    repo.deactivate_watched_company(company_id)
    return RedirectResponse("/competitors", status_code=303)


@router.get("/competitors/{company_id}", response_class=HTMLResponse)
def competitors_detail(request: Request, company_id: int):
    company = repo.get_watched_company(company_id)
    events = repo.get_competitor_events(company_id)
    
    if not company:
        return RedirectResponse("/competitors", status_code=303)
    
    return templates.TemplateResponse(
        "competitors_detail.html",
        {
            "request": request,
            "app_name": settings.app_name,
            "company": company,
            "events": events,
        },
    )


@router.post("/competitors/{company_id}/mark-seen/{event_id}")
def competitors_mark_seen(company_id: int, event_id: int):
    repo.mark_competitor_event_seen(event_id)
    return RedirectResponse(f"/competitors/{company_id}", status_code=303)


@router.post("/competitors/{company_id}/mark-all-seen")
def competitors_mark_all_seen(company_id: int):
    repo.mark_all_competitor_events_seen(company_id)
    return RedirectResponse(f"/competitors/{company_id}", status_code=303)


@router.post("/generate-pdf")
async def generate_pdf(request: Request):
    from fastapi.responses import Response
    from app.reports.pdf_report import generate_pdf_report
    
    form = await request.form()
    
    query_text = str(form.get("query_text") or "").strip()
    search_mode = str(form.get("search_mode") or "similarity")
    classes = str(form.get("classes") or "").strip()
    
    only_active = form.get("only_active") == "1"
    
    try:
        threshold = int(form.get("threshold") or settings.default_similarity_threshold)
    except ValueError:
        threshold = settings.default_similarity_threshold
    
    try:
        limit = int(form.get("limit") or settings.default_search_limit)
    except ValueError:
        limit = settings.default_search_limit
    
    parsed_classes = ["ALL"]
    if classes:
        parsed_classes = [
            item.strip()
            for item in classes.split(",")
            if item.strip()
        ]
    
    # Perform search
    results = []
    if query_text:
        results = search_marks(
            query_text=query_text,
            search_mode=search_mode,
            classes=parsed_classes,
            only_active=only_active,
            threshold=threshold,
            limit=limit,
            save_history=False,  # Don't save history for PDF generation
        )
    
    # Perform risk analysis
    risk_analysis = None
    opinion = None
    if query_text and results:
        from app.analysis.registration_risk import analyze_registration_risk
        from app.analysis.opinion_builder import build_preliminary_opinion
        
        risk_analysis = analyze_registration_risk(query_text, parsed_classes, results)
        opinion = build_preliminary_opinion(
            query_text=query_text,
            results=results,
            risk_score=risk_analysis["score"],
            risk_level=risk_analysis["risk_level"],
            reasons=risk_analysis["reasons"],
            recommendation=risk_analysis["recommendation"],
        )
    
    # Generate PDF
    logo_path = None  # User will provide logo path later
    pdf_buffer = generate_pdf_report(
        query_text=query_text,
        results=results,
        risk_analysis=risk_analysis or {},
        opinion=opinion,
        logo_path=logo_path,
    )
    
    # Return PDF
    pdf_data = pdf_buffer.getvalue()
    return Response(
        content=pdf_data,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=analise_{query_text.replace(' ', '_')}.pdf"
        }
    )


@router.get("/process/{process_number}", response_class=HTMLResponse)
def process_timeline_page(request: Request, process_number: str):
    from app.timeline.timeline_service import build_process_timeline
    
    timeline_data = build_process_timeline(process_number)
    
    if not timeline_data["process"]:
        return RedirectResponse("/search", status_code=303)
    
    return templates.TemplateResponse(
        "process_timeline.html",
        {
            "request": request,
            "app_name": settings.app_name,
            "process": timeline_data["process"],
            "timeline": timeline_data["timeline"],
        },
    )


@router.post("/settings/create-demo-dispatches")
def create_demo_dispatches_route():

    create_demo_dispatches()

    return RedirectResponse("/dispatches", status_code=303)

@router.get("/dispatches", response_class=HTMLResponse)
def dispatches_page(request: Request):
    dispatches = repo.fetch_all(
        "SELECT * FROM dispatch_events ORDER BY seen ASC, detected_at DESC"
    )

    return templates.TemplateResponse(
        "dispatches.html",
        {
            "request": request,
            "app_name": settings.app_name,
            "dispatches": dispatches,
        },
    )


@router.post("/dispatches/mark-seen/{dispatch_id}")
def mark_dispatch_seen(dispatch_id: int):
    repo.execute(
        "UPDATE dispatch_events SET seen = 1 WHERE id = ?",
        (dispatch_id,),
    )
    return RedirectResponse("/dispatches", status_code=303)


@router.post("/dispatches/mark-all-seen")
def mark_all_dispatches_seen():
    repo.execute("UPDATE dispatch_events SET seen = 1 WHERE seen = 0")
    return RedirectResponse("/dispatches", status_code=303)


@router.get("/alerts", response_class=HTMLResponse)
def alerts_page(request: Request):
    alerts = repo.fetch_all(
        "SELECT * FROM alerts ORDER BY seen ASC, created_at DESC"
    )

    return templates.TemplateResponse(
        "alerts.html",
        {
            "request": request,
            "app_name": settings.app_name,
            "alerts": alerts,
        },
    )


@router.post("/alerts/mark-seen/{alert_id}")
def mark_alert_seen_route(alert_id: int):
    repo.mark_alert_seen(alert_id)
    return RedirectResponse("/alerts", status_code=303)


@router.post("/alerts/mark-all-seen")
def mark_all_alerts_seen():
    repo.mark_all_alerts_seen()
    return RedirectResponse("/alerts", status_code=303)


@router.get("/settings", response_class=HTMLResponse)
def settings_page(request: Request):
    raw_files = []
    for filename in [
        "MARCAS_DADOS_BIBLIOGRAFICOS.csv",
        "MARCAS_CLASSIFICACOES_NICE.csv",
        "MARCAS_DEPOSITANTES.csv",
        "MARCAS_DESPACHOS.csv",
    ]:
        path = RAW_DIR / filename
        raw_files.append(
            {
                "name": filename,
                "exists": path.exists(),
                "size_mb": round(path.stat().st_size / 1024 / 1024, 2) if path.exists() else 0,
            }
        )

    return templates.TemplateResponse(
        "settings.html",
        {
            "request": request,
            "app_name": settings.app_name,
            "db_path": SQLITE_DB_PATH,
            "raw_files": raw_files,
            "supabase_enabled": settings.supabase_enabled,
        },
    )


@router.get("/api/status")
def api_status():
    return {
        "app_name": settings.app_name,
        "total_marks": repo.count_table("inpi_marks"),
        "supabase_enabled": settings.supabase_enabled,
    }


@router.get("/api/dispatches/unseen-count")
def api_unseen_count():
    row = repo.fetch_one("SELECT COUNT(*) AS total FROM dispatch_events WHERE seen = 0")
    return {"unseen": int(row["total"] if row else 0)}