import re

from app.search.normalizer import normalize_text


def _phonetic_token(token: str) -> str:
    text = token

    text = text.replace("Ç", "S")
    text = re.sub(r"SC(?=[EI])", "S", text)
    text = text.replace("SÇ", "S")
    text = re.sub(r"XC(?=[EI])", "S", text)
    text = text.replace("CH", "X")
    text = text.replace("PH", "F")
    text = text.replace("LH", "LI")
    text = text.replace("NH", "NI")
    text = text.replace("QU", "C")
    text = re.sub(r"GU(?=[EI])", "G", text)
    text = text.replace("K", "C")
    text = text.replace("Y", "I")
    text = text.replace("W", "V")
    text = re.sub(r"Z$", "S", text)
    text = re.sub(r"M$", "N", text)
    text = text.replace("ÃO", "AM")
    text = text.replace("H", "")

    text = re.sub(r"([AEIOU])\1+", r"\1", text)

    result = []
    for char in text:
        if result and char == result[-1] and char != "R":
            continue
        result.append(char)

    return "".join(result)


def phonetic_ptbr(text: str) -> str:
    normalized = normalize_text(text)
    tokens = normalized.split()

    return " ".join(_phonetic_token(token) for token in tokens if token)