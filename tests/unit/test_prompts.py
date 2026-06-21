"""Unit tests for prompt assembly."""

from deep_researcher.prompts.orchestrator import build_orchestrator_instructions


def test_build_orchestrator_instructions_includes_limits() -> None:
    instructions = build_orchestrator_instructions(
        max_concurrent_research_units=5,
        max_researcher_iterations=7,
    )
    assert "5" in instructions
    assert "7" in instructions
    assert "Research Workflow" in instructions
    assert "Sub-Agent Research Coordination" in instructions
