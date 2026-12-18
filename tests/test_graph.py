from main import DEMO_REQUEST, run_request


def test_full_delegation_flow_completes() -> None:
    result = run_request(DEMO_REQUEST)

    assert result["task_completed"] is True
    assert result["validation_errors"] == []
    assert result["routing_history"] == [
        "supervisor:researcher",
        "researcher",
        "supervisor:analyst",
        "analyst",
        "supervisor:synthesizer",
        "synthesizer",
        "supervisor:finish",
    ]
    assert [item["agent"] for item in result["contributions"]] == [
        "researcher",
        "analyst",
        "synthesizer",
    ]
    assert "**Chile**" in result["final_answer"]


def test_state_keeps_contributions_separate() -> None:
    result = run_request(DEMO_REQUEST)
    contributions = result["contributions"]

    assert contributions[0]["payload"]["records"] == 9
    assert contributions[1]["payload"]["complete"] is True
    assert contributions[2]["payload"]["winner"] == "Chile"

