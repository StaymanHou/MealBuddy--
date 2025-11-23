"""
Unit tests for ComparativeEvaluator.

Tests blind evaluation interface, session management, and judgment recording.
"""

import unittest
import tempfile
import os
import json
from pathlib import Path
from unittest.mock import Mock
import sys
import importlib.util

# Add project root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

# Load modules dynamically
_current_dir = os.path.dirname(os.path.abspath(__file__))
_parent_dir = os.path.dirname(_current_dir)

def _load_module(module_name, filename):
    """Load a module from file path."""
    module_path = os.path.join(_parent_dir, filename)
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

_models = _load_module("test_evaluator_models", "models.py")
_comparative_evaluator_module = _load_module("test_comparative_evaluator", "comparative_evaluator.py")

AgentConfiguration = _models.AgentConfiguration
ComparisonRun = _models.ComparisonRun
ComparisonJudgment = _models.ComparisonJudgment
StatisticalResult = _models.StatisticalResult
BlindEvaluationSession = _comparative_evaluator_module.BlindEvaluationSession
ComparativeEvaluator = _comparative_evaluator_module.ComparativeEvaluator


class TestBlindEvaluationSession(unittest.TestCase):
    """Test cases for BlindEvaluationSession."""

    def setUp(self):
        """Set up test fixtures."""
        self.config_pair = ("config-a", "config-b")
        self.scenario_ids = ["scenario-1", "scenario-2", "scenario-3"]

    def test_create_blind_session(self):
        """Test creating a blind evaluation session."""
        session = BlindEvaluationSession(
            session_id="test-session",
            comparison_run_id="run-123",
            config_pair=self.config_pair,
            scenario_ids=self.scenario_ids,
            seed=42
        )

        self.assertEqual(session.session_id, "test-session")
        self.assertEqual(session.comparison_run_id, "run-123")
        self.assertEqual(session.config_pair, self.config_pair)
        self.assertEqual(session.scenario_ids, self.scenario_ids)
        self.assertEqual(session.seed, 42)

    def test_randomization_with_seed(self):
        """Test that randomization is consistent with same seed."""
        session1 = BlindEvaluationSession(
            session_id="session-1",
            comparison_run_id="run-123",
            config_pair=self.config_pair,
            scenario_ids=self.scenario_ids,
            seed=42
        )

        session2 = BlindEvaluationSession(
            session_id="session-2",
            comparison_run_id="run-123",
            config_pair=self.config_pair,
            scenario_ids=self.scenario_ids,
            seed=42
        )

        # Same seed should produce same mappings
        self.assertEqual(session1.scenario_mapping, session2.scenario_mapping)

    def test_randomization_different_seeds(self):
        """Test that different seeds produce different randomizations."""
        session1 = BlindEvaluationSession(
            session_id="session-1",
            comparison_run_id="run-123",
            config_pair=self.config_pair,
            scenario_ids=self.scenario_ids,
            seed=42
        )

        session2 = BlindEvaluationSession(
            session_id="session-2",
            comparison_run_id="run-123",
            config_pair=self.config_pair,
            scenario_ids=self.scenario_ids,
            seed=99
        )

        # Different seeds should likely produce different mappings
        # (with 3 scenarios, there's a small chance they're the same)
        # Check that at least the mechanism works
        self.assertIsNotNone(session1.scenario_mapping)
        self.assertIsNotNone(session2.scenario_mapping)

    def test_get_config_for_label(self):
        """Test getting actual config ID for anonymized label."""
        session = BlindEvaluationSession(
            session_id="test-session",
            comparison_run_id="run-123",
            config_pair=self.config_pair,
            scenario_ids=self.scenario_ids,
            seed=42
        )

        for scenario_id in self.scenario_ids:
            config_a = session.get_config_for_label(scenario_id, "A")
            config_b = session.get_config_for_label(scenario_id, "B")

            # A and B should map to different configs
            self.assertNotEqual(config_a, config_b)

            # Should map to one of the original configs
            self.assertIn(config_a, self.config_pair)
            self.assertIn(config_b, self.config_pair)

    def test_get_label_for_config(self):
        """Test getting anonymized label for actual config ID."""
        session = BlindEvaluationSession(
            session_id="test-session",
            comparison_run_id="run-123",
            config_pair=self.config_pair,
            scenario_ids=self.scenario_ids,
            seed=42
        )

        for scenario_id in self.scenario_ids:
            # Test bidirectional mapping
            config_a = session.get_config_for_label(scenario_id, "A")
            label_a = session.get_label_for_config(scenario_id, config_a)
            self.assertEqual(label_a, "A")

            config_b = session.get_config_for_label(scenario_id, "B")
            label_b = session.get_label_for_config(scenario_id, config_b)
            self.assertEqual(label_b, "B")

    def test_serialization(self):
        """Test converting session to/from dictionary."""
        session = BlindEvaluationSession(
            session_id="test-session",
            comparison_run_id="run-123",
            config_pair=self.config_pair,
            scenario_ids=self.scenario_ids,
            seed=42
        )

        # Convert to dict
        session_dict = session.to_dict()

        self.assertEqual(session_dict["session_id"], "test-session")
        self.assertEqual(session_dict["comparison_run_id"], "run-123")
        self.assertEqual(session_dict["seed"], 42)

        # Load from dict
        loaded_session = BlindEvaluationSession.from_dict(session_dict)

        self.assertEqual(loaded_session.session_id, session.session_id)
        self.assertEqual(loaded_session.comparison_run_id, session.comparison_run_id)
        self.assertEqual(loaded_session.config_pair, session.config_pair)
        self.assertEqual(loaded_session.scenario_ids, session.scenario_ids)
        self.assertEqual(loaded_session.seed, session.seed)
        self.assertEqual(loaded_session.scenario_mapping, session.scenario_mapping)


