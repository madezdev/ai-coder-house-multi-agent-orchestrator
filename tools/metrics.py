from __future__ import annotations

from collections import defaultdict

from langchain_core.tools import tool

REQUIRED_METRICS = {
    "renewable_share_pct": 0.45,
    "solar_capacity_growth_pct": 0.35,
    "industrial_electricity_usd_mwh": -0.20,
}


@tool
def compare_markets(evidence: list[dict[str, object]]) -> dict[str, object]:
    """Normalize market metrics, calculate weighted scores, and rank countries."""
    by_country: dict[str, dict[str, float]] = defaultdict(dict)
    for item in evidence:
        country = str(item["country"])
        metric = str(item["metric"])
        if metric in REQUIRED_METRICS:
            by_country[country][metric] = float(item["value"])

    eligible = {
        country: metrics
        for country, metrics in by_country.items()
        if set(metrics) == set(REQUIRED_METRICS)
    }
    if len(eligible) < 2:
        return {
            "complete": False,
            "error": "Se necesitan al menos dos países con las tres métricas requeridas.",
            "countries": sorted(eligible),
        }

    normalized: dict[str, dict[str, float]] = {country: {} for country in eligible}
    for metric, weight in REQUIRED_METRICS.items():
        values = [metrics[metric] for metrics in eligible.values()]
        low, high = min(values), max(values)
        for country, metrics in eligible.items():
            score = 0.5 if high == low else (metrics[metric] - low) / (high - low)
            normalized[country][metric] = round((1 - score) if weight < 0 else score, 4)

    scores = {
        country: round(
            sum(
                normalized[country][metric] * abs(weight)
                for metric, weight in REQUIRED_METRICS.items()
            ),
            4,
        )
        for country in eligible
    }
    ranking = sorted(scores, key=lambda country: (-scores[country], country))
    return {
        "complete": True,
        "weights": {metric: abs(weight) for metric, weight in REQUIRED_METRICS.items()},
        "raw_metrics": eligible,
        "normalized_metrics": normalized,
        "scores": scores,
        "ranking": ranking,
        "winner": ranking[0],
    }

