from config import config

def categorize(text: str) -> list[str]:
    """Retorna lista de categorias que o texto se enquadra."""
    if not text:
        return []

    text_lower = text.lower()
    matched = []

    for cat_key, cat_data in config.categories.items():
        for kw in cat_data["keywords"]:
            if kw.lower() in text_lower:
                matched.append(cat_key)
                break

    return matched if matched else ["outros"]

def best_category(text: str) -> str:
    """Retorna a categoria com mais palavras-chave encontradas."""
    if not text:
        return "outros"

    text_lower = text.lower()
    scores = {}

    for cat_key, cat_data in config.categories.items():
        score = sum(1 for kw in cat_data["keywords"] if kw.lower() in text_lower)
        if score > 0:
            scores[cat_key] = score

    if not scores:
        return "outros"

    return max(scores, key=scores.get)

def is_relevant(text: str) -> bool:
    """Retorna True se o texto pertence a alguma categoria conhecida."""
    if not text:
        return False
    text_lower = text.lower()
    for cat_data in config.categories.values():
        for kw in cat_data["keywords"]:
            if kw.lower() in text_lower:
                return True
    return False