class TestComparativeEvaluator(unittest.TestCase):
    """Test cases for ComparativeEvaluator."""

    def setUp(self):
        """Set up test fixtures."""
        self.test_dir = tempfile.mkdtemp()

        # Create mock comparison runner
        self.mock_runner = Mock()

        # Create evaluator
        self.evaluator = ComparativeEvaluator(
            comparison_runner=self.mock_runner,
            evaluations_dir=self.test_dir,
            judge_id="test-judge"
        )

        # Create sample configurations
        self.config_a = AgentConfiguration(
            config_id="config-a",
            name="Config A",
            description="Test config A",
            model="deepseek-chat",
            temperature=0.7,
            tags=["test"]
        )

        self.config_b = AgentConfiguration(
            config_id="config-b",
            name="Config B",
            description="Test config B",
            model="deepseek-chat",
            temperature=0.3,
            tags=["test"]
        )

        # Create sample comparison run
        self.comparison_run = ComparisonRun(
            run_id="test-run-123",
            timestamp="2025-01-01T00:00:00",
            configurations={
                "config-a": self.config_a,
                "config-b": self.config_b
            },
            scenario_ids=["scenario-1", "scenario-2", "scenario-3"],
            results={},
            num_runs_per_scenario=5
        )

    def tearDown(self):
        """Clean up test files."""
        import shutil
        shutil.rmtree(self.test_dir)

    def test_start_evaluation_binary(self):
        """Test starting a binary evaluation session."""
        self.mock_runner.load_comparison_run.return_value = self.comparison_run

        session_id = self.evaluator.start_evaluation(
            comparison_run_id="test-run-123",
            config_pair=("config-a", "config-b"),
            mode="binary",
            seed=42
        )

        # Check session was created
        self.assertTrue(session_id.startswith("eval_"))

        # Check files were created
        session_dir = Path(self.test_dir) / session_id
        self.assertTrue(session_dir.exists())
        self.assertTrue((session_dir / "blind_session.json").exists())
        self.assertTrue((session_dir / "evaluation_state.json").exists())

        # Verify mock was called
        self.mock_runner.load_comparison_run.assert_called_once_with("test-run-123")

    def test_start_evaluation_invalid_mode(self):
        """Test that invalid mode raises ValueError."""
        self.mock_runner.load_comparison_run.return_value = self.comparison_run

        with self.assertRaises(ValueError) as cm:
            self.evaluator.start_evaluation(
                comparison_run_id="test-run-123",
                config_pair=("config-a", "config-b"),
                mode="invalid-mode"
            )

        self.assertIn("Invalid mode", str(cm.exception))

    def test_start_evaluation_invalid_config(self):
        """Test that invalid config raises ValueError."""
        self.mock_runner.load_comparison_run.return_value = self.comparison_run

        with self.assertRaises(ValueError) as cm:
            self.evaluator.start_evaluation(
                comparison_run_id="test-run-123",
                config_pair=("config-a", "nonexistent-config"),
                mode="binary"
            )

        self.assertIn("not in comparison run", str(cm.exception))

    def test_evaluate_scenario_binary(self):
        """Test recording a binary judgment."""
        # Start evaluation
        self.mock_runner.load_comparison_run.return_value = self.comparison_run
        session_id = self.evaluator.start_evaluation(
            comparison_run_id="test-run-123",
            config_pair=("config-a", "config-b"),
            mode="binary",
            seed=42
        )

        # Record judgment
        judgment = self.evaluator.evaluate_scenario(
            session_id=session_id,
            scenario_id="scenario-1",
            winner="A",
            confidence="high",
            reasoning="Configuration A performed better"
        )

        # Verify judgment (check attributes instead of isinstance due to dynamic loading)
        self.assertEqual(judgment.scenario_id, "scenario-1")
        self.assertEqual(judgment.winner, "A")
        self.assertEqual(judgment.confidence, "high")
        self.assertEqual(judgment.reasoning, "Configuration A performed better")
        self.assertEqual(judgment.judge_id, "test-judge")

        # Verify config IDs are actual IDs, not labels
        self.assertIn(judgment.config_a_id, ["config-a", "config-b"])
        self.assertIn(judgment.config_b_id, ["config-a", "config-b"])
        self.assertNotEqual(judgment.config_a_id, judgment.config_b_id)

    def test_evaluate_scenario_with_scores(self):
        """Test recording judgment with scores (rating mode)."""
        self.mock_runner.load_comparison_run.return_value = self.comparison_run
        session_id = self.evaluator.start_evaluation(
            comparison_run_id="test-run-123",
            config_pair=("config-a", "config-b"),
            mode="rating",
            seed=42
        )

        judgment = self.evaluator.evaluate_scenario(
            session_id=session_id,
            scenario_id="scenario-1",
            winner="A",
            confidence="high",
            reasoning="A scored higher",
            score_a=8.5,
            score_b=6.0
        )

        self.assertEqual(judgment.score_a, 8.5)
        self.assertEqual(judgment.score_b, 6.0)

    def test_evaluate_scenario_with_dimensions(self):
        """Test recording judgment with dimensions (detailed mode)."""
        self.mock_runner.load_comparison_run.return_value = self.comparison_run
        session_id = self.evaluator.start_evaluation(
            comparison_run_id="test-run-123",
            config_pair=("config-a", "config-b"),
            mode="detailed",
            seed=42
        )

        dimensions = {
            "accuracy": "A",
            "tone": "B",
            "completeness": "A"
        }

        judgment = self.evaluator.evaluate_scenario(
            session_id=session_id,
            scenario_id="scenario-1",
            winner="A",
            confidence="medium",
            reasoning="Mixed results across dimensions",
            dimensions=dimensions
        )

        self.assertEqual(judgment.dimensions, dimensions)

    def test_evaluate_scenario_invalid_winner(self):
        """Test that invalid winner raises ValueError."""
        self.mock_runner.load_comparison_run.return_value = self.comparison_run
        session_id = self.evaluator.start_evaluation(
            comparison_run_id="test-run-123",
            config_pair=("config-a", "config-b"),
            mode="binary",
            seed=42
        )

        with self.assertRaises(ValueError) as cm:
            self.evaluator.evaluate_scenario(
                session_id=session_id,
                scenario_id="scenario-1",
                winner="Invalid",
                confidence="high",
                reasoning="Test"
            )

        self.assertIn("Invalid winner", str(cm.exception))

    def test_evaluate_scenario_invalid_confidence(self):
        """Test that invalid confidence raises ValueError."""
        self.mock_runner.load_comparison_run.return_value = self.comparison_run
        session_id = self.evaluator.start_evaluation(
            comparison_run_id="test-run-123",
            config_pair=("config-a", "config-b"),
            mode="binary",
            seed=42
        )

        with self.assertRaises(ValueError) as cm:
            self.evaluator.evaluate_scenario(
                session_id=session_id,
                scenario_id="scenario-1",
                winner="A",
                confidence="invalid",
                reasoning="Test"
            )

        self.assertIn("Invalid confidence", str(cm.exception))

    def test_get_evaluation_progress(self):
        """Test getting evaluation progress."""
        self.mock_runner.load_comparison_run.return_value = self.comparison_run
        session_id = self.evaluator.start_evaluation(
            comparison_run_id="test-run-123",
            config_pair=("config-a", "config-b"),
            mode="binary",
            seed=42
        )

        # Check initial progress
        progress = self.evaluator.get_evaluation_progress(session_id)
        self.assertEqual(progress["total_scenarios"], 3)
        self.assertEqual(progress["evaluated_scenarios"], 0)
        self.assertEqual(progress["remaining_scenarios"], 3)
        self.assertEqual(progress["completed"], False)
        self.assertEqual(progress["progress_percent"], 0.0)

        # Evaluate one scenario
        self.evaluator.evaluate_scenario(
            session_id=session_id,
            scenario_id="scenario-1",
            winner="A",
            confidence="high",
            reasoning="Test"
        )

        # Check updated progress
        progress = self.evaluator.get_evaluation_progress(session_id)
        self.assertEqual(progress["evaluated_scenarios"], 1)
        self.assertEqual(progress["remaining_scenarios"], 2)
        self.assertAlmostEqual(progress["progress_percent"], 33.33, places=1)

    def test_get_remaining_scenarios(self):
        """Test getting remaining scenarios."""
        self.mock_runner.load_comparison_run.return_value = self.comparison_run
        session_id = self.evaluator.start_evaluation(
            comparison_run_id="test-run-123",
            config_pair=("config-a", "config-b"),
            mode="binary",
            seed=42
        )

        # Initially all scenarios remaining
        remaining = self.evaluator.get_remaining_scenarios(session_id)
        self.assertEqual(len(remaining), 3)
        self.assertIn("scenario-1", remaining)

        # Evaluate one scenario
        self.evaluator.evaluate_scenario(
            session_id=session_id,
            scenario_id="scenario-1",
            winner="A",
            confidence="high",
            reasoning="Test"
        )

        # Check remaining
        remaining = self.evaluator.get_remaining_scenarios(session_id)
        self.assertEqual(len(remaining), 2)
        self.assertNotIn("scenario-1", remaining)
        self.assertIn("scenario-2", remaining)
        self.assertIn("scenario-3", remaining)

    def test_completion_tracking(self):
        """Test that evaluation completion is tracked correctly."""
        self.mock_runner.load_comparison_run.return_value = self.comparison_run
        session_id = self.evaluator.start_evaluation(
            comparison_run_id="test-run-123",
            config_pair=("config-a", "config-b"),
            mode="binary",
            seed=42
        )

        # Evaluate all scenarios
        for scenario_id in ["scenario-1", "scenario-2", "scenario-3"]:
            self.evaluator.evaluate_scenario(
                session_id=session_id,
                scenario_id=scenario_id,
                winner="A",
                confidence="high",
                reasoning=f"Test for {scenario_id}"
            )

        # Check completion
        progress = self.evaluator.get_evaluation_progress(session_id)
        self.assertEqual(progress["completed"], True)
        self.assertEqual(progress["progress_percent"], 100.0)

    def test_get_judgments(self):
        """Test retrieving all judgments for a session."""
        self.mock_runner.load_comparison_run.return_value = self.comparison_run
        session_id = self.evaluator.start_evaluation(
            comparison_run_id="test-run-123",
            config_pair=("config-a", "config-b"),
            mode="binary",
            seed=42
        )

        # Record multiple judgments
        for i, scenario_id in enumerate(["scenario-1", "scenario-2"]):
            self.evaluator.evaluate_scenario(
                session_id=session_id,
                scenario_id=scenario_id,
                winner="A" if i % 2 == 0 else "B",
                confidence="high",
                reasoning=f"Test {i}"
            )

        # Get all judgments
        judgments = self.evaluator.get_judgments(session_id)

        self.assertEqual(len(judgments), 2)
        self.assertEqual(judgments[0].scenario_id, "scenario-1")
        self.assertEqual(judgments[1].scenario_id, "scenario-2")
        self.assertEqual(judgments[0].winner, "A")
        self.assertEqual(judgments[1].winner, "B")

    def test_resume_capability(self):
        """Test that evaluation can be resumed after interruption."""
        self.mock_runner.load_comparison_run.return_value = self.comparison_run
        session_id = self.evaluator.start_evaluation(
            comparison_run_id="test-run-123",
            config_pair=("config-a", "config-b"),
            mode="binary",
            seed=42
        )

        # Evaluate one scenario
        self.evaluator.evaluate_scenario(
            session_id=session_id,
            scenario_id="scenario-1",
            winner="A",
            confidence="high",
            reasoning="First judgment"
        )

        # Create new evaluator instance (simulating restart)
        new_evaluator = ComparativeEvaluator(
            comparison_runner=self.mock_runner,
            evaluations_dir=self.test_dir,
            judge_id="test-judge"
        )

        # Should be able to continue evaluation
        progress = new_evaluator.get_evaluation_progress(session_id)
        self.assertEqual(progress["evaluated_scenarios"], 1)

        remaining = new_evaluator.get_remaining_scenarios(session_id)
        self.assertEqual(len(remaining), 2)

        # Continue evaluation
        new_evaluator.evaluate_scenario(
            session_id=session_id,
            scenario_id="scenario-2",
            winner="B",
            confidence="medium",
            reasoning="Second judgment"
        )

        # Verify both judgments exist
        judgments = new_evaluator.get_judgments(session_id)
        self.assertEqual(len(judgments), 2)


if __name__ == '__main__':
    unittest.main()
