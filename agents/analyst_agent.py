from __future__ import annotations

from langchain_core.messages import AIMessage

from state import OrchestratorState
from tools.metrics import compare_markets


def analyst_agent(state: OrchestratorState) -> dict[str, object]:
    analysis = compare_markets.invoke({"evidence": state.get("evidence", [])})
    iteration = sum(item["agent"] == "analyst" for item in state.get("contributions", [])) + 1
    if analysis.get("complete"):
        ranking = " > ".join(analysis["ranking"])
        summary = f"Comparación normalizada completa. Ranking: {ranking}."
    else:
        summary = str(analysis.get("error", "No fue posible completar el análisis."))

    return {
        "analysis": analysis,
        "step_count": state.get("step_count", 0) + 1,
        "routing_history": ["analyst"],
        "contributions": [
            {
                "agent": "analyst",
                "iteration": iteration,
                "summary": summary,
                "payload": analysis,
            }
        ],
        "messages": [AIMessage(content=summary, name="analyst")],
    }

