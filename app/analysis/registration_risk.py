from typing import List, Dict
from app.analysis.distinctive_tokens import (
    extract_distinctive_tokens,
    has_distinctive_conflict,
    calculate_distinctive_similarity,
    normalize_text,
)


def _get_risk_level_from_score(score: int) -> str:
    """Convert numeric score to risk level based on INPI methodology."""
    if score <= 19:
        return "BAIXO"
    elif score <= 39:
        return "MODERADO"
    elif score <= 59:
        return "ATENÇÃO"
    elif score <= 79:
        return "ALTO"
    else:
        return "CRÍTICO"


def _is_related_class(class1: str | None, class2: str | None) -> bool:
    """
    Check if two Nice classes are related.
    Simple implementation: same class or within 2 classes.
    """
    if not class1 or not class2:
        return False
    
    try:
        c1 = int(class1)
        c2 = int(class2)
        return abs(c1 - c2) <= 2
    except (ValueError, TypeError):
        return class1 == class2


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


def calculate_general_risk_score(
    query_text: str,
    selected_classes: List[str] | None,
    results: List[Dict],
) -> tuple[int, List[str]]:
    """
    Calculate general risk score based on INPI methodology.
    
    Returns:
        tuple: (score, audit_trail)
    
    ETAPA 1: Identidade Absoluta (CRÍTICO MÁXIMO = 100)
    ETAPA 2: Núcleo Distintivo (80% / 20%)
    ETAPA 3: Similaridade do Núcleo
    ETAPA 4: Fonética do Núcleo
    ETAPA 5: Classe Nice (+25/+15/+5)
    ETAPA 6: Status (+20/+15/+10/+2/+1)
    ETAPA 7: Força Marcária (marcas notórias)
    """
    if not results:
        return 0, []
    
    audit_trail = []
    
    # ETAPA 1: Check for absolute identity first
    query_normalized = normalize_text(query_text)
    
    for result in results[:20]:
        brand_name = result.get("brand_name") or ""
        brand_normalized = normalize_text(brand_name)
        
        if query_normalized == brand_normalized:
            # Identidade absoluta - CRÍTICO MÁXIMO
            audit_trail.append("Identidade absoluta detectada: Score = 100")
            return 100, audit_trail
    
    # If no absolute identity, proceed with detailed analysis
    score = 0
    
    # Extract distinctive tokens from query
    query_distinctive, query_weak = extract_distinctive_tokens(query_text)
    
    for result in results[:20]:
        brand_name = result.get("brand_name") or ""
        same_class = result.get("same_class", False)
        status_text = result.get("status_text", "")
        nice_class = result.get("nice_class", "")
        
        # ETAPA 2: Extract distinctive tokens from result
        result_distinctive, result_weak = extract_distinctive_tokens(brand_name)
        
        # ETAPA 3: Calculate distinctive similarity
        distinctive_sim = calculate_distinctive_similarity(query_text, brand_name)
        
        # Base score from distinctive similarity (80% weight)
        distinctive_score = distinctive_sim * 0.8
        if distinctive_score > 0:
            audit_trail.append(f"Similaridade distintiva ({distinctive_sim:.1f}%): +{distinctive_score:.1f}")
        
        # ETAPA 4: Phonetic of distinctive core only
        # (phonetic already handled by search engine, we use the match_type)
        match_type = result.get("match_type", "").upper()
        
        # ETAPA 5: Class contribution
        class_score = 0
        if same_class:
            class_score = 25
            audit_trail.append(f"Mesma classe: +25")
        elif selected_classes and nice_class and _is_related_class(selected_classes[0], nice_class):
            class_score = 15
            audit_trail.append(f"Classe relacionada: +15")
        else:
            class_score = 5
            audit_trail.append(f"Classe distante: +5")
        
        # ETAPA 6: Status contribution
        status_score = 0
        if _is_active_status(status_text):
            status_score = 20
            audit_trail.append(f"Registro em vigor: +20")
        elif _is_pending_status(status_text):
            status_score = 15
            audit_trail.append(f"Pedido pendente: +15")
        elif "OPOSIÇÃO" in status_text.upper():
            status_score = 10
            audit_trail.append(f"Oposição: +10")
        elif "ARQUIVADO" in status_text.upper():
            status_score = 2
            audit_trail.append(f"Arquivado: +2")
        elif "INDEFERIDO" in status_text.upper():
            status_score = 1
            audit_trail.append(f"Indeferido: +1")
        
        # Calculate total score for this result
        result_score = distinctive_score + class_score + status_score
        
        # ETAPA 7: Check for notable brands (future enhancement)
        # For now, we'll just use the calculated score
        
        score += result_score
    
    # Cap at 100
    final_score = min(int(score), 100)
    audit_trail.append(f"Score final: {final_score}/100")
    
    return final_score, audit_trail


