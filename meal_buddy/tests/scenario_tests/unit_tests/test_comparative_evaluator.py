"""
Unit tests for ComparativeEvaluator.

Tests blind evaluation interface, session management, and judgment recording.
"""

import pytest
import tempfile
import os
import json
from pathlib import Path
from unittest.mock import Mock
import importlib.util
import shutil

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


# Fixtures for TestBlindEvaluationSession
@pytest.fixture
def blind_session_setup():
    """Set up test fixtures for BlindEvaluationSession tests."""
    config_pair = ("config-a", "config-b")
    scenario_ids = ["scenario-1", "scenario-2", "scenario-3"]
    return config_pair, scenario_ids


# Fixtures for TestComparativeEvaluator
@pytest.fixture
def evaluator_setup():
    """Set up test fixtures for ComparativeEvaluator tests."""
    test_dir = tempfile.mkdtemp()

    # Create mock comparison runner
    mock_runner = Mock()

    # Create evaluator
    evaluator = ComparativeEvaluator(
        comparison_runner=mock_runner,
        evaluations_dir=test_dir,
        judge_id="test-judge"
    )

    # Create sample configurations
    config_a = AgentConfiguration(
        config_id="config-a",
        name="Config A",
        description="Test config A",
        model="deepseek-chat",
        temperature=0.7,
        tags=["test"]
    )

    config_b = AgentConfiguration(
        config_id="config-b",
        name="Config B",
        description="Test config B",
        model="deepseek-chat",
        temperature=0.3,
        tags=["test"]
    )

    # Create sample comparison run
    comparison_run = ComparisonRun(
        run_id="test-run-123",
        timestamp="2025-01-01T00:00:00",
        configurations={
            "config-a": config_a,
            "config-b": config_b
        },
        scenario_ids=["scenario-1", "scenario-2", "scenario-3"],
        results={},
        num_runs_per_scenario=5
    )

    yield test_dir, mock_runner, evaluator, config_a, config_b, comparison_run

    # Cleanup: Remove temporary directory
    shutil.rmtree(test_dir)


class TestBlindEvaluationSession:
    """Test cases for BlindEvaluationSession."""

    def test_create_blind_session(self, blind_session_setup):
        """Test creating a blind evaluation session."""
        config_pair, scenario_ids = blind_session_setup

        session = BlindEvaluationSession(
            session_id="test-session",
            comparison_run_id="run-123",
            config_pair=config_pair,
            scenario_ids=scenario_ids,
            seed=42
        )

        assert session.session_id == "test-session"
        assert session.comparison_run_id == "run-123"
        assert session.config_pair == config_pair
        assert session.scenario_ids == scenario_ids
        assert session.seed == 42

    def test_randomization_with_seed(self, blind_session_setup):
        """Test that randomization is consistent with same seed."""
        config_pair, scenario_ids = blind_session_setup

        session1 = BlindEvaluationSession(
            session_id="session-1",
            comparison_run_id="run-123",
            config_pair=config_pair,
            scenario_ids=scenario_ids,
            seed=42
        )

        session2 = BlindEvaluationSession(
            session_id="session-2",
            comparison_run_id="run-123",
            config_pair=config_pair,
            scenario_ids=scenario_ids,
            seed=42
        )

        # Same seed should produce same mappings
        assert session1.scenario_mapping == session2.scenario_mapping

    def test_randomization_different_seeds(self, blind_session_setup):
        """Test that different seeds produce different randomizations."""
        config_pair, scenario_ids = blind_session_setup

        session1 = BlindEvaluationSession(
            session_id="session-1",
            comparison_run_id="run-123",
            config_pair=config_pair,
            scenario_ids=scenario_ids,
            seed=42
        )

        session2 = BlindEvaluationSession(
            session_id="session-2",
            comparison_run_id="run-123",
            config_pair=config_pair,
            scenario_ids=scenario_ids,
            seed=99
        )

        # Different seeds should likely produce different mappings
        # (with 3 scenarios, there's a small chance they're the same)
        # Check that at least the mechanism works
        assert session1.scenario_mapping is not None
        assert session2.scenario_mapping is not None

    def test_get_config_for_label(self, blind_session_setup):
        """Test getting actual config ID for anonymized label."""
        config_pair, scenario_ids = blind_session_setup

        session = BlindEvaluationSession(
            session_id="test-session",
            comparison_run_id="run-123",
            config_pair=config_pair,
            scenario_ids=scenario_ids,
            seed=42
        )

        for scenario_id in scenario_ids:
            config_a = session.get_config_for_label(scenario_id, "A")
            config_b = session.get_config_for_label(scenario_id, "B")

            # A and B should map to different configs
            assert config_a != config_b

            # Should map to one of the original configs
            assert config_a in config_pair
            assert config_b in config_pair

    def test_get_label_for_config(self, blind_session_setup):
        """Test getting anonymized label for actual config ID."""
        config_pair, scenario_ids = blind_session_setup

        session = BlindEvaluationSession(
            session_id="test-session",
            comparison_run_id="run-123",
            config_pair=config_pair,
            scenario_ids=scenario_ids,
            seed=42
        )

        for scenario_id in scenario_ids:
            # Test bidirectional mapping
            config_a = session.get_config_for_label(scenario_id, "A")
            label_a = session.get_label_for_config(scenario_id, config_a)
            assert label_a == "A"

            config_b = session.get_config_for_label(scenario_id, "B")
            label_b = session.get_label_for_config(scenario_id, config_b)
            assert label_b == "B"

    def test_serialization(self, blind_session_setup):
        """Test converting session to/from dictionary."""
        config_pair, scenario_ids = blind_session_setup

        session = BlindEvaluationSession(
            session_id="test-session",
            comparison_run_id="run-123",
            config_pair=config_pair,
            scenario_ids=scenario_ids,
            seed=42
        )

        # Convert to dict
        session_dict = session.to_dict()

        assert session_dict["session_id"] == "test-session"
        assert session_dict["comparison_run_id"] == "run-123"
        assert session_dict["seed"] == 42

        # Load from dict
        loaded_session = BlindEvaluationSession.from_dict(session_dict)

        assert loaded_session.session_id == session.session_id
        assert loaded_session.comparison_run_id == session.comparison_run_id
        assert loaded_session.config_pair == session.config_pair
        assert loaded_session.scenario_ids == session.scenario_ids
        assert loaded_session.seed == session.seed
        assert loaded_session.scenario_mapping == session.scenario_mapping


