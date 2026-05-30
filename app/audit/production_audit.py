from datetime import datetime
from pathlib import Path

from app.db import repositories as repo
from app.search.engine import search_marks
from app.monitoring.process_monitor import check_monitored_processes
from app.monitoring.collision_monitor import check_brand_collisions
from app.monitoring.competitor_monitor import check_competitors
from app.timeline.timeline_service import build_process_timeline
from app.reports.pdf_report import generate_pdf_report


def run_production_audit():
    """Run complete production readiness audit."""
    
    print("=" * 60)
    print("RADAR IMPEERIUM - PRODUCTION AUDIT")
    print("=" * 60)
    print()
    
    audit_results = {
        "database": audit_database(),
        "search": audit_search(),
        "monitoring": audit_monitoring(),
        "alerts": audit_alerts(),
        "dashboard": audit_dashboard(),
        "timeline": audit_timeline(),
        "pdf": audit_pdf(),
    }
    
    print()
    print("=" * 60)
    print("AUDIT SUMMARY")
    print("=" * 60)
    print()
    
    total_checks = 0
    total_pass = 0
    total_warning = 0
    total_fail = 0
    
    for module, results in audit_results.items():
        status = results["status"]
        total_checks += 1
        if status == "PASS":
            total_pass += 1
        elif status == "WARNING":
            total_warning += 1
        else:
            total_fail += 1
        
        print(f"{module.upper()}: {status}")
        for check, check_status in results["checks"].items():
            print(f"  - {check}: {check_status}")
    
    print()
    print(f"Total Checks: {total_checks}")
    print(f"PASS: {total_pass}")
    print(f"WARNING: {total_warning}")
    print(f"FAIL: {total_fail}")
    print()
    
    # Generate report
    generate_audit_report(audit_results, total_pass, total_warning, total_fail)
    
    # Final verdict
    if total_fail == 0:
        print("✓ SYSTEM READY FOR PRODUCTION")
    else:
        print("✗ SYSTEM NOT READY FOR PRODUCTION")


def audit_database() -> dict:
    """Audit database statistics."""
    print("Auditing Database...")
    
    checks = {}
    
    try:
        total_marks = repo.count_table("inpi_marks")
        checks["Total marks"] = f"PASS ({total_marks})"
    except Exception as e:
        checks["Total marks"] = f"FAIL ({str(e)})"
    
    try:
        classes = repo.fetch_all("SELECT DISTINCT nice_class FROM inpi_marks WHERE nice_class IS NOT NULL")
        checks["Total classes"] = f"PASS ({len(classes)})"
    except Exception as e:
        checks["Total classes"] = f"FAIL ({str(e)})"
    
    try:
        owners = repo.fetch_all("SELECT DISTINCT owner_name FROM inpi_marks WHERE owner_name IS NOT NULL")
        checks["Total owners"] = f"PASS ({len(owners)})"
    except Exception as e:
        checks["Total owners"] = f"FAIL ({str(e)})"
    
    try:
        watched_processes = repo.fetch_one(
            "SELECT COUNT(*) AS total FROM watched_processes WHERE active = 1"
        )["total"]
        checks["Watched processes"] = f"PASS ({watched_processes})"
    except Exception as e:
        checks["Watched processes"] = f"FAIL ({str(e)})"
    
    try:
        watched_brands = repo.fetch_one(
            "SELECT COUNT(*) AS total FROM watched_brands WHERE active = 1"
        )["total"]
        checks["Watched brands"] = f"PASS ({watched_brands})"
    except Exception as e:
        checks["Watched brands"] = f"FAIL ({str(e)})"
    
    try:
        watched_companies = repo.fetch_one(
            "SELECT COUNT(*) AS total FROM watched_companies WHERE active = 1"
        )["total"]
        checks["Watched companies"] = f"PASS ({watched_companies})"
    except Exception as e:
        checks["Watched companies"] = f"FAIL ({str(e)})"
    
    # Determine overall status
    status = "PASS"
    for check, result in checks.items():
        if "FAIL" in result:
            status = "FAIL"
            break
        elif "WARNING" in result:
            status = "WARNING"
    
    return {"status": status, "checks": checks}


