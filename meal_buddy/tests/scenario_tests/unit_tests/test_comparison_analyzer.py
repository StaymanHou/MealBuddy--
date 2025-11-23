"""
Unit tests for ComparisonAnalyzer.

Tests statistical analysis, significance testing, and report generation.
"""

import unittest
import tempfile
import os
import json
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch
from datetime import datetime
import sys

# Add parent directories to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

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


class TestComparisonAnalyzer(unittest.TestCase):
    """Test cases for ComparisonAnalyzer."""

    def setUp(self):
        """Set up test fixtures."""
        # Create temporary directory for test data
        self.test_dir = tempfile.mkdtemp()

        # Create mock evaluator and runner
        self.mock_evaluator = Mock()
        self.mock_runner = Mock()

        # Create analyzer
        self.analyzer = ComparisonAnalyzer(
            comparative_evaluator=self.mock_evaluator,
            comparative_runner=self.mock_runner
        )

    def tearDown(self):
        """Clean up test fixtures."""
        import shutil
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def _create_judgment(
        self,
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

    def test_calculate_win_rates_simple(self):
        """Test calculating win rates with simple data."""
        judgments = [
            self._create_judgment("s1", "config-a", "config-b", "A"),
            self._create_judgment("s2", "config-a", "config-b", "A"),
            self._create_judgment("s3", "config-a", "config-b", "B"),
            self._create_judgment("s4", "config-a", "config-b", "Tie"),
        ]

        win_counts = self.analyzer._calculate_win_rates(
            judgments,
            "config-a",
            "config-b"
        )

        self.assertEqual(win_counts["a"], 2)
        self.assertEqual(win_counts["b"], 1)
        self.assertEqual(win_counts["tie"], 1)

    def test_calculate_win_rates_all_ties(self):
        """Test win rate calculation when all judgments are ties."""
        judgments = [
            self._create_judgment("s1", "config-a", "config-b", "Tie"),
            self._create_judgment("s2", "config-a", "config-b", "Tie"),
        ]

        win_counts = self.analyzer._calculate_win_rates(
            judgments,
            "config-a",
            "config-b"
        )

        self.assertEqual(win_counts["a"], 0)
        self.assertEqual(win_counts["b"], 0)
        self.assertEqual(win_counts["tie"], 2)

    def test_calculate_win_rates_one_sided(self):
        """Test win rate calculation with one-sided wins."""
        judgments = [
            self._create_judgment("s1", "config-a", "config-b", "A"),
            self._create_judgment("s2", "config-a", "config-b", "A"),
            self._create_judgment("s3", "config-a", "config-b", "A"),
        ]

        win_counts = self.analyzer._calculate_win_rates(
            judgments,
            "config-a",
            "config-b"
        )

        self.assertEqual(win_counts["a"], 3)
        self.assertEqual(win_counts["b"], 0)
        self.assertEqual(win_counts["tie"], 0)

    def test_significance_test_all_ties(self):
        """Test significance testing when all judgments are ties."""
        win_counts = {"a": 0, "b": 0, "tie": 10}

        is_significant, p_value = self.analyzer._test_significance(
            win_counts,
            significance_level=0.05
        )

        self.assertFalse(is_significant)
        self.assertEqual(p_value, 1.0)

    def test_significance_test_balanced(self):
        """Test significance testing with balanced wins."""
        win_counts = {"a": 5, "b": 5, "tie": 0}

        is_significant, p_value = self.analyzer._test_significance(
            win_counts,
            significance_level=0.05
        )

        # 5-5 split should not be significant
        self.assertFalse(is_significant)
        self.assertGreater(p_value, 0.05)

    def test_significance_test_one_sided_small_sample(self):
        """Test significance with one-sided wins (small sample)."""
        win_counts = {"a": 9, "b": 1, "tie": 0}

        is_significant, p_value = self.analyzer._test_significance(
            win_counts,
            significance_level=0.05
        )

        # 9-1 split should be significant
        self.assertTrue(is_significant)
        self.assertLess(p_value, 0.05)

    def test_significance_test_large_sample(self):
        """Test significance with large sample (uses normal approximation)."""
        win_counts = {"a": 65, "b": 35, "tie": 0}

        is_significant, p_value = self.analyzer._test_significance(
            win_counts,
            significance_level=0.05
        )

        # 65-35 split should be significant for n=100
        self.assertTrue(is_significant)
        self.assertLess(p_value, 0.05)

    def test_binomial_test_exact(self):
        """Test exact binomial test calculation."""
        # Test case: 8 successes out of 10 trials, p=0.5
        p_value = self.analyzer._binomial_test_exact(
            successes=8,
            trials=10,
            p_null=0.5
        )

        # P(X >= 8) + P(X <= 2) for two-tailed test
        # Should be relatively small
        self.assertLess(p_value, 0.15)
        self.assertGreater(p_value, 0.0)

    def test_binomial_test_normal_approx(self):
        """Test binomial test with normal approximation."""
        # Test case: 65 successes out of 100 trials, p=0.5
        p_value = self.analyzer._binomial_test_normal_approx(
            successes=65,
            trials=100,
            p_null=0.5
        )

        # Should be statistically significant
        self.assertLess(p_value, 0.05)

    def test_generate_recommendation_not_significant(self):
        """Test recommendation when difference is not significant."""
        win_counts = {"a": 5, "b": 5, "tie": 0}

        recommended, reasoning = self.analyzer._generate_recommendation(
            config_a_id="config-a",
            config_b_id="config-b",
            win_counts=win_counts,
            is_significant=False,
            p_value=0.8
        )

        self.assertEqual(recommended, "Neither")
        self.assertIn("No statistically significant", reasoning)
        self.assertIn("Either configuration is acceptable", reasoning)

    def test_generate_recommendation_a_wins(self):
        """Test recommendation when Config A wins significantly."""
        win_counts = {"a": 8, "b": 2, "tie": 0}

        recommended, reasoning = self.analyzer._generate_recommendation(
            config_a_id="config-a",
            config_b_id="config-b",
            win_counts=win_counts,
            is_significant=True,
            p_value=0.02
        )

        self.assertEqual(recommended, "config-a")
        self.assertIn("Configuration A", reasoning)
        self.assertIn("significantly better", reasoning)
        self.assertIn("8-2-0", reasoning)

    def test_generate_recommendation_b_wins(self):
        """Test recommendation when Config B wins significantly."""
        win_counts = {"a": 2, "b": 8, "tie": 0}

        recommended, reasoning = self.analyzer._generate_recommendation(
            config_a_id="config-a",
            config_b_id="config-b",
            win_counts=win_counts,
            is_significant=True,
            p_value=0.02
        )

        self.assertEqual(recommended, "config-b")
        self.assertIn("Configuration B", reasoning)
        self.assertIn("significantly better", reasoning)

    def test_analyze_by_category(self):
        """Test category-level analysis."""
        judgments = [
            # Onboarding scenarios: A wins
            self._create_judgment("onboarding_01", "config-a", "config-b", "A"),
            self._create_judgment("onboarding_02", "config-a", "config-b", "A"),

            # Recipe scenarios: B wins
            self._create_judgment("recipe_01", "config-a", "config-b", "B"),
            self._create_judgment("recipe_02", "config-a", "config-b", "B"),

            # Mixed
            self._create_judgment("general_01", "config-a", "config-b", "Tie"),
        ]

        category_analysis = self.analyzer._analyze_by_category(
            judgments,
            "config-a",
            "config-b",
            "test-run-123"
        )

        # Should have 3 categories
        self.assertEqual(len(category_analysis), 3)
        self.assertIn("onboarding", category_analysis)
        self.assertIn("recipe", category_analysis)
        self.assertIn("general", category_analysis)

        # Check onboarding stats
        onboarding = category_analysis["onboarding"]
        self.assertEqual(onboarding["total_scenarios"], 2)
        self.assertEqual(onboarding["wins_a"], 2)
        self.assertEqual(onboarding["wins_b"], 0)
        self.assertEqual(onboarding["win_rate_a"], 100.0)

        # Check recipe stats
        recipe = category_analysis["recipe"]
        self.assertEqual(recipe["total_scenarios"], 2)
        self.assertEqual(recipe["wins_a"], 0)
        self.assertEqual(recipe["wins_b"], 2)
        self.assertEqual(recipe["win_rate_b"], 100.0)

    def test_analyze_evaluation_complete(self):
        """Test full analysis of completed evaluation."""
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
            self._create_judgment("s1", "config-a", "config-b", "A"),
            self._create_judgment("s2", "config-a", "config-b", "A"),
            self._create_judgment("s3", "config-a", "config-b", "B"),
        ]

        # Set up mocks
        self.mock_evaluator._load_evaluation_state.return_value = eval_state
        self.mock_evaluator._load_blind_session.return_value = blind_session
        self.mock_evaluator.get_judgments.return_value = judgments
        self.mock_runner.load_comparison_run.return_value = Mock(
            results={"config-a": {}, "config-b": {}}
        )

        # Run analysis
        report = self.analyzer.analyze_evaluation("test-session")

        # Verify report
        self.assertEqual(report.comparison_run_id, "test-run")
        self.assertEqual(report.config_a_id, "config-a")
        self.assertEqual(report.config_b_id, "config-b")
        self.assertEqual(len(report.human_judgments), 3)

        # Win rates should be calculated correctly
        # 2 wins for A, 1 win for B, 0 ties
        self.assertAlmostEqual(report.win_rate_a, 66.67, places=1)
        self.assertAlmostEqual(report.win_rate_b, 33.33, places=1)
        self.assertEqual(report.tie_rate, 0.0)

    def test_analyze_evaluation_not_complete(self):
        """Test analysis fails when evaluation not complete."""
        eval_state = {
            "session_id": "test-session",
            "completed": False,
            "scenarios_evaluated": ["s1"]
        }

        blind_session = Mock()
        blind_session.scenario_ids = ["s1", "s2", "s3"]

        self.mock_evaluator._load_evaluation_state.return_value = eval_state
        self.mock_evaluator._load_blind_session.return_value = blind_session

        with self.assertRaises(ValueError) as context:
            self.analyzer.analyze_evaluation("test-session")

        self.assertIn("not complete", str(context.exception))

    def test_save_report(self):
        """Test saving report to file."""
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
        output_file = os.path.join(self.test_dir, "report.json")
        self.analyzer.save_report(report, output_file)

        # Verify file exists and can be loaded
        self.assertTrue(os.path.exists(output_file))

        with open(output_file, 'r') as f:
            data = json.load(f)

        self.assertEqual(data["comparison_run_id"], "test-run")
        self.assertEqual(data["recommended_config"], "config-a")
        self.assertAlmostEqual(data["win_rate_a"], 60.0)

    def test_generate_summary_text(self):
        """Test generating human-readable summary."""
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

        summary = self.analyzer.generate_summary_text(report)

        # Verify key sections present
        self.assertIn("CONFIGURATION COMPARISON REPORT", summary)
        self.assertIn("test-run-123", summary)
        self.assertIn("prod-baseline", summary)
        self.assertIn("low-temp", summary)
        self.assertIn("65.0%", summary)
        self.assertIn("25.0%", summary)
        self.assertIn("10.0%", summary)
        self.assertIn("Yes", summary)  # Statistically significant
        self.assertIn("0.0200", summary)  # P-value
        self.assertIn("RECOMMENDATION", summary)

    def test_standard_normal_cdf(self):
        """Test standard normal CDF calculation."""
        # Test known values
        # P(Z <= 0) = 0.5
        self.assertAlmostEqual(
            self.analyzer._standard_normal_cdf(0.0),
            0.5,
            places=3
        )

        # P(Z <= 1.96) ≈ 0.975
        self.assertAlmostEqual(
            self.analyzer._standard_normal_cdf(1.96),
            0.975,
            places=2
        )

        # P(Z <= -1.96) ≈ 0.025
        self.assertAlmostEqual(
            self.analyzer._standard_normal_cdf(-1.96),
            0.025,
            places=2
        )

    def test_edge_case_empty_judgments(self):
        """Test handling of empty judgment list."""
        win_counts = {"a": 0, "b": 0, "tie": 0}

        # Should handle gracefully
        is_significant, p_value = self.analyzer._test_significance(
            win_counts,
            significance_level=0.05
        )

        self.assertFalse(is_significant)
        self.assertEqual(p_value, 1.0)

    def test_edge_case_single_judgment(self):
        """Test handling of single judgment."""
        judgments = [
            self._create_judgment("s1", "config-a", "config-b", "A")
        ]

        win_counts = self.analyzer._calculate_win_rates(
            judgments,
            "config-a",
            "config-b"
        )

        self.assertEqual(win_counts["a"], 1)
        self.assertEqual(win_counts["b"], 0)
        self.assertEqual(win_counts["tie"], 0)

        # Single judgment should not be significant
        is_significant, p_value = self.analyzer._test_significance(
            win_counts,
            significance_level=0.05
        )

        # 1 vs 0 with n=1 should not reach significance
        self.assertFalse(is_significant)


if __name__ == '__main__':
    unittest.main()
