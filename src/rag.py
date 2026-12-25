import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DOCS = [
    BASE_DIR / "shop" / "rules.md",
    BASE_DIR / "shop" / "courses.md",
]

def _normalize(text: str) -> set[str]:
    words = re.findall(r"[а-яёa-z0-9]+", text.lower())
    return {w[:5] if len(w) > 5 else w for w in words if len(w) > 2}

def _load_chunks() -> list[dict]:
    chunks = []
    for doc_path in DOCS:
        if not doc_path.exists():
            continue
        content = doc_path.read_text(encoding="utf-8")
        sections = re.split(r"\n(?=##\s+)", content)
        for sec in sections:
            sec = sec.strip()
            if sec:
                chunks.append({
                    "source": doc_path.name,
                    "text": sec,
                    "tokens": _normalize(sec),
                })
    return chunks

_CHUNKS = _load_chunks()

def search_knowledge_base(query: str, top_k: int = 2) -> str:
    q_tokens = _normalize(query)
    if not q_tokens:
        return "Пустой поисковый запрос."
    scored = []
    for chunk in _CHUNKS:
        overlap = len(q_tokens & chunk["tokens"])
        if overlap > 0:
            score = overlap / (len(q_tokens) ** 0.5)
            scored.append((score, chunk))
    scored.sort(key=lambda x: x[0], reverse=True)
    top = scored[:top_k]
    if not top:
        return "По вашему запросу в правилах и описании курсов ничего не найдено."
    return "\n\n---\n\n".join(f"[Источник: {ch['source']}]\n{ch['text']}" for _, ch in top)
