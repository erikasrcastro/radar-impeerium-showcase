from app.db import repositories as repo


def _categorize_event(dispatch_code: str | None, dispatch_text: str | None) -> str:
    """
    Categorize event based on dispatch code or text.
    
    Returns:
        'concession' - Green
        'publication' - Yellow
        'archival' - Red
        'administrative' - Blue
    """
    if not dispatch_code and not dispatch_text:
        return 'administrative'
    
    code = (dispatch_code or "").upper()
    text = (dispatch_text or "").upper()
    
    # Concession codes
    concession_keywords = [
        'CONCEDIDO', 'REGISTRO', 'CERTIDÃO', 'EXPEDIÇÃO', 'PUBLICAÇÃO DE CONCESSÃO'
    ]
    for keyword in concession_keywords:
        if keyword in code or keyword in text:
            return 'concession'
    
    # Publication codes
    publication_keywords = [
        'PUBLICADO', 'OPOSIÇÃO', 'PUBLICAÇÃO', 'RPI', 'DESPACHO DE PUBLICAÇÃO'
    ]
    for keyword in publication_keywords:
        if keyword in code or keyword in text:
            return 'publication'
    
    # Archival codes
    archival_keywords = [
        'ARQUIVADO', 'DEFERIDO', 'INDEFERIDO', 'CANCELADO', 'EXTINTO', 'CADUCO'
    ]
    for keyword in archival_keywords:
        if keyword in code or keyword in text:
            return 'archival'
    
    # Default to administrative
    return 'administrative'


def build_process_timeline(process_number: str) -> dict:
    """
    Build a complete timeline for a process.
    
    Combines:
    - Dispatch events from dispatch_events table
    - Process status changes from process_events table
    
    Returns:
        dict with process info and timeline events sorted chronologically
    """
    # Get process basic info
    process = repo.fetch_one(
        "SELECT * FROM inpi_marks WHERE process_number = ?",
        (process_number,),
    )
    
    if not process:
        return {
            "process": None,
            "timeline": [],
        }
    
    # Get dispatch events
    dispatch_events = repo.fetch_all(
        """
        SELECT 
            dispatch_date as event_date,
            dispatch_code,
            dispatch_text as description,
            'dispatch' as source,
            rpi_number
        FROM dispatch_events
        WHERE process_number = ?
        ORDER BY dispatch_date DESC
        """,
        (process_number,),
    )
    
    # Get process status change events
    status_events = repo.fetch_all(
        """
        SELECT 
            event_date,
            NULL as dispatch_code,
            'Status alterado de ' || COALESCE(old_status, 'N/A') || ' para ' || new_status as description,
            'status_change' as source,
            NULL as rpi_number
        FROM process_events
        WHERE process_number = ?
        ORDER BY event_date DESC
        """,
        (process_number,),
    )
    
    # Combine all events
    all_events = []
    
    for event in dispatch_events:
        all_events.append({
            "event_date": event.get("event_date"),
            "dispatch_code": event.get("dispatch_code"),
            "description": event.get("description"),
            "source": event.get("source"),
            "rpi_number": event.get("rpi_number"),
            "category": _categorize_event(event.get("dispatch_code"), event.get("description")),
        })
    
    for event in status_events:
        all_events.append({
            "event_date": event.get("event_date"),
            "dispatch_code": event.get("dispatch_code"),
            "description": event.get("description"),
            "source": event.get("source"),
            "rpi_number": event.get("rpi_number"),
            "category": "administrative",  # Status changes are administrative
        })
    
    # Sort by date descending (most recent first)
    all_events.sort(key=lambda x: x.get("event_date") or "", reverse=True)
    
    return {
        "process": process,
        "timeline": all_events,
    }
