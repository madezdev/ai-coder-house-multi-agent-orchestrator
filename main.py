from __future__ import annotations

import argparse
import json
from typing import Any

from langchain_core.messages import HumanMessage

from graph import graph

DEMO_REQUEST = (
    "Compará Argentina, Chile y Uruguay como mercados de energía renovable. "
    "Investigá participación renovable, crecimiento solar y costo eléctrico industrial; "
    "calculá un ranking y recomendá el mercado más atractivo."
)


def run_request(request: str, max_steps: int = 8) -> dict[str, Any]:
    initial_state = {
        "messages": [HumanMessage(content=request)],
        "request": request,
        "research_query": request,
        "task_completed": False,
        "step_count": 0,
        "max_steps": max_steps,
        "routing_history": [],
        "contributions": [],
    }
    return graph.invoke(initial_state, {"recursion_limit": max_steps * 3})


def _serializable_result(result: dict[str, Any]) -> dict[str, Any]:
    return {
        "request": result["request"],
        "task_completed": result.get("task_completed", False),
        "routing_history": result.get("routing_history", []),
        "contributions": result.get("contributions", []),
        "validation_errors": result.get("validation_errors", []),
        "final_answer": result.get("final_answer", ""),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Orquestador jerárquico de investigación y análisis"
    )
    parser.add_argument("request", nargs="?", help="Solicitud que procesará el orquestador")
    parser.add_argument("--demo", action="store_true", help="Ejecutar la consulta de demostración")
    parser.add_argument("--json", action="store_true", help="Imprimir el resultado estructurado")
    args = parser.parse_args()

    request = DEMO_REQUEST if args.demo or not args.request else args.request
    result = run_request(request)
    if args.json:
        print(json.dumps(_serializable_result(result), ensure_ascii=False, indent=2))
        return

    print("Flujo:", " → ".join(result["routing_history"]))
    print()
    print(result["final_answer"])


if __name__ == "__main__":
    main()

