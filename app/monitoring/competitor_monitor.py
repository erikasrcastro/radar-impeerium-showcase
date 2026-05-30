from app.db import repositories as repo


def check_competitors() -> dict:
    """
    Check for new trademarks and registrations from watched companies.
    
    Returns:
        dict with summary statistics
    """
    companies = repo.get_active_watched_companies()
    
    total_companies = len(companies)
    total_new_events = 0
    total_alerts = 0
    
    for company in companies:
        company_id = company["id"]
        company_name = company["company_name"]
        
        # Search for marks with this owner name
        marks = repo.fetch_all(
            """
            SELECT process_number, brand_name, nice_class, status_text, deposit_date
            FROM inpi_marks
            WHERE owner_name LIKE ?
            ORDER BY deposit_date DESC
            LIMIT 1000
            """,
            (f"%{company_name}%",),
        )
        
        for mark in marks:
            # Create event if new
            event_data = {
                "watched_company_id": company_id,
                "company_name": company_name,
                "process_number": mark["process_number"],
                "brand_name": mark["brand_name"],
                "nice_class": mark["nice_class"],
                "status_text": mark["status_text"],
                "deposit_date": mark["deposit_date"],
                "seen": 0,
            }
            
            is_new = repo.create_competitor_event(event_data)
            
            if is_new:
                total_new_events += 1
                
                # Create alert
                alert_title = f"Nova marca de {company_name}"
                alert_description = f"Nova marca '{mark['brand_name']}' encontrada para o titular {company_name}. Processo: {mark['process_number']}, Classe: {mark['nice_class']}"
                
                repo.create_alert({
                    "title": alert_title,
                    "description": alert_description,
                    "process_number": mark["process_number"],
                    "event_type": "COMPETITOR",
                    "seen": 0,
                })
                
                total_alerts += 1
    
    return {
        "watched_companies": total_companies,
        "new_events": total_new_events,
        "alerts_created": total_alerts,
    }
