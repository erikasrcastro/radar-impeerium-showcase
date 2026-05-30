from typing import List, Dict
from app.analysis.distinctive_tokens import (
    extract_distinctive_tokens,
    has_distinctive_conflict,
    calculate_distinctive_similarity,
)


def _is_active_status(status_text: str | None) -> bool:
    """Check if status indicates active registration."""
    if not status_text:
        return False
    
    status = status_text.upper()
    active_keywords = [
        "REGISTRO EM VIGOR",
        "REGISTRADO",
        "VIGENTE",
        "CONCEDIDO",
    ]
    
    for keyword in active_keywords:
        if keyword in status:
            return True
    
    return False


def _is_pending_status(status_text: str | None) -> bool:
    """Check if status indicates pending examination."""
    if not status_text:
        return False
    
    status = status_text.upper()
    pending_keywords = [
        "AGUARDANDO EXAME",
        "EM EXAME",
        "PENDENTE",
        "SOB EXAME",
    ]
    
    for keyword in pending_keywords:
        if keyword in status:
            return True
    
    return False


def build_preliminary_opinion(
    query_text: str,
    results: List[Dict],
    risk_score: int,
    risk_level: str,
    reasons: List[str],
    recommendation: str,
) -> Dict:
    """
    Build a structured preliminary opinion based on risk analysis.
    Updated to reflect distinctive token analysis.
    
    Returns:
        dict with summary, legal_risk, conflict_count, main_conflicts, strengths, weaknesses, recommendation, conclusion
    """
    # Count conflicts by risk level
    critical_count = 0
    high_count = 0
    moderate_count = 0
    low_count = 0
    
    active_count = 0
    pending_count = 0
    
    same_class_count = 0
    phonetic_count = 0
    exact_count = 0
    
    relevant_conflict_count = 0
    secondary_conflict_count = 0
    descriptive_conflict_count = 0
    
    query_distinctive, query_weak = extract_distinctive_tokens(query_text)
    
    for result in results[:20]:
        risk = result.get("risk_level", "").upper()
        status = result.get("status_text", "")
        match_type = result.get("match_type", "").upper()
        same_class = result.get("same_class", False)
        brand_name = result.get("brand_name") or ""
        
        if "CRÍTICO" in risk or "ALTO COM ATENCAO" in risk:
            critical_count += 1
        elif "ALTO" in risk:
            high_count += 1
        elif "MODERADO" in risk:
            moderate_count += 1
        else:
            low_count += 1
        
        if _is_active_status(status):
            active_count += 1
        elif _is_pending_status(status):
            pending_count += 1
        
        if same_class:
            same_class_count += 1
        
        if "FONETICA" in match_type:
            phonetic_count += 1
        elif "EXATA" in match_type:
            exact_count += 1
        
        # Check distinctive conflict and categorize
        has_distinctive = has_distinctive_conflict(query_text, brand_name)
        distinctive_sim = calculate_distinctive_similarity(query_text, brand_name)
        
        if has_distinctive and distinctive_sim >= 90:
            relevant_conflict_count += 1
        elif has_distinctive and distinctive_sim >= 50:
            secondary_conflict_count += 1
        elif not has_distinctive and query_weak:
            descriptive_conflict_count += 1
    
    total_conflicts = len(results)
    
    # Initialize lists
    main_conflicts = []
    strengths = []
    weaknesses = []
    
    # Build summary - updated narrative
    if risk_level == "CRÍTICO":
        if relevant_conflict_count > 0:
            summary = "Foram identificados conflitos severos no núcleo distintivo com marcas registradas e pedidos pendentes que indicam alto risco de oposição."
        else:
            summary = "Foram identificados conflitos severos, mas não no núcleo distintivo da marca. O risco pode ser mitigado com ajustes."
    elif risk_level == "ALTO":
        if relevant_conflict_count > 0:
            summary = "Foram identificados conflitos relevantes no núcleo distintivo com marcas registradas e pedidos pendentes."
        else:
            summary = "Foram identificados conflitos relevantes, mas não no núcleo distintivo. O risco pode ser mitigado com ajustes."
    elif risk_level == "ATENÇÃO":
        if descriptive_conflict_count > 0 and relevant_conflict_count == 0:
            summary = "Foram identificados conflitos que requerem análise cuidadosa, principalmente em termos descritivos genéricos."
        else:
            summary = "Foram identificados conflitos que requerem análise cuidadosa antes do depósito."
    elif risk_level == "MODERADO":
        if descriptive_conflict_count > 0 and relevant_conflict_count == 0:
            summary = "Foram identificados conflitos apenas em termos descritivos genéricos, que não carregam peso decisivo. Risco moderado."
        else:
            summary = "Foram identificados conflitos de moderada intensidade que merecem atenção."
    else:  # BAIXO
        summary = "Não foram identificados conflitos significativos no núcleo distintivo da marca."
    
    # Build legal risk description
    if risk_level == "CRÍTICO":
        if relevant_conflict_count > 0:
            legal_risk = "Elevado risco de oposição, indeferimento ou disputa administrativa devido a conflito no núcleo distintivo."
        else:
            legal_risk = "Risco elevado, mas não no núcleo distintivo. Pode ser mitigado com ajustes."
    elif risk_level == "ALTO":
        if relevant_conflict_count > 0:
            legal_risk = "Risco relevante de conflito no núcleo distintivo que pode gerar oposição."
        else:
            legal_risk = "Risco relevante, mas não no núcleo distintivo. Pode ser mitigado com ajustes."
    elif risk_level == "ATENÇÃO":
        legal_risk = "Risco que requer análise cuidadosa antes do depósito."
    elif risk_level == "MODERADO":
        legal_risk = "Risco moderado que pode ser mitigado com ajustes."
    else:
        legal_risk = "Risco aparentemente baixo."
    
    # Build main conflicts
    main_conflicts = []
    if relevant_conflict_count > 0:
        main_conflicts.append(f"{relevant_conflict_count} conflito(s) relevante(s) no núcleo distintivo")
    if secondary_conflict_count > 0:
        main_conflicts.append(f"{secondary_conflict_count} conflito(s) secundário(s) com similaridade parcial")
    if descriptive_conflict_count > 0:
        main_conflicts.append(f"{descriptive_conflict_count} conflito(s) apenas em termos descritivos (baixo peso)")
    if critical_count > 0:
        main_conflicts.append(f"{critical_count} conflito(s) de risco crítico")
    if high_count > 0:
        main_conflicts.append(f"{high_count} conflito(s) de risco alto")
    if exact_count > 0:
        main_conflicts.append(f"{exact_count} marca(s) idêntica(s) ou muito semelhante(s)")
    if same_class_count > 0:
        main_conflicts.append(f"{same_class_count} conflito(s) em classe igual")
    if active_count > 0:
        main_conflicts.append(f"{active_count} registro(s) ativo(s)")
    
    if not main_conflicts:
        main_conflicts.append("Nenhum conflito significativo identificado")
    
    # Build strengths
    if exact_count == 0:
        strengths.append("Ausência de marca idêntica registrada")
    if relevant_conflict_count == 0:
        strengths.append("Ausência de conflitos relevantes no núcleo distintivo")
    if critical_count == 0:
        strengths.append("Ausência de conflitos críticos no núcleo distintivo")
    if active_count == 0:
        strengths.append("Ausência de registros ativos em conflito no núcleo distintivo")
    if same_class_count == 0:
        strengths.append("Ausência de conflitos em classe igual no núcleo distintivo")
    if phonetic_count == 0:
        strengths.append("Ausência de conflitos fonéticos no núcleo distintivo")
    
    if not strengths:
        strengths.append("Não foram identificados pontos favoráveis significativos")
    
    # Build weaknesses
    if relevant_conflict_count > 0:
        weaknesses.append("Presença de conflitos relevantes no núcleo distintivo")
    if secondary_conflict_count > 0:
        weaknesses.append("Presença de conflitos secundários com similaridade parcial")
    if descriptive_conflict_count > 0:
        weaknesses.append("Presença de conflitos apenas em termos descritivos")
    if critical_count > 0:
        weaknesses.append("Presença de conflitos críticos")
    if high_count > 0:
        weaknesses.append("Presença de conflitos de alto risco")
    if exact_count > 0:
        weaknesses.append("Existência de marca idêntica ou muito semelhante")
    if same_class_count > 0:
        weaknesses.append("Classe coincidente com marcas existentes")
    if active_count > 0:
        weaknesses.append("Registros ativos em conflito")
    if phonetic_count > 0:
        weaknesses.append("Alta proximidade fonética")
    if pending_count > 0:
        weaknesses.append("Processos pendentes que podem gerar conflito futuro")
    
    if not weaknesses:
        weaknesses.append("Não foram identificados pontos desfavoráveis significativos")
    
    # Build conclusion
    if risk_level == "CRÍTICO":
        if relevant_conflict_count > 0:
            conclusion = "A marca apresenta risco elevado de oposição ou indeferimento devido a conflito no núcleo distintivo. Não é recomendável prosseguir sem revisão jurídica aprofundada."
        else:
            conclusion = "A marca apresenta risco elevado, mas não no núcleo distintivo. O risco pode ser mitigado com ajustes no nome."
    elif risk_level == "ALTO":
        if relevant_conflict_count > 0:
            conclusion = "A marca apresenta risco relevante de oposição ou indeferimento devido a conflito no núcleo distintivo. Recomenda-se análise estratégica antes do depósito."
        else:
            conclusion = "A marca apresenta risco relevante, mas não no núcleo distintivo. Recomenda-se análise estratégica antes do depósito."
    elif risk_level == "MODERADO":
        conclusion = "A marca apresenta risco moderado que pode ser mitigado com ajustes no nome ou especificação da classe."
    else:
        conclusion = "A marca apresenta risco aparentemente baixo. Ainda assim, recomenda-se revisão humana antes do depósito."
    
    return {
        "query_text": query_text,
        "summary": summary,
        "legal_risk": legal_risk,
        "conflict_count": total_conflicts,
        "main_conflicts": main_conflicts,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "recommendation": recommendation,
        "conclusion": conclusion,
    }
