import time
from rapidfuzz import fuzz

from app.core.logger import logger
from app.db import repositories as repo
from app.search.normalizer import normalize_text, tokenize_brand
from app.search.phonetic_ptbr import phonetic_ptbr
from app.search.risk import classify_risk


def _calculate_collision_score(
    similarity_score: float,
    phonetic_match: bool,
    same_class: bool,
) -> float:
    """
    Calculate a composite collision score.
    
    Weighting:
    - Similarity score: 70%
    - Phonetic match: +15 if true
    - Same class: +15 if true
    """
    base_score = similarity_score * 0.7
    
    if phonetic_match:
        base_score += 15
    
    if same_class:
        base_score += 15
    
    return min(base_score, 100)


def _fts_query_from_text(text: str) -> str:
    """Generate FTS query from text."""
    tokens = [
        token
        for token in tokenize_brand(text)
        if len(token) >= 3
    ]

    if not tokens:
        return normalize_text(text)

    return " OR ".join(f'"{token}"' for token in tokens[:8])


def check_brand_collisions() -> dict:
    """
    Check all active watched brands for new collisions.
    
    This function:
    1. Fetches all active watched brands
    2. For each brand, searches for candidates using FTS
    3. Applies similarity scoring (fuzz.WRatio, fuzz.token_set_ratio)
    4. Applies phonetic matching
    5. Calculates collision score
    6. Creates collision_event when thresholds are met
    7. Deduplication is handled by UNIQUE constraint in database
    
    Returns:
        dict: Summary with watched count, candidates evaluated, new collisions, duration
    """
    start_time = time.time()
    
    watched_brands = repo.get_active_watched_brands()
    watched_count = len(watched_brands)
    candidates_evaluated = 0
    new_collisions = 0
    
    logger.info(f"Starting collision check for {watched_count} brands")
    
    for watched in watched_brands:
        watched_id = watched["id"]
        watched_name = watched["brand_name"]
        watched_norm = watched.get("brand_name_normalized") or normalize_text(watched_name)
        watched_phonetic = watched.get("brand_name_phonetic") or phonetic_ptbr(watched_name)
        watched_class = watched.get("nice_class")
        threshold = watched.get("similarity_threshold", 85)
        
        # Build FTS query
        fts_query = _fts_query_from_text(watched_name)
        
        # Load candidates using FTS
        candidates = repo.fetch_all(
            """
            SELECT m.*
            FROM inpi_marks_fts f
            JOIN inpi_marks m ON m.id = f.rowid
            WHERE inpi_marks_fts MATCH ?
            LIMIT 5000
            """,
            (fts_query,),
        )
        
        candidates_evaluated += len(candidates)
        
        for candidate in candidates:
            candidate_name = candidate.get("brand_name") or ""
            candidate_norm = candidate.get("brand_name_normalized") or ""
            candidate_phonetic = candidate.get("brand_name_phonetic") or ""
            candidate_class = candidate.get("nice_class")
            
            # Skip if it's the same brand
            if candidate_norm == watched_norm:
                continue
            
            # Calculate similarity scores
            similarity_score = max(
                fuzz.WRatio(watched_norm, candidate_norm),
                fuzz.token_set_ratio(watched_norm, candidate_norm),
            )
            
            # Check phonetic match
            phonetic_match = False
            if watched_phonetic == candidate_phonetic:
                phonetic_match = True
            else:
                phonetic_score = fuzz.token_set_ratio(watched_phonetic, candidate_phonetic)
                if phonetic_score >= 85:
                    phonetic_match = True
            
            # Check if classes are compatible
            same_class = False
            if watched_class and candidate_class:
                same_class = watched_class == candidate_class
            elif not watched_class or not candidate_class:
                # If either is not specified, consider compatible
                same_class = True
            
            # Calculate collision score
            collision_score = _calculate_collision_score(
                similarity_score,
                phonetic_match,
                same_class,
            )
            
            # Determine collision level
            collision_level = classify_risk(
                match_type="SIMILARIDADE" if phonetic_match else "SIMILARIDADE",
                score=collision_score,
                same_class=same_class,
                status_text=candidate.get("status_text"),
            )
            
            # Create event if thresholds are met
            if similarity_score >= threshold or collision_score >= 70:
                event_created = repo.create_collision_event({
                    "watched_brand_id": watched_id,
                    "watched_brand_name": watched_name,
                    "candidate_process_number": candidate.get("process_number"),
                    "candidate_brand_name": candidate_name,
                    "candidate_owner_name": candidate.get("owner_name"),
                    "candidate_nice_class": candidate_class,
                    "similarity_score": similarity_score,
                    "phonetic_match": 1 if phonetic_match else 0,
                    "collision_score": collision_score,
                    "collision_level": collision_level,
                    "seen": 0,
                })
                
                if event_created:
                    # Create alert
                    repo.create_alert({
                        "title": "Nova colidência encontrada",
                        "description": (
                            f"Marca monitorada:\n{watched_name}\n\n"
                            f"Nova marca detectada:\n{candidate_name}\n\n"
                            f"Classe: {candidate_class or 'N/A'}\n"
                            f"Score: {collision_score:.1f}\n"
                            f"Processo: {candidate.get('process_number')}"
                        ),
                        "process_number": candidate.get("process_number"),
                        "event_type": "COLLISION",
                        "seen": 0,
                    })
                    
                    new_collisions += 1
        
        # Update scan time
        repo.update_watched_brand_scan_time(watched_id)
    
    duration = time.time() - start_time
    
    logger.info(
        f"Collision check completed: {watched_count} watched, "
        f"{candidates_evaluated} candidates evaluated, "
        f"{new_collisions} new collisions, {duration:.2f}s"
    )
    
    return {
        "watched_brands": watched_count,
        "candidates_evaluated": candidates_evaluated,
        "new_collisions": new_collisions,
        "duration": duration,
    }
