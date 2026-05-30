import time
from datetime import datetime

from app.core.logger import logger
from app.db import repositories as repo


def check_monitored_processes() -> dict:
    """
    Check all active watched processes for status changes.
    
    This function:
    1. Fetches all active watched processes
    2. For each process, finds the corresponding mark in the local database
    3. Compares the current status with the last known status
    4. If different, creates a process_event and an alert
    5. Updates the last_known_status and last_checked_at
    
    Returns:
        dict: Summary with monitored count, changed count, and duration
    """
    start_time = time.time()
    
    watched_processes = repo.get_active_watched_processes()
    monitored_count = len(watched_processes)
    changed_count = 0
    
    logger.info(f"Starting monitoring check for {monitored_count} processes")
    
    for watched in watched_processes:
        process_number = watched["process_number"]
        last_known_status = watched.get("last_known_status")
        
        # Find the current status in the local database
        mark = repo.fetch_one(
            "SELECT status_text FROM inpi_marks WHERE process_number = ?",
            (process_number,)
        )
        
        if not mark:
            logger.warning(f"Process {process_number} not found in local database")
            continue
        
        current_status = mark.get("status_text")
        
        # Compare status
        if current_status and current_status != last_known_status:
            logger.info(
                f"Status change detected for {process_number}: "
                f"{last_known_status or 'None'} -> {current_status}"
            )
            
            # Create process event
            repo.create_process_event({
                "process_number": process_number,
                "old_status": last_known_status,
                "new_status": current_status,
                "seen": 0,
            })
            
            # Create alert
            repo.create_alert({
                "title": "Mudança de status detectada",
                "description": (
                    f"Processo {process_number} mudou de:\n"
                    f"{last_known_status or 'Não definido'}\n"
                    f"para:\n{current_status}"
                ),
                "process_number": process_number,
                "event_type": "status_change",
                "seen": 0,
            })
            
            # Update watched process
            repo.update_watched_process_status(
                watched["id"],
                current_status
            )
            
            changed_count += 1
        else:
            # Just update the checked timestamp
            repo.update_watched_process_status(
                watched["id"],
                current_status or ""
            )
    
    duration = time.time() - start_time
    
    logger.info(
        f"Monitoring check completed: {monitored_count} monitored, "
        f"{changed_count} changed, {duration:.2f}s"
    )
    
    return {
        "monitored": monitored_count,
        "changed": changed_count,
        "duration": duration,
    }
