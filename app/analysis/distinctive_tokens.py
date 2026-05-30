import unicodedata
from typing import List, Tuple


# Normalized list of weak/descriptive terms
WEAK_TERMS = {
    "arquitetura",
    "gastronomia",
    "advocacia",
    "engenharia",
    "clinica",
    "clinicas",
    "odontologia",
    "consultoria",
    "marketing",
    "digital",
    "tecnologia",
    "design",
    "urbanismo",
    "interiores",
    "eventos",
    "academia",
    "escola",
    "instituto",
    "construcao",
    "construcoes",
    "servicos",
    "solucoes",
    "empreendimentos",
    "brasil",
    "solutions",
    "services",
    "group",
    "grupo",
    "holdings",
    "holding",
    "sistema",
    "sistemas",
    "network",
    "networks",
    "center",
    "centro",
    "centers",
    "centros",
    "lab",
    "laboratorio",
    "laboratorios",
    "tech",
    "soft",
    "software",
    "data",
    "cloud",
    "smart",
    "systems",
    "global",
    "international",
    "world",
    "worldwide",
    "express",
    "fast",
    "quick",
    "pro",
    "professional",
    "expert",
    "experts",
    "master",
    "prime",
    "premium",
    "elite",
    "gold",
    "silver",
    "platinum",
    "diamond",
    "royal",
    "imperial",
    "national",
    "regional",
    "local",
    "online",
    "web",
    "net",
    "site",
    "portal",
    "app",
    "application",
    "mobile",
    "appstore",
    "playstore",
    "store",
    "shop",
    "commerce",
    "comercio",
    "trade",
    "trading",
    "market",
    "markets",
    "marketplace",
    "ecommerce",
    "e-commerce",
    "sales",
    "vendas",
    "business",
    "negocios",
    "corp",
    "corporation",
    "corporacao",
    "ltda",
    "limitada",
    "sa",
    "sociedade",
    "anonima",
    "me",
    "eireli",
    "epp",
    "ss",
    "s",
    "e",
    "filial",
    "matriz",
    "unidade",
    "unidades",
    "branch",
    "branches",
    "subsidiary",
    "subsidiaries",
    "partner",
    "partners",
    "partnership",
    "partnerships",
    "alliance",
    "alliances",
    "consortium",
    "consortiums",
    "joint",
    "venture",
    "ventures",
}


def normalize_text(text: str) -> str:
    """
    Normalize text by removing accents and converting to lowercase.
    
    Args:
        text: Input text
        
    Returns:
        Normalized text
    """
    if text is None:
        return ""
    if not isinstance(text, str):
        text = str(text)
    if not text:
        return ""
    
    # Remove accents
    text = unicodedata.normalize('NFKD', text)
    text = ''.join(c for c in text if not unicodedata.combining(c))
    
    # Convert to lowercase
    text = text.lower()
    
    # Remove extra whitespace
    text = ' '.join(text.split())
    
    return text


def tokenize_brand(brand_name: str) -> List[str]:
    """
    Tokenize brand name into individual words.
    
    Args:
        brand_name: Brand name to tokenize
        
    Returns:
        List of tokens
    """
    if not brand_name:
        return []
    
    normalized = normalize_text(brand_name)
    
    # Split by spaces and common separators
    tokens = []
    for token in normalized.split():
        # Split by common separators
        parts = token.replace('-', ' ').replace('_', ' ').replace('.', ' ').split()
        tokens.extend(parts)
    
    # Remove empty tokens
    tokens = [t for t in tokens if t]
    
    return tokens


def extract_distinctive_tokens(brand_name: str) -> Tuple[List[str], List[str]]:
    """
    Extract distinctive and weak tokens from a brand name.
    
    Args:
        brand_name: Brand name to analyze
        
    Returns:
        Tuple of (distinctive_tokens, weak_tokens)
    """
    tokens = tokenize_brand(brand_name)
    
    distinctive = []
    weak = []
    
    for token in tokens:
        if token in WEAK_TERMS:
            weak.append(token)
        else:
            distinctive.append(token)
    
    return distinctive, weak


def has_distinctive_conflict(brand1: str, brand2: str) -> bool:
    """
    Check if two brands have a distinctive token conflict.
    
    Args:
        brand1: First brand name
        brand2: Second brand name
        
    Returns:
        True if there is a distinctive conflict
    """
    distinctive1, _ = extract_distinctive_tokens(brand1)
    distinctive2, _ = extract_distinctive_tokens(brand2)
    
    # Check for exact distinctive token match
    for token1 in distinctive1:
        for token2 in distinctive2:
            if token1 == token2:
                return True
    
    return False


def calculate_distinctive_similarity(brand1: str, brand2: str) -> float:
    """
    Calculate similarity based only on distinctive tokens.
    
    Args:
        brand1: First brand name
        brand2: Second brand name
        
    Returns:
        Similarity score (0-100)
    """
    distinctive1, _ = extract_distinctive_tokens(brand1)
    distinctive2, _ = extract_distinctive_tokens(brand2)
    
    if not distinctive1 or not distinctive2:
        return 0.0
    
    # Simple Jaccard similarity on distinctive tokens
    set1 = set(distinctive1)
    set2 = set(distinctive2)
    
    intersection = len(set1 & set2)
    union = len(set1 | set2)
    
    if union == 0:
        return 0.0
    
    return (intersection / union) * 100
