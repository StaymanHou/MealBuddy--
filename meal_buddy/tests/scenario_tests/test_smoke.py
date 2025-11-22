"""
Smoke tests for the test harness.

These tests verify that the basic infrastructure works without
requiring LLM calls or complex evaluations.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

import unittest
from unittest.mock import Mock, patch

from .models import (
    EvaluatorType,
    ConversationTurn,
    TestScenario,
    EvaluationResult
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
        return EvaluationResult(
            scenario_id=scenario.scenario_id,
            run_id=conversation_result.run_id,
            evaluator_type=EvaluatorType.LLM_JUDGE,
            passed=self.should_pass,
            score=self.score,
            reasoning="Mock evaluation"
        )


class TestSmokeTests(unittest.TestCase):
    """Smoke tests for test harness infrastructure."""

    def test_test_harness_initialization(self):
        """Test that TestHarness can be initialized."""
        harness = TestHarness()
        self.assertIsNotNone(harness)
        self.assertIsNotNone(harness.base_test_data_path)

    def test_scenario_runner_initialization(self):
        """Test that ScenarioRunner can be initialized."""
        runner = ScenarioRunner()
        self.assertIsNotNone(runner)
        self.assertIsNotNone(runner.test_harness)

    def test_register_evaluator(self):
        """Test registering an evaluator."""
        runner = ScenarioRunner()
        mock_evaluator = MockEvaluator()

        runner.register_evaluator(EvaluatorType.LLM_JUDGE, mock_evaluator)

        self.assertIn(EvaluatorType.LLM_JUDGE, runner.evaluator_registry)
        self.assertEqual(runner.evaluator_registry[EvaluatorType.LLM_JUDGE], mock_evaluator)

    @patch('meal_buddy.tests.integration.test_harness.TestHarness.execute_conversation')
    def test_scenario_runner_single_run(self, mock_execute):
        """Test running a scenario once (mocked conversation)."""
        # Setup mock
        from .models import ConversationResult
        mock_execute.return_value = ConversationResult(
            scenario_id="SC-TEST-01",
            run_id=1,
            chat_id="test_chat",
            storage_path="/tmp/test",
            conversation_log=[{"turn": 1, "message": "test"}],
            tool_calls=[],
            execution_time_seconds=0.5,
            success=True
        )

        # Create scenario
        turn = ConversationTurn(user_message="Test message")
        scenario = TestScenario(
            scenario_id="SC-TEST-01",
            name="Smoke Test",
            category="test",
            description="Simple smoke test",
            conversation=[turn],
            evaluator_type=EvaluatorType.LLM_JUDGE
        )

        # Create runner with mock evaluator
        runner = ScenarioRunner()
        runner.register_evaluator(EvaluatorType.LLM_JUDGE, MockEvaluator())

        # Run scenario (1 run for speed)
        result = runner.run_scenario(scenario, num_runs=1)

        # Verify
        self.assertEqual(result.scenario_id, "SC-TEST-01")
        self.assertEqual(result.num_runs, 1)
        self.assertEqual(len(result.individual_results), 1)
        self.assertTrue(result.individual_results[0].passed)

    @patch('meal_buddy.tests.integration.test_harness.TestHarness.execute_conversation')
    def test_scenario_runner_multiple_runs(self, mock_execute):
        """Test running a scenario multiple times."""
        # Setup mock to return success
        from .models import ConversationResult

        def mock_conversation(*args, **kwargs):
            run_id = kwargs.get('run_id', 1)
            return ConversationResult(
                scenario_id="SC-TEST-02",
                run_id=run_id,
                chat_id=f"test_chat_{run_id}",
                storage_path="/tmp/test",
                conversation_log=[],
                tool_calls=[],
                execution_time_seconds=0.5,
                success=True
            )

        mock_execute.side_effect = mock_conversation

        # Create scenario
        turn = ConversationTurn(user_message="Test")
        scenario = TestScenario(
            scenario_id="SC-TEST-02",
            name="Multi-run Test",
            category="test",
            description="Test multiple runs",
            conversation=[turn],
            evaluator_type=EvaluatorType.LLM_JUDGE
        )

        # Create runner
        runner = ScenarioRunner()
        runner.register_evaluator(EvaluatorType.LLM_JUDGE, MockEvaluator())

        # Run 3 times
        result = runner.run_scenario(scenario, num_runs=3)

        # Verify
        self.assertEqual(result.num_runs, 3)
        self.assertEqual(len(result.individual_results), 3)
        self.assertEqual(result.pass_rate, 1.0)
        self.assertEqual(mock_execute.call_count, 3)

    @patch('meal_buddy.tests.integration.test_harness.TestHarness.execute_conversation')
    def test_scenario_runner_partial_success(self, mock_execute):
        """Test scenario where some runs fail."""
        from .models import ConversationResult

        # Mock: first 2 succeed, last 3 fail
        call_count = [0]

        def mock_conversation(*args, **kwargs):
            call_count[0] += 1
            run_id = call_count[0]
            success = (run_id <= 2)

            return ConversationResult(
                scenario_id="SC-TEST-03",
                run_id=run_id,
                chat_id=f"test_chat_{run_id}",
                storage_path="/tmp/test",
                conversation_log=[],
                tool_calls=[],
                execution_time_seconds=0.5,
                success=success,
                error_message=None if success else "Test failure"
            )

        mock_execute.side_effect = mock_conversation

        # Create scenario
        turn = ConversationTurn(user_message="Test")
        scenario = TestScenario(
            scenario_id="SC-TEST-03",
            name="Partial Success Test",
            category="test",
            description="Test partial failures",
            conversation=[turn],
            evaluator_type=EvaluatorType.LLM_JUDGE
        )

        # Create runner with evaluator that passes when conversation succeeds
        class ConditionalEvaluator(Evaluator):
            def evaluate(self, scenario, conversation_result):
                return EvaluationResult(
                    scenario_id=scenario.scenario_id,
                    run_id=conversation_result.run_id,
                    evaluator_type=EvaluatorType.LLM_JUDGE,
                    passed=conversation_result.success,
                    reasoning="Based on conversation success"
                )

        runner = ScenarioRunner()
        runner.register_evaluator(EvaluatorType.LLM_JUDGE, ConditionalEvaluator())

        # Run 5 times
        result = runner.run_scenario(scenario, num_runs=5)

        # Verify: 2/5 passed = 0.4 pass rate
        self.assertEqual(result.num_runs, 5)
        self.assertEqual(result.pass_rate, 0.4)
        self.assertFalse(result.meets_threshold(pass_threshold=0.95))

    def test_test_scenario_with_multiple_turns(self):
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

        self.assertEqual(len(scenario.conversation), 3)
        self.assertEqual(scenario.conversation[0].user_message, "Hello")
        self.assertEqual(scenario.conversation[2].user_message, "How do I cook this?")


if __name__ == '__main__':
    unittest.main()
