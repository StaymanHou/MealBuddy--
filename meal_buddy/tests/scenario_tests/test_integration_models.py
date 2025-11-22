"""
Unit tests for integration test models.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

import unittest
from datetime import datetime

from .models import (
    EvaluatorType,
    ConversationTurn,
    TestScenario,
    ToolCall,
    ConversationResult,
    EvaluationResult,
    RunResult,
    StatisticalResult,
    TestSuiteResult
)


class TestModels(unittest.TestCase):
    """Test cases for data models."""

    def test_conversation_turn_creation(self):
        """Test creating a ConversationTurn."""
        turn = ConversationTurn(
            user_message="Hello",
            expected_actions=["get_family_profile"],
            expected_outcomes=["Agent should greet the user"]
        )

        self.assertEqual(turn.user_message, "Hello")
        self.assertEqual(len(turn.expected_actions), 1)
        self.assertEqual(turn.user_id, "user_001")

    def test_test_scenario_creation(self):
        """Test creating a TestScenario."""
        turn = ConversationTurn(user_message="Test message")

        scenario = TestScenario(
            scenario_id="SC-TEST-01",
            name="Test Scenario",
            category="test",
            description="A test scenario",
            conversation=[turn],
            evaluator_type=EvaluatorType.LLM_JUDGE
        )

        self.assertEqual(scenario.scenario_id, "SC-TEST-01")
        self.assertEqual(len(scenario.conversation), 1)
        self.assertIsNotNone(scenario.model_config)
        self.assertEqual(scenario.model_config["model"], "deepseek-chat")

    def test_test_scenario_validation(self):
        """Test TestScenario validation."""
        with self.assertRaises(ValueError):
            # Empty scenario_id
            TestScenario(
                scenario_id="",
                name="Test",
                category="test",
                description="Test",
                conversation=[],
                evaluator_type=EvaluatorType.LLM_JUDGE
            )

        with self.assertRaises(ValueError):
            # Empty conversation
            TestScenario(
                scenario_id="SC-001",
                name="Test",
                category="test",
                description="Test",
                conversation=[],
                evaluator_type=EvaluatorType.LLM_JUDGE
            )

    def test_conversation_result_creation(self):
        """Test creating a ConversationResult."""
        result = ConversationResult(
            scenario_id="SC-001",
            run_id=1,
            chat_id="test_chat",
            storage_path="/tmp/test",
            conversation_log=[{"turn": 1, "message": "Hello"}],
            tool_calls=[],
            execution_time_seconds=1.5,
            success=True
        )

        self.assertEqual(result.scenario_id, "SC-001")
        self.assertEqual(result.run_id, 1)
        self.assertTrue(result.success)
        self.assertIsNone(result.error_message)

    def test_evaluation_result_creation(self):
        """Test creating an EvaluationResult."""
        eval_result = EvaluationResult(
            scenario_id="SC-001",
            run_id=1,
            evaluator_type=EvaluatorType.LLM_JUDGE,
            passed=True,
            score=8.5,
            reasoning="Good response",
            evaluation_time_seconds=0.5
        )

        self.assertTrue(eval_result.passed)
        self.assertEqual(eval_result.score, 8.5)

    def test_run_result_properties(self):
        """Test RunResult computed properties."""
        conversation_result = ConversationResult(
            scenario_id="SC-001",
            run_id=1,
            chat_id="test_chat",
            storage_path="/tmp/test",
            conversation_log=[],
            tool_calls=[],
            execution_time_seconds=2.0,
            success=True
        )

        evaluation_result = EvaluationResult(
            scenario_id="SC-001",
            run_id=1,
            evaluator_type=EvaluatorType.LLM_JUDGE,
            passed=True,
            score=9.0,
            evaluation_time_seconds=0.5
        )

        run_result = RunResult(
            scenario_id="SC-001",
            run_id=1,
            conversation_result=conversation_result,
            evaluation_result=evaluation_result
        )

        self.assertTrue(run_result.passed)
        self.assertEqual(run_result.score, 9.0)
        self.assertEqual(run_result.total_time_seconds, 2.5)

    def test_run_result_failed(self):
        """Test RunResult when conversation fails."""
        conversation_result = ConversationResult(
            scenario_id="SC-001",
            run_id=1,
            chat_id="test_chat",
            storage_path="/tmp/test",
            conversation_log=[],
            tool_calls=[],
            execution_time_seconds=1.0,
            success=False,
            error_message="Test error"
        )

        evaluation_result = EvaluationResult(
            scenario_id="SC-001",
            run_id=1,
            evaluator_type=EvaluatorType.LLM_JUDGE,
            passed=False,
            reasoning="Conversation failed"
        )

        run_result = RunResult(
            scenario_id="SC-001",
            run_id=1,
            conversation_result=conversation_result,
            evaluation_result=evaluation_result
        )

        self.assertFalse(run_result.passed)

    def test_statistical_result_binary_test(self):
        """Test StatisticalResult for binary (pass/fail) tests."""
        # Create 5 runs: 4 passed, 1 failed
        individual_results = []
        for i in range(1, 6):
            passed = (i <= 4)  # First 4 pass
            conversation_result = ConversationResult(
                scenario_id="SC-001",
                run_id=i,
                chat_id=f"test_chat_{i}",
                storage_path="/tmp/test",
                conversation_log=[],
                tool_calls=[],
                execution_time_seconds=1.0,
                success=passed
            )

            evaluation_result = EvaluationResult(
                scenario_id="SC-001",
                run_id=i,
                evaluator_type=EvaluatorType.ALLERGEN_CHECKER,
                passed=passed,
                reasoning="Test"
            )

            individual_results.append(RunResult(
                scenario_id="SC-001",
                run_id=i,
                conversation_result=conversation_result,
                evaluation_result=evaluation_result
            ))

        stat_result = StatisticalResult(
            scenario_id="SC-001",
            scenario_name="Binary Test",
            category="test",
            num_runs=5,
            individual_results=individual_results
        )

        self.assertEqual(stat_result.pass_rate, 0.8)  # 4/5
        self.assertIsNone(stat_result.avg_score)  # No scores for binary test

    def test_statistical_result_quality_test(self):
        """Test StatisticalResult for quality tests with scores."""
        # Create 5 runs with scores: 8, 9, 7, 8.5, 9.5
        scores = [8.0, 9.0, 7.0, 8.5, 9.5]
        individual_results = []

        for i, score in enumerate(scores, 1):
            conversation_result = ConversationResult(
                scenario_id="SC-001",
                run_id=i,
                chat_id=f"test_chat_{i}",
                storage_path="/tmp/test",
                conversation_log=[],
                tool_calls=[],
                execution_time_seconds=2.0,
                success=True
            )

            evaluation_result = EvaluationResult(
                scenario_id="SC-001",
                run_id=i,
                evaluator_type=EvaluatorType.LLM_JUDGE,
                passed=True,
                score=score,
                reasoning="Test"
            )

            individual_results.append(RunResult(
                scenario_id="SC-001",
                run_id=i,
                conversation_result=conversation_result,
                evaluation_result=evaluation_result
            ))

        stat_result = StatisticalResult(
            scenario_id="SC-001",
            scenario_name="Quality Test",
            category="test",
            num_runs=5,
            individual_results=individual_results
        )

        self.assertEqual(stat_result.pass_rate, 1.0)  # All passed
        self.assertAlmostEqual(stat_result.avg_score, 8.4, places=1)  # (8+9+7+8.5+9.5)/5
        self.assertEqual(stat_result.min_score, 7.0)
        self.assertEqual(stat_result.max_score, 9.5)
        self.assertIsNotNone(stat_result.std_dev)

    def test_statistical_result_meets_threshold(self):
        """Test meets_threshold method."""
        # Create scenario with 100% pass rate and avg score 8.3
        individual_results = []
        scores = [8.0, 9.0, 8.5, 9.0, 7.5]  # avg = 8.4

        for i, score in enumerate(scores, 1):
            passed = (score >= 7.0)  # 5/5 pass (all scores >= 7.0)
            conversation_result = ConversationResult(
                scenario_id="SC-001",
                run_id=i,
                chat_id=f"test_chat_{i}",
                storage_path="/tmp/test",
                conversation_log=[],
                tool_calls=[],
                execution_time_seconds=1.0,
                success=passed
            )

            evaluation_result = EvaluationResult(
                scenario_id="SC-001",
                run_id=i,
                evaluator_type=EvaluatorType.LLM_JUDGE,
                passed=passed,
                score=score
            )

            individual_results.append(RunResult(
                scenario_id="SC-001",
                run_id=i,
                conversation_result=conversation_result,
                evaluation_result=evaluation_result
            ))

        stat_result = StatisticalResult(
            scenario_id="SC-001",
            scenario_name="Test",
            category="test",
            num_runs=5,
            individual_results=individual_results
        )

        # Should pass threshold: 100% pass rate and avg score 8.3 > 8.0
        self.assertTrue(stat_result.meets_threshold(pass_threshold=0.95, score_threshold=8.0))

        # Should fail threshold with higher score requirement
        self.assertFalse(stat_result.meets_threshold(pass_threshold=0.95, score_threshold=9.0))

    def test_statistical_result_to_dict(self):
        """Test to_dict method."""
        individual_results = []
        conversation_result = ConversationResult(
            scenario_id="SC-001",
            run_id=1,
            chat_id="test_chat",
            storage_path="/tmp/test",
            conversation_log=[],
            tool_calls=[],
            execution_time_seconds=1.0,
            success=True
        )

        evaluation_result = EvaluationResult(
            scenario_id="SC-001",
            run_id=1,
            evaluator_type=EvaluatorType.LLM_JUDGE,
            passed=True,
            score=8.0
        )

        individual_results.append(RunResult(
            scenario_id="SC-001",
            run_id=1,
            conversation_result=conversation_result,
            evaluation_result=evaluation_result
        ))

        stat_result = StatisticalResult(
            scenario_id="SC-001",
            scenario_name="Test",
            category="test",
            num_runs=1,
            individual_results=individual_results
        )

        result_dict = stat_result.to_dict()

        self.assertIn("scenario_id", result_dict)
        self.assertIn("pass_rate", result_dict)
        self.assertIn("avg_score", result_dict)
        self.assertEqual(result_dict["passed_runs"], 1)
        self.assertEqual(result_dict["failed_runs"], 0)

    def test_test_suite_result(self):
        """Test TestSuiteResult aggregation."""
        # Create 2 scenario results
        scenario_results = []

        for scenario_num in range(1, 3):
            individual_results = []
            conversation_result = ConversationResult(
                scenario_id=f"SC-00{scenario_num}",
                run_id=1,
                chat_id="test_chat",
                storage_path="/tmp/test",
                conversation_log=[],
                tool_calls=[],
                execution_time_seconds=1.0,
                success=True
            )

            evaluation_result = EvaluationResult(
                scenario_id=f"SC-00{scenario_num}",
                run_id=1,
                evaluator_type=EvaluatorType.LLM_JUDGE,
                passed=True,
                score=8.0
            )

            individual_results.append(RunResult(
                scenario_id=f"SC-00{scenario_num}",
                run_id=1,
                conversation_result=conversation_result,
                evaluation_result=evaluation_result
            ))

            scenario_results.append(StatisticalResult(
                scenario_id=f"SC-00{scenario_num}",
                scenario_name=f"Test {scenario_num}",
                category="test",
                num_runs=1,
                individual_results=individual_results
            ))

        suite_result = TestSuiteResult(
            suite_name="Test Suite",
            timestamp=datetime.now().isoformat(),
            model_config={"model": "deepseek-chat"},
            scenario_results=scenario_results
        )

        self.assertEqual(suite_result.total_scenarios, 2)
        self.assertEqual(suite_result.total_runs, 2)

        summary = suite_result.get_summary()
        self.assertEqual(summary["total_scenarios"], 2)
        self.assertEqual(summary["overall_pass_rate"], 1.0)


if __name__ == '__main__':
    unittest.main()