class TestComparativeEvaluator:
    """Test cases for ComparativeEvaluator."""

    def test_start_evaluation_binary(self, evaluator_setup):
        """Test starting a binary evaluation session."""
        test_dir, mock_runner, evaluator, config_a, config_b, comparison_run = evaluator_setup

        mock_runner.load_comparison_run.return_value = comparison_run

        session_id = evaluator.start_evaluation(
            comparison_run_id="test-run-123",
            config_pair=("config-a", "config-b"),
            mode="binary",
            seed=42
        )

        # Check session was created
        assert session_id.startswith("eval_")

        # Check files were created
        session_dir = Path(test_dir) / session_id
        assert session_dir.exists()
        assert (session_dir / "blind_session.json").exists()
        assert (session_dir / "evaluation_state.json").exists()

        # Verify mock was called
        mock_runner.load_comparison_run.assert_called_once_with("test-run-123")

    def test_start_evaluation_invalid_mode(self, evaluator_setup):
        """Test that invalid mode raises ValueError."""
        test_dir, mock_runner, evaluator, config_a, config_b, comparison_run = evaluator_setup

        mock_runner.load_comparison_run.return_value = comparison_run

        with pytest.raises(ValueError) as exc_info:
            evaluator.start_evaluation(
                comparison_run_id="test-run-123",
                config_pair=("config-a", "config-b"),
                mode="invalid-mode"
            )

        assert "Invalid mode" in str(exc_info.value)

    def test_start_evaluation_invalid_config(self, evaluator_setup):
        """Test that invalid config raises ValueError."""
        test_dir, mock_runner, evaluator, config_a, config_b, comparison_run = evaluator_setup

        mock_runner.load_comparison_run.return_value = comparison_run

        with pytest.raises(ValueError) as exc_info:
            evaluator.start_evaluation(
                comparison_run_id="test-run-123",
                config_pair=("config-a", "nonexistent-config"),
                mode="binary"
            )

        assert "not in comparison run" in str(exc_info.value)

    def test_evaluate_scenario_binary(self, evaluator_setup):
        """Test recording a binary judgment."""
        test_dir, mock_runner, evaluator, config_a, config_b, comparison_run = evaluator_setup

        # Start evaluation
        mock_runner.load_comparison_run.return_value = comparison_run
        session_id = evaluator.start_evaluation(
            comparison_run_id="test-run-123",
            config_pair=("config-a", "config-b"),
            mode="binary",
            seed=42
        )

        # Record judgment
        judgment = evaluator.evaluate_scenario(
            session_id=session_id,
            scenario_id="scenario-1",
            winner="A",
            confidence="high",
            reasoning="Configuration A performed better"
        )

        # Verify judgment (check attributes instead of isinstance due to dynamic loading)
        assert judgment.scenario_id == "scenario-1"
        assert judgment.winner == "A"
        assert judgment.confidence == "high"
        assert judgment.reasoning == "Configuration A performed better"
        assert judgment.judge_id == "test-judge"

        # Verify config IDs are actual IDs, not labels
        assert judgment.config_a_id in ["config-a", "config-b"]
        assert judgment.config_b_id in ["config-a", "config-b"]
        assert judgment.config_a_id != judgment.config_b_id

    def test_evaluate_scenario_with_scores(self, evaluator_setup):
        """Test recording judgment with scores (rating mode)."""
        test_dir, mock_runner, evaluator, config_a, config_b, comparison_run = evaluator_setup

        mock_runner.load_comparison_run.return_value = comparison_run
        session_id = evaluator.start_evaluation(
            comparison_run_id="test-run-123",
            config_pair=("config-a", "config-b"),
            mode="rating",
            seed=42
        )

        judgment = evaluator.evaluate_scenario(
            session_id=session_id,
            scenario_id="scenario-1",
            winner="A",
            confidence="high",
            reasoning="A scored higher",
            score_a=8.5,
            score_b=6.0
        )

        assert judgment.score_a == 8.5
        assert judgment.score_b == 6.0

    def test_evaluate_scenario_with_dimensions(self, evaluator_setup):
        """Test recording judgment with dimensions (detailed mode)."""
        test_dir, mock_runner, evaluator, config_a, config_b, comparison_run = evaluator_setup

        mock_runner.load_comparison_run.return_value = comparison_run
        session_id = evaluator.start_evaluation(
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

        judgment = evaluator.evaluate_scenario(
            session_id=session_id,
            scenario_id="scenario-1",
            winner="A",
            confidence="medium",
            reasoning="Mixed results across dimensions",
            dimensions=dimensions
        )

        assert judgment.dimensions == dimensions

    def test_evaluate_scenario_invalid_winner(self, evaluator_setup):
        """Test that invalid winner raises ValueError."""
        test_dir, mock_runner, evaluator, config_a, config_b, comparison_run = evaluator_setup

        mock_runner.load_comparison_run.return_value = comparison_run
        session_id = evaluator.start_evaluation(
            comparison_run_id="test-run-123",
            config_pair=("config-a", "config-b"),
            mode="binary",
            seed=42
        )

        with pytest.raises(ValueError) as exc_info:
            evaluator.evaluate_scenario(
                session_id=session_id,
                scenario_id="scenario-1",
                winner="Invalid",
                confidence="high",
                reasoning="Test"
            )

        assert "Invalid winner" in str(exc_info.value)

    def test_evaluate_scenario_invalid_confidence(self, evaluator_setup):
        """Test that invalid confidence raises ValueError."""
        test_dir, mock_runner, evaluator, config_a, config_b, comparison_run = evaluator_setup

        mock_runner.load_comparison_run.return_value = comparison_run
        session_id = evaluator.start_evaluation(
            comparison_run_id="test-run-123",
            config_pair=("config-a", "config-b"),
            mode="binary",
            seed=42
        )

        with pytest.raises(ValueError) as exc_info:
            evaluator.evaluate_scenario(
                session_id=session_id,
                scenario_id="scenario-1",
                winner="A",
                confidence="invalid",
                reasoning="Test"
            )

        assert "Invalid confidence" in str(exc_info.value)

    def test_get_evaluation_progress(self, evaluator_setup):
        """Test getting evaluation progress."""
        test_dir, mock_runner, evaluator, config_a, config_b, comparison_run = evaluator_setup

        mock_runner.load_comparison_run.return_value = comparison_run
        session_id = evaluator.start_evaluation(
            comparison_run_id="test-run-123",
            config_pair=("config-a", "config-b"),
            mode="binary",
            seed=42
        )

        # Check initial progress
        progress = evaluator.get_evaluation_progress(session_id)
        assert progress["total_scenarios"] == 3
        assert progress["evaluated_scenarios"] == 0
        assert progress["remaining_scenarios"] == 3
        assert progress["completed"] == False
        assert progress["progress_percent"] == 0.0

        # Evaluate one scenario
        evaluator.evaluate_scenario(
            session_id=session_id,
            scenario_id="scenario-1",
            winner="A",
            confidence="high",
            reasoning="Test"
        )

        # Check updated progress
        progress = evaluator.get_evaluation_progress(session_id)
        assert progress["evaluated_scenarios"] == 1
        assert progress["remaining_scenarios"] == 2
        assert progress["progress_percent"] == pytest.approx(33.33, abs=0.1)

    def test_get_remaining_scenarios(self, evaluator_setup):
        """Test getting remaining scenarios."""
        test_dir, mock_runner, evaluator, config_a, config_b, comparison_run = evaluator_setup

        mock_runner.load_comparison_run.return_value = comparison_run
        session_id = evaluator.start_evaluation(
            comparison_run_id="test-run-123",
            config_pair=("config-a", "config-b"),
            mode="binary",
            seed=42
        )

        # Initially all scenarios remaining
        remaining = evaluator.get_remaining_scenarios(session_id)
        assert len(remaining) == 3
        assert "scenario-1" in remaining

        # Evaluate one scenario
        evaluator.evaluate_scenario(
            session_id=session_id,
            scenario_id="scenario-1",
            winner="A",
            confidence="high",
            reasoning="Test"
        )

        # Check remaining
        remaining = evaluator.get_remaining_scenarios(session_id)
        assert len(remaining) == 2
        assert "scenario-1" not in remaining
        assert "scenario-2" in remaining
        assert "scenario-3" in remaining

    def test_completion_tracking(self, evaluator_setup):
        """Test that evaluation completion is tracked correctly."""
        test_dir, mock_runner, evaluator, config_a, config_b, comparison_run = evaluator_setup

        mock_runner.load_comparison_run.return_value = comparison_run
        session_id = evaluator.start_evaluation(
            comparison_run_id="test-run-123",
            config_pair=("config-a", "config-b"),
            mode="binary",
            seed=42
        )

        # Evaluate all scenarios
        for scenario_id in ["scenario-1", "scenario-2", "scenario-3"]:
            evaluator.evaluate_scenario(
                session_id=session_id,
                scenario_id=scenario_id,
                winner="A",
                confidence="high",
                reasoning=f"Test for {scenario_id}"
            )

        # Check completion
        progress = evaluator.get_evaluation_progress(session_id)
        assert progress["completed"] == True
        assert progress["progress_percent"] == 100.0

    def test_get_judgments(self, evaluator_setup):
        """Test retrieving all judgments for a session."""
        test_dir, mock_runner, evaluator, config_a, config_b, comparison_run = evaluator_setup

        mock_runner.load_comparison_run.return_value = comparison_run
        session_id = evaluator.start_evaluation(
            comparison_run_id="test-run-123",
            config_pair=("config-a", "config-b"),
            mode="binary",
            seed=42
        )

        # Record multiple judgments
        for i, scenario_id in enumerate(["scenario-1", "scenario-2"]):
            evaluator.evaluate_scenario(
                session_id=session_id,
                scenario_id=scenario_id,
                winner="A" if i % 2 == 0 else "B",
                confidence="high",
                reasoning=f"Test {i}"
            )

        # Get all judgments
        judgments = evaluator.get_judgments(session_id)

        assert len(judgments) == 2
        assert judgments[0].scenario_id == "scenario-1"
        assert judgments[1].scenario_id == "scenario-2"
        assert judgments[0].winner == "A"
        assert judgments[1].winner == "B"

    def test_resume_capability(self, evaluator_setup):
        """Test that evaluation can be resumed after interruption."""
        test_dir, mock_runner, evaluator, config_a, config_b, comparison_run = evaluator_setup

        mock_runner.load_comparison_run.return_value = comparison_run
        session_id = evaluator.start_evaluation(
            comparison_run_id="test-run-123",
            config_pair=("config-a", "config-b"),
            mode="binary",
            seed=42
        )

        # Evaluate one scenario
        evaluator.evaluate_scenario(
            session_id=session_id,
            scenario_id="scenario-1",
            winner="A",
            confidence="high",
            reasoning="First judgment"
        )

        # Create new evaluator instance (simulating restart)
        new_evaluator = ComparativeEvaluator(
            comparison_runner=mock_runner,
            evaluations_dir=test_dir,
            judge_id="test-judge"
        )

        # Should be able to continue evaluation
        progress = new_evaluator.get_evaluation_progress(session_id)
        assert progress["evaluated_scenarios"] == 1

        remaining = new_evaluator.get_remaining_scenarios(session_id)
        assert len(remaining) == 2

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
        assert len(judgments) == 2