def audit_search() -> dict:
    """Audit search functionality."""
    print("Auditing Search...")
    
    checks = {}
    
    # Test FTS search
    try:
        results = search_marks("test", "all_words", ["ALL"], False, 85, 10, False)
        checks["FTS search"] = f"PASS (returned {len(results)} results)"
    except Exception as e:
        checks["FTS search"] = f"FAIL ({str(e)})"
    
    # Test similarity search
    try:
        results = search_marks("test", "similarity", ["ALL"], False, 85, 10, False)
        checks["Similarity search"] = f"PASS (returned {len(results)} results)"
    except Exception as e:
        checks["Similarity search"] = f"FAIL ({str(e)})"
    
    # Test phonetic search
    try:
        results = search_marks("test", "phonetic", ["ALL"], False, 85, 10, False)
        checks["Phonetic search"] = f"PASS (returned {len(results)} results)"
    except Exception as e:
        checks["Phonetic search"] = f"FAIL ({str(e)})"
    
    # Determine overall status
    status = "PASS"
    for check, result in checks.items():
        if "FAIL" in result:
            status = "FAIL"
            break
        elif "WARNING" in result:
            status = "WARNING"
    
    return {"status": status, "checks": checks}


def audit_monitoring() -> dict:
    """Audit monitoring modules."""
    print("Auditing Monitoring...")
    
    checks = {}
    
    # Test process monitor
    try:
        result = check_monitored_processes()
        checks["Process monitor"] = f"PASS (monitored: {result['monitored']}, changed: {result['changed']})"
    except Exception as e:
        checks["Process monitor"] = f"FAIL ({str(e)})"
    
    # Test collision monitor
    try:
        result = check_brand_collisions()
        checks["Collision monitor"] = f"PASS (watched: {result['watched_brands']}, new: {result['new_collisions']})"
    except Exception as e:
        checks["Collision monitor"] = f"FAIL ({str(e)})"
    
    # Test competitor monitor
    try:
        result = check_competitors()
        checks["Competitor monitor"] = f"PASS (watched: {result['watched_companies']}, new: {result['new_events']})"
    except Exception as e:
        checks["Competitor monitor"] = f"FAIL ({str(e)})"
    
    # Determine overall status
    status = "PASS"
    for check, result in checks.items():
        if "FAIL" in result:
            status = "FAIL"
            break
        elif "WARNING" in result:
            status = "WARNING"
    
    return {"status": status, "checks": checks}


def audit_alerts() -> dict:
    """Audit alerts system."""
    print("Auditing Alerts...")
    
    checks = {}
    
    try:
        total_alerts = repo.count_table("alerts")
        checks["Total alerts"] = f"PASS ({total_alerts})"
    except Exception as e:
        checks["Total alerts"] = f"FAIL ({str(e)})"
    
    try:
        unseen_alerts = repo.fetch_one(
            "SELECT COUNT(*) AS total FROM alerts WHERE seen = 0"
        )["total"]
        checks["Unseen alerts"] = f"PASS ({unseen_alerts})"
    except Exception as e:
        checks["Unseen alerts"] = f"FAIL ({str(e)})"
    
    # Determine overall status
    status = "PASS"
    for check, result in checks.items():
        if "FAIL" in result:
            status = "FAIL"
            break
        elif "WARNING" in result:
            status = "WARNING"
    
    return {"status": status, "checks": checks}


def audit_dashboard() -> dict:
    """Audit dashboard queries."""
    print("Auditing Dashboard...")
    
    checks = {}
    
    try:
        total_marks = repo.count_table("inpi_marks")
        checks["Marks count"] = f"PASS ({total_marks})"
    except Exception as e:
        checks["Marks count"] = f"FAIL ({str(e)})"
    
    try:
        watched_processes = repo.fetch_one(
            "SELECT COUNT(*) AS total FROM watched_processes WHERE active = 1"
        )["total"]
        checks["Watched processes count"] = f"PASS ({watched_processes})"
    except Exception as e:
        checks["Watched processes count"] = f"FAIL ({str(e)})"
    
    try:
        unseen_alerts = repo.fetch_one(
            "SELECT COUNT(*) AS total FROM alerts WHERE seen = 0"
        )["total"]
        checks["Unseen alerts count"] = f"PASS ({unseen_alerts})"
    except Exception as e:
        checks["Unseen alerts count"] = f"FAIL ({str(e)})"
    
    # Determine overall status
    status = "PASS"
    for check, result in checks.items():
        if "FAIL" in result:
            status = "FAIL"
            break
        elif "WARNING" in result:
            status = "WARNING"
    
    return {"status": status, "checks": checks}


