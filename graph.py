from __future__ import annotations

from collections import defaultdict
from typing import Literal, cast

from langchain_core.messages import AIMessage
from langgraph.graph import END, START, StateGraph

from agents.analyst_agent import analyst_agent
from agents.research_agent import research_agent
from state import AgentName, Evidence, OrchestratorState

REQUIRED_METRICS = {
    "renewable_share_pct",
    "solar_capacity_growth_pct",
    "industrial_electricity_usd_mwh",
}


def _validate_evidence(evidence: list[Evidence]) -> list[str]:
    errors: list[str] = []
    metrics_by_country: dict[str, set[str]] = defaultdict(set)

    for item in evidence:
        metrics_by_country[item["country"]].add(item["metric"])
        if not item.get("url") or not item.get("source_id"):
            errors.append(f"El registro {item.get('metric', 'desconocido')} no tiene fuente.")

    complete_countries = [
        country
        for country, metrics in metrics_by_country.items()
        if REQUIRED_METRICS.issubset(metrics)
    ]
    if len(complete_countries) < 2:
        errors.append("Faltan dos mercados con el conjunto completo de métricas.")
    return errors


def _validate_analysis(analysis: dict[str, object]) -> list[str]:
    errors: list[str] = []
    if not analysis.get("complete"):
        errors.append(str(analysis.get("error", "El análisis está incompleto.")))
    if not analysis.get("ranking"):
        errors.append("El análisis no contiene un ranking reproducible.")
    if not analysis.get("scores"):
        errors.append("El análisis no contiene puntajes comparables.")
    return errors


def supervisor_node(state: OrchestratorState) -> dict[str, object]:
    step_count = state.get("step_count", 0)
    max_steps = state.get("max_steps", 8)

    if state.get("task_completed"):
        next_agent: AgentName = "finish"
        errors: list[str] = []
        note = "La respuesta final superó la validación del supervisor."
    elif step_count >= max_steps:
        next_agent = "finish"
        errors = ["Se alcanzó el límite de pasos antes de completar la tarea."]
        note = errors[0]
    elif not state.get("evidence"):
        next_agent = "researcher"
        errors = []
        note = "Se requiere evidencia antes de realizar cálculos."
    else:
        evidence_errors = _validate_evidence(state["evidence"])
        if evidence_errors:
            next_agent = "researcher"
            errors = evidence_errors
            note = "El investigador debe completar la cobertura y las fuentes."
        elif not state.get("analysis"):
            next_agent = "analyst"
            errors = []
            note = "La evidencia es suficiente; corresponde analizarla."
        else:
            analysis_errors = _validate_analysis(state["analysis"])
            if analysis_errors:
                next_agent = "analyst"
                errors = analysis_errors
                note = "El analista debe corregir los faltantes detectados."
            else:
                next_agent = "synthesizer"
                errors = []
                note = "La evidencia y los cálculos cumplen la rúbrica."

    return {
        "next_agent": next_agent,
        "validation_errors": errors,
        "refinement_note": note,
        "routing_history": [f"supervisor:{next_agent}"],
    }


def synthesis_node(state: OrchestratorState) -> dict[str, object]:
    analysis = state["analysis"]
    ranking = cast(list[str], analysis["ranking"])
    scores = cast(dict[str, float], analysis["scores"])
    raw_metrics = cast(dict[str, dict[str, float]], analysis["raw_metrics"])
    winner = str(analysis["winner"])

    ranking_lines = [
        f"{position}. **{country}** — {scores[country]:.3f}"
        for position, country in enumerate(ranking, start=1)
    ]
    winner_metrics = raw_metrics[winner]
    source_lines = []
    seen_sources: set[tuple[str, str]] = set()
    for item in state["evidence"]:
        source_key = (item["title"], item["url"])
        if source_key not in seen_sources:
            seen_sources.add(source_key)
            source_lines.append(f"- [{item['title']}]({item['url']})")

    final_answer = "\n".join(
        [
            "## Resultado",
            "",
            f"El mercado con mejor puntaje comparativo es **{winner}**.",
            "",
            "### Ranking ponderado",
            "",
            *ranking_lines,
            "",
            "### Lectura del resultado",
            "",
            (
                f"{winner} combina {winner_metrics['renewable_share_pct']:.1f}% de "
                "participación renovable, "
                f"{winner_metrics['solar_capacity_growth_pct']:.1f}% de crecimiento solar y un "
                "costo industrial de USD "
                f"{winner_metrics['industrial_electricity_usd_mwh']:.1f}/MWh."
            ),
            "",
            "El puntaje prioriza participación renovable (45%), crecimiento solar (35%) y costo "
            "eléctrico industrial (20%, donde un menor valor es mejor). La conclusión es "
            "comparativa y depende de esos pesos.",
            "",
            "### Fuentes del corpus",
            "",
            *source_lines,
        ]
    )
    iteration = sum(item["agent"] == "synthesizer" for item in state.get("contributions", [])) + 1

    return {
        "final_answer": final_answer,
        "task_completed": True,
        "step_count": state.get("step_count", 0) + 1,
        "routing_history": ["synthesizer"],
        "contributions": [
            {
                "agent": "synthesizer",
                "iteration": iteration,
                "summary": (
                    f"Respuesta consolidada con {len(ranking)} mercados y fuentes trazables."
                ),
                "payload": {"winner": winner, "ranking": ranking},
            }
        ],
        "messages": [AIMessage(content=final_answer, name="synthesizer")],
    }


def route_supervisor(
    state: OrchestratorState,
) -> Literal["researcher", "analyst", "synthesizer", "finish"]:
    return state["next_agent"]


def build_graph():
    builder = StateGraph(OrchestratorState)
    builder.add_node("supervisor", supervisor_node)
    builder.add_node("researcher", research_agent)
    builder.add_node("analyst", analyst_agent)
    builder.add_node("synthesizer", synthesis_node)

    builder.add_edge(START, "supervisor")
    builder.add_conditional_edges(
        "supervisor",
        route_supervisor,
        {
            "researcher": "researcher",
            "analyst": "analyst",
            "synthesizer": "synthesizer",
            "finish": END,
        },
    )
    builder.add_edge("researcher", "supervisor")
    builder.add_edge("analyst", "supervisor")
    builder.add_edge("synthesizer", "supervisor")
    return builder.compile()


graph = build_graph()

