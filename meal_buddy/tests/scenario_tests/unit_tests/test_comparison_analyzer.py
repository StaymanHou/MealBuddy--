"""
Unit tests for ComparisonAnalyzer.

Tests statistical analysis, significance testing, and report generation.
"""

import pytest
import tempfile
import os
import json
import shutil
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch
from datetime import datetime

# Dynamic imports to avoid module path issues
import importlib.util

_current_dir = os.path.dirname(os.path.abspath(__file__))
_parent_dir = os.path.dirname(_current_dir)

def _load_module(module_name, filename):
    """Load a module from file path."""
    module_path = os.path.join(_parent_dir, filename)
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

# Load modules
_models = _load_module("test_analyzer_models", "models.py")
_comparison_analyzer_module = _load_module("test_comparison_analyzer", "comparison_analyzer.py")
_comparative_evaluator_module = _load_module("test_analyzer_evaluator", "comparative_evaluator.py")
_comparative_runner_module = _load_module("test_analyzer_runner", "comparative_runner.py")

AgentConfiguration = _models.AgentConfiguration
ComparisonRun = _models.ComparisonRun
ComparisonJudgment = _models.ComparisonJudgment
ComparisonReport = _models.ComparisonReport
StatisticalResult = _models.StatisticalResult
ComparisonAnalyzer = _comparison_analyzer_module.ComparisonAnalyzer


def _create_judgment(
    scenario_id: str,
    config_a_id: str,
    config_b_id: str,
    winner: str,
    confidence: str = "high"
) -> ComparisonJudgment:
    """Helper to create ComparisonJudgment."""
    return ComparisonJudgment(
        scenario_id=scenario_id,
        config_a_id=config_a_id,
        config_b_id=config_b_id,
        winner=winner,
        confidence=confidence,
        reasoning=f"{winner} performed better",
        judge_id="test-judge"
    )


@pytest.fixture
def analyzer_setup():
    """Set up test fixtures for ComparisonAnalyzer tests."""
    # Create temporary directory for test data
    test_dir = tempfile.mkdtemp()

    # Create mock evaluator and runner
    mock_evaluator = Mock()
    mock_runner = Mock()

    # Create analyzer
    analyzer = ComparisonAnalyzer(
        comparative_evaluator=mock_evaluator,
        comparative_runner=mock_runner
    )

    yield test_dir, mock_evaluator, mock_runner, analyzer

    # Cleanup: Remove temporary directory
    shutil.rmtree(test_dir, ignore_errors=True)