def audit_timeline() -> dict:
    """Audit timeline functionality."""
    print("Auditing Timeline...")
    
    checks = {}
    
    try:
        # Get a sample process number
        sample = repo.fetch_one("SELECT process_number FROM inpi_marks LIMIT 1")
        if sample:
            timeline = build_process_timeline(sample["process_number"])
            checks["Timeline loading"] = f"PASS (returned {len(timeline['timeline'])} events)"
        else:
            checks["Timeline loading"] = "WARNING (no sample process found)"
    except Exception as e:
        checks["Timeline loading"] = f"FAIL ({str(e)})"
    
    # Determine overall status
    status = "PASS"
    for check, result in checks.items():
        if "FAIL" in result:
            status = "FAIL"
            break
        elif "WARNING" in result:
            status = "WARNING"
    
    return {"status": status, "checks": checks}


def audit_pdf() -> dict:
    """Audit PDF generation."""
    print("Auditing PDF...")
    
    checks = {}
    
    try:
        # Test PDF generation with sample data
        pdf_buffer = generate_pdf_report(
            query_text="TEST",
            results=[],
            risk_analysis={"score": 50, "risk_level": "MODERADO", "summary": "Test", "reasons": [], "recommendation": "Test"},
            opinion=None,
            logo_path=None,
        )
        pdf_data = pdf_buffer.getvalue()
        checks["PDF generation"] = f"PASS (generated {len(pdf_data)} bytes)"
    except Exception as e:
        checks["PDF generation"] = f"FAIL ({str(e)})"
    
    # Determine overall status
    status = "PASS"
    for check, result in checks.items():
        if "FAIL" in result:
            status = "FAIL"
            break
        elif "WARNING" in result:
            status = "WARNING"
    
    return {"status": status, "checks": checks}


def generate_audit_report(audit_results, total_pass, total_warning, total_fail):
    """Generate PRODUCTION_AUDIT_REPORT.md."""
    
    report_path = Path("PRODUCTION_AUDIT_REPORT.md")
    
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("# PRODUCTION AUDIT REPORT\n\n")
        f.write(f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write(f"**System:** Radar Impeerium INPI v1.0\n\n")
        f.write("---\n\n")
        
        f.write("## SUMMARY\n\n")
        f.write(f"- Total Checks: {total_pass + total_warning + total_fail}\n")
        f.write(f"- PASS: {total_pass}\n")
        f.write(f"- WARNING: {total_warning}\n")
        f.write(f"- FAIL: {total_fail}\n\n")
        
        if total_fail == 0:
            f.write("## VERDICT: READY FOR PRODUCTION ✓\n\n")
        else:
            f.write("## VERDICT: NOT READY FOR PRODUCTION ✗\n\n")
        
        f.write("---\n\n")
        
        for module, results in audit_results.items():
            f.write(f"## {module.upper()}\n\n")
            f.write(f"**Status:** {results['status']}\n\n")
            f.write("### Checks\n\n")
            for check, result in results["checks"].items():
                f.write(f"- {check}: {result}\n")
            f.write("\n")
            f.write("---\n\n")
        
        f.write("## CONCLUSION\n\n")
        if total_fail == 0:
            f.write("The Radar Impeerium INPI system has passed all production readiness checks.\n\n")
            f.write("The system is declared READY FOR PRODUCTION LOCAL DEPLOYMENT.\n\n")
        else:
            f.write("The Radar Impeerium INPI system has failed some production readiness checks.\n\n")
            f.write("Please address the FAIL items before deploying to production.\n\n")
    
    print(f"\nReport generated: {report_path.absolute()}")
