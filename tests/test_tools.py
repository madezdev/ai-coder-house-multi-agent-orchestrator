from tools.knowledge_search import search_knowledge_base
from tools.metrics import compare_markets


def test_search_returns_source_linked_records() -> None:
    results = search_knowledge_base.invoke(
        {"query": "Argentina Chile Uruguay renewable solar electricity", "limit": 12}
    )

    assert len(results) == 9
    assert {item["country"] for item in results} == {"Argentina", "Chile", "Uruguay"}
    assert all(item["source_id"] and item["url"].startswith("https://") for item in results)


def test_comparison_is_reproducible() -> None:
    evidence = search_knowledge_base.invoke(
        {"query": "Argentina Chile Uruguay renewable solar electricity", "limit": 12}
    )
    result = compare_markets.invoke({"evidence": evidence})

    assert result["complete"] is True
    assert result["winner"] == "Chile"
    assert result["ranking"] == ["Chile", "Uruguay", "Argentina"]
    assert set(result["scores"]) == {"Argentina", "Chile", "Uruguay"}


def test_comparison_rejects_incomplete_evidence() -> None:
    result = compare_markets.invoke(
        {
            "evidence": [
                {
                    "country": "Argentina",
                    "metric": "renewable_share_pct",
                    "value": 16.3,
                }
            ]
        }
    )

    assert result["complete"] is False
    assert "dos países" in result["error"]

