"""
Smoke tests for the test harness.

These tests verify that the basic infrastructure works without
requiring LLM calls or complex evaluations.
"""

from .models import (
    EvaluatorType,
    ConversationTurn,
    TestScenario
)
from .test_harness import TestHarness
from .scenario_runner import ScenarioRunner
from .evaluators.base import Evaluator


class MockEvaluator(Evaluator):
    """Mock evaluator for testing."""

    def __init__(self, should_pass=True, score=8.0):
        self.should_pass = should_pass
        self.score = score

    def evaluate(self, scenario, conversation_result):
        from .models import EvaluationResult
        return EvaluationResult(
            scenario_id=scenario.scenario_id,
            run_id=conversation_result.run_id,
            evaluator_type=EvaluatorType.LLM_JUDGE,
            passed=self.should_pass,
            score=self.score,
            reasoning="Mock evaluation"
        )


def test_test_harness_initialization():
    """Test that TestHarness can be initialized."""
    harness = TestHarness()
    assert harness is not None
    assert harness.base_test_data_path is not None


def test_scenario_runner_initialization():
    """Test that ScenarioRunner can be initialized."""
    runner = ScenarioRunner()
    assert runner is not None
    assert runner.test_harness is not None


def test_register_evaluator():
    """Test registering an evaluator."""
    runner = ScenarioRunner()
    mock_evaluator = MockEvaluator()

    runner.register_evaluator(EvaluatorType.LLM_JUDGE, mock_evaluator)

    assert EvaluatorType.LLM_JUDGE in runner.evaluator_registry
    assert runner.evaluator_registry[EvaluatorType.LLM_JUDGE] == mock_evaluator


def test_test_scenario_with_multiple_turns():
    """Test creating a scenario with multiple conversation turns."""
    turns = [
        ConversationTurn(
            user_message="Hello",
            expected_actions=["get_family_profile"]
        ),
        ConversationTurn(
            user_message="Plan a meal",
            expected_actions=["create_weekly_meal_plan"]
        ),
        ConversationTurn(
            user_message="How do I cook this?",
            expected_actions=["get_cooking_instructions"]
        )
    ]

    scenario = TestScenario(
        scenario_id="SC-MULTI-01",
        name="Multi-turn Scenario",
        category="test",
        description="Test multiple turns",
        conversation=turns,
        evaluator_type=EvaluatorType.LLM_JUDGE
    )

    assert len(scenario.conversation) == 3
    assert scenario.conversation[0].user_message == "Hello"
    assert scenario.conversation[2].user_message == "How do I cook this?"
