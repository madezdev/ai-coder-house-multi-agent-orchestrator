from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

from langchain_core.tools import tool

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "energy_markets.json"


def _normalize(text: str) -> set[str]:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return set(re.findall(r"[a-z0-9]+", ascii_text.lower()))


@tool
def search_knowledge_base(query: str, limit: int = 12) -> list[dict[str, object]]:
    """Search the local evidence base and return ranked, source-linked market records."""
    records = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    query_terms = _normalize(query)
    ranked: list[tuple[int, dict[str, object]]] = []

    for record in records:
        searchable = " ".join(
            str(record[field])
            for field in ("country", "metric", "title", "keywords", "summary")
        )
        score = len(query_terms & _normalize(searchable))
        if score:
            ranked.append((score, record))

    ranked.sort(key=lambda item: (-item[0], item[1]["country"], item[1]["metric"]))
    return [record for _, record in ranked[: max(1, limit)]]

