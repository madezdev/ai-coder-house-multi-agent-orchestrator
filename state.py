from __future__ import annotations

import operator
from typing import Annotated, Literal, NotRequired, TypedDict

from langgraph.graph import MessagesState

AgentName = Literal["researcher", "analyst", "synthesizer", "finish"]


class Evidence(TypedDict):
    source_id: str
    title: str
    url: str
    country: str
    metric: str
    value: float
    unit: str
    year: int


class Contribution(TypedDict):
    agent: Literal["researcher", "analyst", "synthesizer"]
    iteration: int
    summary: str
    payload: dict[str, object]


class OrchestratorState(MessagesState, total=False):
    request: str
    next_agent: AgentName
    task_completed: bool
    step_count: int
    max_steps: int
    research_query: str
    evidence: list[Evidence]
    analysis: dict[str, object]
    validation_errors: list[str]
    refinement_note: NotRequired[str]
    final_answer: str
    routing_history: Annotated[list[str], operator.add]
    contributions: Annotated[list[Contribution], operator.add]

