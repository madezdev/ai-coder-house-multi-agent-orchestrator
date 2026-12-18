from __future__ import annotations

from langchain_core.messages import AIMessage

from state import OrchestratorState
from tools.knowledge_search import search_knowledge_base


def research_agent(state: OrchestratorState) -> dict[str, object]:
    query = state.get("research_query") or state["request"]
    evidence = search_knowledge_base.invoke({"query": query, "limit": 12})
    iteration = sum(item["agent"] == "researcher" for item in state.get("contributions", [])) + 1
    countries = sorted({str(item["country"]) for item in evidence})
    summary = f"Se recuperaron {len(evidence)} registros verificables para {', '.join(countries)}."

    return {
        "evidence": evidence,
        "step_count": state.get("step_count", 0) + 1,
        "routing_history": ["researcher"],
        "contributions": [
            {
                "agent": "researcher",
                "iteration": iteration,
                "summary": summary,
                "payload": {"records": len(evidence), "countries": countries},
            }
        ],
        "messages": [AIMessage(content=summary, name="researcher")],
    }