def build_risk_reasons(
    query_text: str,
    selected_classes: List[str] | None,
    results: List[Dict],
) -> List[str]:
    """
    Generate textual reasons for the risk assessment based on INPI methodology.
    """
    if not results:
        return []
    
    reasons = set()
    top_results = results[:20]
    
    # Check for absolute identity
    query_normalized = normalize_text(query_text)
    has_absolute_identity = False
    
    for result in top_results:
        brand_name = result.get("brand_name") or ""
        brand_normalized = normalize_text(brand_name)
        
        if query_normalized == brand_normalized:
            has_absolute_identity = True
            break
    
    if has_absolute_identity:
        reasons.add("Marca idêntica encontrada na base de dados.")
        return sorted(list(reasons))
    
    # Analyze distinctive conflicts
    relevant_count = 0
    secondary_count = 0
    descriptive_count = 0
    
    has_same_class = False
    has_related_class = False
    has_active = False
    has_pending = False
    has_opposition = False
    
    query_distinctive, query_weak = extract_distinctive_tokens(query_text)
    
    for result in top_results:
        same_class = result.get("same_class", False)
        status_text = result.get("status_text", "")
        brand_name = result.get("brand_name") or ""
        nice_class = result.get("nice_class", "")
        
        # Check distinctive conflict
        has_distinctive = has_distinctive_conflict(query_text, brand_name)
        distinctive_sim = calculate_distinctive_similarity(query_text, brand_name)
        
        # Categorize conflict
        if has_distinctive and distinctive_sim >= 90:
            relevant_count += 1
        elif has_distinctive and distinctive_sim >= 50:
            secondary_count += 1
        elif not has_distinctive and query_weak:
            descriptive_count += 1
        
        if same_class:
            has_same_class = True
        elif selected_classes and nice_class and _is_related_class(selected_classes[0], nice_class):
            has_related_class = True
        
        if _is_active_status(status_text):
            has_active = True
        elif _is_pending_status(status_text):
            has_pending = True
        elif "OPOSIÇÃO" in status_text.upper():
            has_opposition = True
    
    # Build reasons list - INPI methodology narrative
    if relevant_count > 0:
        reasons.add(f"Há {relevant_count} conflito(s) relevante(s) no núcleo distintivo.")
    
    if secondary_count > 0:
        reasons.add(f"Há {secondary_count} conflito(s) secundário(s) com similaridade parcial no núcleo distintivo.")
    
    if descriptive_count > 0:
        reasons.add(f"Há {descriptive_count} conflito(s) apenas em termos descritivos genéricos (ex: ARQUITETURA, DIGITAL), que não carregam peso decisivo.")
    
    if relevant_count == 0 and descriptive_count > 0:
        reasons.add("Os conflitos identificados são apenas em termos descritivos genéricos, o que reduz significativamente o risco.")
    
    if has_same_class and relevant_count > 0:
        reasons.add("Há registro em vigor em classe igual com conflito no núcleo distintivo.")
    
    if has_related_class and relevant_count > 0:
        reasons.add("Há registro em classe relacionada com conflito no núcleo distintivo.")
    
    if has_active and relevant_count > 0:
        reasons.add("Existem registros ativos com conflito no núcleo distintivo que podem gerar oposição.")
    
    if has_pending:
        reasons.add("Existem processos pendentes que podem gerar conflito futuro.")
    
    if has_opposition:
        reasons.add("Existem processos em oposição que indicam disputa ativa.")
    
    return sorted(list(reasons))


def build_recommendation(risk_level: str, reasons: List[str]) -> str:
    """
    Build recommendation based on risk level and reasons.
    """
    if risk_level == "BAIXO":
        return "Risco aparentemente baixo com base na base local analisada. Ainda assim, recomenda-se revisão humana antes do depósito."
    
    elif risk_level == "MODERADO":
        return "Há sinais de atenção. Recomenda-se avaliar ajustes no nome, especificação da classe e possíveis convivências."
    
    elif risk_level == "ALTO":
        return "Há risco relevante de conflito. Recomenda-se análise estratégica antes do depósito, especialmente quanto a distintividade, classe e titulares existentes."
    
    elif risk_level == "CRÍTICO":
        return "Não é recomendável seguir sem revisão jurídica aprofundada. Existem conflitos fortes que podem gerar oposição, indeferimento ou disputa."
    
    return "Não foi possível gerar recomendação."


def analyze_registration_risk(
    query_text: str,
    selected_classes: List[str] | None,
    results: List[Dict],
) -> Dict:
    """
    Perform complete registration risk analysis.
    
    Returns:
        dict with risk_level, score, reasons, and recommendation
    """
    score, audit_trail = calculate_general_risk_score(query_text, selected_classes, results)
    risk_level = _get_risk_level_from_score(score)
    reasons = build_risk_reasons(query_text, selected_classes, results)
    recommendation = build_recommendation(risk_level, reasons)
    
    # Build summary
    if risk_level == "BAIXO":
        summary = "Não foram encontrados conflitos relevantes na base local analisada."
    elif risk_level == "MODERADO":
        summary = "Foram encontrados alguns conflitos que merecem atenção, mas não parecem impedir o registro."
    elif risk_level == "ATENÇÃO":
        summary = "Foram encontrados conflitos que requerem análise cuidadosa antes do depósito."
    elif risk_level == "ALTO":
        summary = "Foram encontrados conflitos relevantes em classes iguais ou relacionadas, com registros ativos e alta proximidade textual/fonética."
    else:  # CRÍTICO
        summary = "Foram encontrados conflitos severos que tornam o registro de alto risco, incluindo marcas idênticas ou muito semelhantes em classes iguais."
    
    return {
        "query_text": query_text,
        "risk_level": risk_level,
        "score": score,
        "summary": summary,
        "reasons": reasons,
        "recommendation": recommendation,
        "audit_trail": audit_trail,
    }