class TestComparisonAnalyzer:
    """Test cases for ComparisonAnalyzer."""

    def test_calculate_win_rates_simple(self, analyzer_setup):
        """Test calculating win rates with simple data."""
        test_dir, mock_evaluator, mock_runner, analyzer = analyzer_setup

        judgments = [
            _create_judgment("s1", "config-a", "config-b", "A"),
            _create_judgment("s2", "config-a", "config-b", "A"),
            _create_judgment("s3", "config-a", "config-b", "B"),
            _create_judgment("s4", "config-a", "config-b", "Tie"),
        ]

        win_counts = analyzer._calculate_win_rates(
            judgments,
            "config-a",
            "config-b"
        )

        assert win_counts["a"] == 2
        assert win_counts["b"] == 1
        assert win_counts["tie"] == 1

    def test_calculate_win_rates_all_ties(self, analyzer_setup):
        """Test win rate calculation when all judgments are ties."""
        test_dir, mock_evaluator, mock_runner, analyzer = analyzer_setup

        judgments = [
            _create_judgment("s1", "config-a", "config-b", "Tie"),
            _create_judgment("s2", "config-a", "config-b", "Tie"),
        ]

        win_counts = analyzer._calculate_win_rates(
            judgments,
            "config-a",
            "config-b"
        )

        assert win_counts["a"] == 0
        assert win_counts["b"] == 0
        assert win_counts["tie"] == 2

    def test_calculate_win_rates_one_sided(self, analyzer_setup):
        """Test win rate calculation with one-sided wins."""
        test_dir, mock_evaluator, mock_runner, analyzer = analyzer_setup

        judgments = [
            _create_judgment("s1", "config-a", "config-b", "A"),
            _create_judgment("s2", "config-a", "config-b", "A"),
            _create_judgment("s3", "config-a", "config-b", "A"),
        ]

        win_counts = analyzer._calculate_win_rates(
            judgments,
            "config-a",
            "config-b"
        )

        assert win_counts["a"] == 3
        assert win_counts["b"] == 0
        assert win_counts["tie"] == 0

    def test_significance_test_all_ties(self, analyzer_setup):
        """Test significance testing when all judgments are ties."""
        test_dir, mock_evaluator, mock_runner, analyzer = analyzer_setup

        win_counts = {"a": 0, "b": 0, "tie": 10}

        is_significant, p_value = analyzer._test_significance(
            win_counts,
            significance_level=0.05
        )

        assert not is_significant
        assert p_value == 1.0

    def test_significance_test_balanced(self, analyzer_setup):
        """Test significance testing with balanced wins."""
        test_dir, mock_evaluator, mock_runner, analyzer = analyzer_setup

        win_counts = {"a": 5, "b": 5, "tie": 0}

        is_significant, p_value = analyzer._test_significance(
            win_counts,
            significance_level=0.05
        )

        # 5-5 split should not be significant
        assert not is_significant
        assert p_value > 0.05

    def test_significance_test_one_sided_small_sample(self, analyzer_setup):
        """Test significance with one-sided wins (small sample)."""
        test_dir, mock_evaluator, mock_runner, analyzer = analyzer_setup

        win_counts = {"a": 9, "b": 1, "tie": 0}

        is_significant, p_value = analyzer._test_significance(
            win_counts,
            significance_level=0.05
        )

        # 9-1 split should be significant
        assert is_significant
        assert p_value < 0.05

    def test_significance_test_large_sample(self, analyzer_setup):
        """Test significance with large sample (uses normal approximation)."""
        test_dir, mock_evaluator, mock_runner, analyzer = analyzer_setup

        win_counts = {"a": 65, "b": 35, "tie": 0}

        is_significant, p_value = analyzer._test_significance(
            win_counts,
            significance_level=0.05
        )

        # 65-35 split should be significant for n=100
        assert is_significant
        assert p_value < 0.05

    def test_binomial_test_exact(self, analyzer_setup):
        """Test exact binomial test calculation."""
        test_dir, mock_evaluator, mock_runner, analyzer = analyzer_setup

        # Test case: 8 successes out of 10 trials, p=0.5
        p_value = analyzer._binomial_test_exact(
            successes=8,
            trials=10,
            p_null=0.5
        )

        # P(X >= 8) + P(X <= 2) for two-tailed test
        # Should be relatively small
        assert p_value < 0.15
        assert p_value > 0.0

    def test_binomial_test_normal_approx(self, analyzer_setup):
        """Test binomial test with normal approximation."""
        test_dir, mock_evaluator, mock_runner, analyzer = analyzer_setup

        # Test case: 65 successes out of 100 trials, p=0.5
        p_value = analyzer._binomial_test_normal_approx(
            successes=65,
            trials=100,
            p_null=0.5
        )

        # Should be statistically significant
        assert p_value < 0.05

    def test_generate_recommendation_not_significant(self, analyzer_setup):
        """Test recommendation when difference is not significant."""
        test_dir, mock_evaluator, mock_runner, analyzer = analyzer_setup

        win_counts = {"a": 5, "b": 5, "tie": 0}

        recommended, reasoning = analyzer._generate_recommendation(
            config_a_id="config-a",
            config_b_id="config-b",
            win_counts=win_counts,
            is_significant=False,
            p_value=0.8
        )

        assert recommended == "Neither"
        assert "No statistically significant" in reasoning
        assert "Either configuration is acceptable" in reasoning

    def test_generate_recommendation_a_wins(self, analyzer_setup):
        """Test recommendation when Config A wins significantly."""
        test_dir, mock_evaluator, mock_runner, analyzer = analyzer_setup

        win_counts = {"a": 8, "b": 2, "tie": 0}

        recommended, reasoning = analyzer._generate_recommendation(
            config_a_id="config-a",
            config_b_id="config-b",
            win_counts=win_counts,
            is_significant=True,
            p_value=0.02
        )

        assert recommended == "config-a"
        assert "Configuration A" in reasoning
        assert "significantly better" in reasoning
        assert "8-2-0" in reasoning

    def test_generate_recommendation_b_wins(self, analyzer_setup):
        """Test recommendation when Config B wins significantly."""
        test_dir, mock_evaluator, mock_runner, analyzer = analyzer_setup

        win_counts = {"a": 2, "b": 8, "tie": 0}

        recommended, reasoning = analyzer._generate_recommendation(
            config_a_id="config-a",
            config_b_id="config-b",
            win_counts=win_counts,
            is_significant=True,
            p_value=0.02
        )

        assert recommended == "config-b"
        assert "Configuration B" in reasoning
        assert "significantly better" in reasoning

    def test_analyze_by_category(self, analyzer_setup):
        """Test category-level analysis."""
        test_dir, mock_evaluator, mock_runner, analyzer = analyzer_setup

        judgments = [
            # Onboarding scenarios: A wins
            _create_judgment("onboarding_01", "config-a", "config-b", "A"),
            _create_judgment("onboarding_02", "config-a", "config-b", "A"),

            # Recipe scenarios: B wins
            _create_judgment("recipe_01", "config-a", "config-b", "B"),
            _create_judgment("recipe_02", "config-a", "config-b", "B"),

            # Mixed
            _create_judgment("general_01", "config-a", "config-b", "Tie"),
        ]

        category_analysis = analyzer._analyze_by_category(
            judgments,
            "config-a",
            "config-b",
            "test-run-123"
        )

        # Should have 3 categories
        assert len(category_analysis) == 3
        assert "onboarding" in category_analysis
        assert "recipe" in category_analysis
        assert "general" in category_analysis

        # Check onboarding stats
        onboarding = category_analysis["onboarding"]
        assert onboarding["total_scenarios"] == 2
        assert onboarding["wins_a"] == 2
        assert onboarding["wins_b"] == 0
        assert onboarding["win_rate_a"] == 100.0

        # Check recipe stats
        recipe = category_analysis["recipe"]
        assert recipe["total_scenarios"] == 2
        assert recipe["wins_a"] == 0
        assert recipe["wins_b"] == 2
        assert recipe["win_rate_b"] == 100.0

    def test_analyze_evaluation_complete(self, analyzer_setup):
        """Test full analysis of completed evaluation."""
        test_dir, mock_evaluator, mock_runner, analyzer = analyzer_setup

        # Mock evaluation state
        eval_state = {
            "session_id": "test-session",
            "comparison_run_id": "test-run",
            "completed": True,
            "scenarios_evaluated": ["s1", "s2", "s3"]
        }

        # Mock blind session
        blind_session = Mock()
        blind_session.config_pair = ("config-a", "config-b")
        blind_session.scenario_ids = ["s1", "s2", "s3"]
        blind_session.comparison_run_id = "test-run"

        # Mock judgments
        judgments = [
            _create_judgment("s1", "config-a", "config-b", "A"),
            _create_judgment("s2", "config-a", "config-b", "A"),
            _create_judgment("s3", "config-a", "config-b", "B"),
        ]

        # Set up mocks
        mock_evaluator._load_evaluation_state.return_value = eval_state
        mock_evaluator._load_blind_session.return_value = blind_session
        mock_evaluator.get_judgments.return_value = judgments
        mock_runner.load_comparison_run.return_value = Mock(
            results={"config-a": {}, "config-b": {}}
        )

        # Run analysis
        report = analyzer.analyze_evaluation("test-session")

        # Verify report
        assert report.comparison_run_id == "test-run"
        assert report.config_a_id == "config-a"
        assert report.config_b_id == "config-b"
        assert len(report.human_judgments) == 3

        # Win rates should be calculated correctly
        # 2 wins for A, 1 win for B, 0 ties
        assert report.win_rate_a == pytest.approx(66.67, abs=0.1)
        assert report.win_rate_b == pytest.approx(33.33, abs=0.1)
        assert report.tie_rate == 0.0

    def test_analyze_evaluation_not_complete(self, analyzer_setup):
        """Test analysis fails when evaluation not complete."""
        test_dir, mock_evaluator, mock_runner, analyzer = analyzer_setup

        eval_state = {
            "session_id": "test-session",
            "completed": False,
            "scenarios_evaluated": ["s1"]
        }

        blind_session = Mock()
        blind_session.scenario_ids = ["s1", "s2", "s3"]

        mock_evaluator._load_evaluation_state.return_value = eval_state
        mock_evaluator._load_blind_session.return_value = blind_session

        with pytest.raises(ValueError) as exc_info:
            analyzer.analyze_evaluation("test-session")

        assert "not complete" in str(exc_info.value)

    def test_save_report(self, analyzer_setup):
        """Test saving report to file."""
        test_dir, mock_evaluator, mock_runner, analyzer = analyzer_setup

        # Create a simple report
        report = ComparisonReport(
            comparison_run_id="test-run",
            config_a_id="config-a",
            config_b_id="config-b",
            win_rate_a=60.0,
            win_rate_b=40.0,
            tie_rate=0.0,
            statistically_significant=True,
            p_value=0.03,
            recommended_config="config-a",
            recommendation_reasoning="Config A is better"
        )

        # Save to temp file
        output_file = os.path.join(test_dir, "report.json")
        analyzer.save_report(report, output_file)

        # Verify file exists and can be loaded
        assert os.path.exists(output_file)

        with open(output_file, 'r') as f:
            data = json.load(f)

        assert data["comparison_run_id"] == "test-run"
        assert data["recommended_config"] == "config-a"
        assert data["win_rate_a"] == pytest.approx(60.0)

    def test_generate_summary_text(self, analyzer_setup):
        """Test generating human-readable summary."""
        test_dir, mock_evaluator, mock_runner, analyzer = analyzer_setup

        report = ComparisonReport(
            comparison_run_id="test-run-123",
            config_a_id="prod-baseline",
            config_b_id="low-temp",
            win_rate_a=65.0,
            win_rate_b=25.0,
            tie_rate=10.0,
            statistically_significant=True,
            p_value=0.02,
            recommended_config="prod-baseline",
            recommendation_reasoning="Config A significantly better"
        )

        summary = analyzer.generate_summary_text(report)

        # Verify key sections present
        assert "CONFIGURATION COMPARISON REPORT" in summary
        assert "test-run-123" in summary
        assert "prod-baseline" in summary
        assert "low-temp" in summary
        assert "65.0%" in summary
        assert "25.0%" in summary
        assert "10.0%" in summary
        assert "Yes" in summary  # Statistically significant
        assert "0.0200" in summary  # P-value
        assert "RECOMMENDATION" in summary

    def test_standard_normal_cdf(self, analyzer_setup):
        """Test standard normal CDF calculation."""
        test_dir, mock_evaluator, mock_runner, analyzer = analyzer_setup

        # Test known values
        # P(Z <= 0) = 0.5
        assert analyzer._standard_normal_cdf(0.0) == pytest.approx(0.5, abs=0.001)

        # P(Z <= 1.96) ≈ 0.975
        assert analyzer._standard_normal_cdf(1.96) == pytest.approx(0.975, abs=0.01)

        # P(Z <= -1.96) ≈ 0.025
        assert analyzer._standard_normal_cdf(-1.96) == pytest.approx(0.025, abs=0.01)

    def test_edge_case_empty_judgments(self, analyzer_setup):
        """Test handling of empty judgment list."""
        test_dir, mock_evaluator, mock_runner, analyzer = analyzer_setup

        win_counts = {"a": 0, "b": 0, "tie": 0}

        # Should handle gracefully
        is_significant, p_value = analyzer._test_significance(
            win_counts,
            significance_level=0.05
        )

        assert not is_significant
        assert p_value == 1.0

    def test_edge_case_single_judgment(self, analyzer_setup):
        """Test handling of single judgment."""
        test_dir, mock_evaluator, mock_runner, analyzer = analyzer_setup

        judgments = [
            _create_judgment("s1", "config-a", "config-b", "A")
        ]

        win_counts = analyzer._calculate_win_rates(
            judgments,
            "config-a",
            "config-b"
        )

        assert win_counts["a"] == 1
        assert win_counts["b"] == 0
        assert win_counts["tie"] == 0

        # Single judgment should not be significant
        is_significant, p_value = analyzer._test_significance(
            win_counts,
            significance_level=0.05
        )

        # 1 vs 0 with n=1 should not reach significance
        assert not is_significant
