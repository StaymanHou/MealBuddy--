"""
Statistical Analysis for Comparative Evaluations.

This module provides statistical analysis of human judgments from blind evaluations,
including win rate calculations, significance testing, and recommendation generation.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from collections import Counter, defaultdict
from datetime import datetime
import os
import importlib.util

# Load models dynamically to avoid circular imports
_current_dir = os.path.dirname(os.path.abspath(__file__))

def _load_module(module_name, file_name):
    """Load a module from file path."""
    module_path = os.path.join(_current_dir, file_name)
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

# Load required modules
_models = _load_module("analyzer_models", "models.py")
_comparative_evaluator_module = _load_module("analyzer_comparative_evaluator", "comparative_evaluator.py")
_comparative_runner_module = _load_module("analyzer_comparative_runner", "comparative_runner.py")

ComparisonRun = _models.ComparisonRun
ComparisonJudgment = _models.ComparisonJudgment
ComparisonReport = _models.ComparisonReport
StatisticalResult = _models.StatisticalResult
ComparativeEvaluator = _comparative_evaluator_module.ComparativeEvaluator
ComparativeRunner = _comparative_runner_module.ComparativeRunner

logger = logging.getLogger(__name__)


class ComparisonAnalyzer:
    """
    Statistical analyzer for configuration comparison results.

    Analyzes human judgments from blind evaluations to determine:
    - Win rates (A vs B vs Tie)
    - Statistical significance
    - Category-level performance
    - Recommendations
    """

    def __init__(
        self,
        comparative_evaluator: ComparativeEvaluator,
        comparative_runner: ComparativeRunner
    ):
        """
        Initialize the comparison analyzer.

        Args:
            comparative_evaluator: ComparativeEvaluator for loading judgments
            comparative_runner: ComparativeRunner for loading comparison runs
        """
        self.evaluator = comparative_evaluator
        self.runner = comparative_runner

        logger.info("ComparisonAnalyzer initialized")

    def analyze_evaluation(
        self,
        session_id: str,
        significance_level: float = 0.05
    ) -> ComparisonReport:
        """
        Analyze an evaluation session and generate comprehensive report.

        Args:
            session_id: Evaluation session ID
            significance_level: Alpha level for significance testing (default 0.05)

        Returns:
            ComparisonReport with statistical analysis and recommendations

        Raises:
            ValueError: If evaluation not complete or invalid
        """
        # Load evaluation data
        eval_state = self.evaluator._load_evaluation_state(session_id)
        blind_session = self.evaluator._load_blind_session(session_id)
        judgments = self.evaluator.get_judgments(session_id)

        # Verify evaluation is complete
        if not eval_state["completed"]:
            raise ValueError(
                f"Evaluation session {session_id} is not complete. "
                f"Progress: {len(eval_state['scenarios_evaluated'])}/{len(blind_session.scenario_ids)}"
            )

        # Get config IDs
        config_a_id, config_b_id = blind_session.config_pair

        logger.info(
            f"Analyzing evaluation session: {session_id}\\n"
            f"  Config A: {config_a_id}\\n"
            f"  Config B: {config_b_id}\\n"
            f"  Judgments: {len(judgments)}"
        )

        # Calculate win rates
        win_counts = self._calculate_win_rates(judgments, config_a_id, config_b_id)

        # Statistical significance testing
        is_significant, p_value = self._test_significance(
            win_counts,
            significance_level
        )

        # Determine recommendation
        recommended_config, recommendation_reasoning = self._generate_recommendation(
            config_a_id,
            config_b_id,
            win_counts,
            is_significant,
            p_value
        )

        # Category-level analysis
        category_analysis = self._analyze_by_category(
            judgments,
            config_a_id,
            config_b_id,
            blind_session.comparison_run_id
        )

        # Load automated metrics if available
        automated_metrics = self._load_automated_metrics(
            blind_session.comparison_run_id,
            config_a_id,
            config_b_id
        )

        # Create report
        total_judgments = win_counts["a"] + win_counts["b"] + win_counts["tie"]
        report = ComparisonReport(
            comparison_run_id=blind_session.comparison_run_id,
            config_a_id=config_a_id,
            config_b_id=config_b_id,
            automated_metrics=automated_metrics,
            human_judgments=judgments,
            win_rate_a=(win_counts["a"] / total_judgments) * 100 if total_judgments > 0 else 0.0,
            win_rate_b=(win_counts["b"] / total_judgments) * 100 if total_judgments > 0 else 0.0,
            tie_rate=(win_counts["tie"] / total_judgments) * 100 if total_judgments > 0 else 0.0,
            statistically_significant=is_significant,
            p_value=p_value,
            recommended_config=recommended_config,
            recommendation_reasoning=recommendation_reasoning,
            category_analysis=category_analysis
        )

        logger.info(
            f"Analysis complete:\\n"
            f"  Win rate A: {report.win_rate_a:.1f}%\\n"
            f"  Win rate B: {report.win_rate_b:.1f}%\\n"
            f"  Tie rate: {report.tie_rate:.1f}%\\n"
            f"  Significant: {is_significant} (p={p_value:.4f})\\n"
            f"  Recommendation: {recommended_config}"
        )

        return report

    def _calculate_win_rates(
        self,
        judgments: List[ComparisonJudgment],
        config_a_id: str,
        config_b_id: str
    ) -> Dict[str, int]:
        """
        Calculate win counts for each configuration.

        Args:
            judgments: List of ComparisonJudgment objects
            config_a_id: Config A ID
            config_b_id: Config B ID

        Returns:
            Dictionary with win counts: {"a": int, "b": int, "tie": int}
        """
        win_counts = {"a": 0, "b": 0, "tie": 0}

        for judgment in judgments:
            if judgment.winner == "Tie":
                win_counts["tie"] += 1
            else:
                # Determine which config won
                if judgment.winner == "A":
                    winner_config_id = judgment.config_a_id
                else:  # winner == "B"
                    winner_config_id = judgment.config_b_id

                # Map to actual config ID
                if winner_config_id == config_a_id:
                    win_counts["a"] += 1
                elif winner_config_id == config_b_id:
                    win_counts["b"] += 1

        logger.debug(f"Win counts: A={win_counts['a']}, B={win_counts['b']}, Tie={win_counts['tie']}")
        return win_counts

    def _test_significance(
        self,
        win_counts: Dict[str, int],
        significance_level: float
    ) -> Tuple[bool, float]:
        """
        Test statistical significance using binomial test.

        Tests if one configuration wins significantly more than the other.
        Uses two-tailed binomial test (null hypothesis: p = 0.5).

        Args:
            win_counts: Dictionary with win counts
            significance_level: Alpha level (e.g., 0.05)

        Returns:
            Tuple of (is_significant, p_value)
        """
        wins_a = win_counts["a"]
        wins_b = win_counts["b"]
        ties = win_counts["tie"]

        # Only consider decisive wins (exclude ties)
        total_decisive = wins_a + wins_b

        if total_decisive == 0:
            # All ties, no significance
            return False, 1.0

        # Binomial test: probability of observing this many wins by chance
        # Null hypothesis: P(A wins) = 0.5
        p_value = self._binomial_test(
            successes=max(wins_a, wins_b),
            trials=total_decisive,
            p_null=0.5
        )

        is_significant = p_value < significance_level

        logger.debug(
            f"Significance test: decisive={total_decisive}, "
            f"max_wins={max(wins_a, wins_b)}, p={p_value:.4f}, "
            f"significant={is_significant}"
        )

        return is_significant, p_value

    def _binomial_test(
        self,
        successes: int,
        trials: int,
        p_null: float = 0.5
    ) -> float:
        """
        Two-tailed binomial test.

        Tests null hypothesis that true probability is p_null.

        Args:
            successes: Number of successes observed
            trials: Total number of trials
            p_null: Null hypothesis probability (default 0.5)

        Returns:
            Two-tailed p-value
        """
        if trials == 0:
            return 1.0

        # Use normal approximation for large samples
        if trials >= 30:
            return self._binomial_test_normal_approx(successes, trials, p_null)

        # Exact binomial test for small samples
        return self._binomial_test_exact(successes, trials, p_null)

    def _binomial_test_normal_approx(
        self,
        successes: int,
        trials: int,
        p_null: float
    ) -> float:
        """
        Binomial test using normal approximation.

        Valid for large samples (n >= 30, np >= 5, n(1-p) >= 5).

        Args:
            successes: Number of successes
            trials: Number of trials
            p_null: Null hypothesis probability

        Returns:
            Two-tailed p-value
        """
        import math

        # Expected value and standard deviation under null
        expected = trials * p_null
        std_dev = math.sqrt(trials * p_null * (1 - p_null))

        if std_dev == 0:
            return 1.0

        # Z-score with continuity correction
        z_score = abs(successes - expected - 0.5) / std_dev

        # Two-tailed p-value from standard normal
        p_value = 2 * (1 - self._standard_normal_cdf(z_score))

        return min(p_value, 1.0)

    def _binomial_test_exact(
        self,
        successes: int,
        trials: int,
        p_null: float
    ) -> float:
        """
        Exact binomial test for small samples.

        Args:
            successes: Number of successes
            trials: Number of trials
            p_null: Null hypothesis probability

        Returns:
            Two-tailed p-value
        """
        # Calculate probability of observing k successes
        def binomial_prob(k, n, p):
            """Binomial probability P(X = k)."""
            from math import comb
            return comb(n, k) * (p ** k) * ((1 - p) ** (n - k))

        # Probability of observed result
        observed_prob = binomial_prob(successes, trials, p_null)

        # Sum probabilities of outcomes as or more extreme
        p_value = 0.0
        for k in range(trials + 1):
            prob_k = binomial_prob(k, trials, p_null)
            if prob_k <= observed_prob:
                p_value += prob_k

        return min(p_value, 1.0)

    def _standard_normal_cdf(self, z: float) -> float:
        """
        Cumulative distribution function for standard normal.

        Approximation using error function.

        Args:
            z: Z-score

        Returns:
            P(Z <= z)
        """
        import math
        return 0.5 * (1 + math.erf(z / math.sqrt(2)))

    def _generate_recommendation(
        self,
        config_a_id: str,
        config_b_id: str,
        win_counts: Dict[str, int],
        is_significant: bool,
        p_value: float
    ) -> Tuple[str, str]:
        """
        Generate recommendation based on analysis results.

        Args:
            config_a_id: Config A ID
            config_b_id: Config B ID
            win_counts: Win counts dictionary
            is_significant: Whether difference is statistically significant
            p_value: P-value from significance test

        Returns:
            Tuple of (recommended_config_id, reasoning)
        """
        wins_a = win_counts["a"]
        wins_b = win_counts["b"]
        ties = win_counts["tie"]
        total = wins_a + wins_b + ties

        # If not significant, recommend neither
        if not is_significant:
            reasoning = (
                f"No statistically significant difference found (p={p_value:.4f}). "
                f"Win rates: A={wins_a}/{total} ({wins_a/total*100:.1f}%), "
                f"B={wins_b}/{total} ({wins_b/total*100:.1f}%). "
                f"Either configuration is acceptable."
            )
            return "Neither", reasoning

        # Determine winner
        if wins_a > wins_b:
            winner_id = config_a_id
            winner_label = "A"
            winner_wins = wins_a
            loser_wins = wins_b
        else:
            winner_id = config_b_id
            winner_label = "B"
            winner_wins = wins_b
            loser_wins = wins_a

        # Generate reasoning
        win_margin = winner_wins - loser_wins
        reasoning = (
            f"Configuration {winner_label} ({winner_id}) is significantly better "
            f"(p={p_value:.4f}, α=0.05). "
            f"Win record: {winner_wins}-{loser_wins}-{ties} "
            f"(margin: +{win_margin}). "
            f"Recommend using Configuration {winner_label} for production."
        )

        return winner_id, reasoning

    def _analyze_by_category(
        self,
        judgments: List[ComparisonJudgment],
        config_a_id: str,
        config_b_id: str,
        comparison_run_id: str
    ) -> Dict[str, Dict[str, any]]:
        """
        Perform category-level analysis.

        Groups scenarios by category and calculates win rates per category.

        Args:
            judgments: List of ComparisonJudgment objects
            config_a_id: Config A ID
            config_b_id: Config B ID
            comparison_run_id: Comparison run ID

        Returns:
            Dictionary mapping category -> statistics
        """
        # Load comparison run to get scenario categories
        try:
            comparison_run = self.runner.load_comparison_run(comparison_run_id)
        except FileNotFoundError:
            logger.warning(f"Could not load comparison run {comparison_run_id} for category analysis")
            return {}

        # Group judgments by category
        category_judgments = defaultdict(list)

        # We need to map scenario_id -> category
        # This requires loading scenario metadata from comparison_run
        # For now, we'll skip this if data isn't available

        # Simple category analysis based on scenario_id patterns
        # (This is a placeholder - real implementation would load scenario metadata)
        for judgment in judgments:
            # Extract category from scenario_id if possible
            # Example: "onboarding_01" -> "onboarding"
            parts = judgment.scenario_id.split("_")
            category = parts[0] if len(parts) > 1 else "general"
            category_judgments[category].append(judgment)

        # Calculate per-category statistics
        category_analysis = {}
        for category, cat_judgments in category_judgments.items():
            win_counts = self._calculate_win_rates(cat_judgments, config_a_id, config_b_id)
            total = win_counts["a"] + win_counts["b"] + win_counts["tie"]

            category_analysis[category] = {
                "total_scenarios": total,
                "wins_a": win_counts["a"],
                "wins_b": win_counts["b"],
                "ties": win_counts["tie"],
                "win_rate_a": (win_counts["a"] / total * 100) if total > 0 else 0.0,
                "win_rate_b": (win_counts["b"] / total * 100) if total > 0 else 0.0,
                "tie_rate": (win_counts["tie"] / total * 100) if total > 0 else 0.0
            }

        logger.debug(f"Category analysis: {len(category_analysis)} categories")
        return category_analysis

    def _load_automated_metrics(
        self,
        comparison_run_id: str,
        config_a_id: str,
        config_b_id: str
    ) -> Dict[str, any]:
        """
        Load automated metrics from comparison run.

        Args:
            comparison_run_id: Comparison run ID
            config_a_id: Config A ID
            config_b_id: Config B ID

        Returns:
            Dictionary with automated metrics
        """
        try:
            comparison_run = self.runner.load_comparison_run(comparison_run_id)

            # Calculate aggregate metrics for each config
            results_a = comparison_run.results.get(config_a_id, {})
            results_b = comparison_run.results.get(config_b_id, {})

            def aggregate_results(results: Dict[str, StatisticalResult]) -> Dict[str, float]:
                """Aggregate statistical results."""
                if not results:
                    return {}

                pass_rates = [r.pass_rate for r in results.values()]
                avg_scores = [r.avg_score for r in results.values() if r.avg_score is not None]
                exec_times = [r.avg_execution_time for r in results.values()]

                return {
                    "pass_rate": sum(pass_rates) / len(pass_rates) if pass_rates else 0.0,
                    "avg_score": sum(avg_scores) / len(avg_scores) if avg_scores else None,
                    "avg_execution_time": sum(exec_times) / len(exec_times) if exec_times else 0.0,
                    "scenarios_count": len(results)
                }

            return {
                "config_a": aggregate_results(results_a),
                "config_b": aggregate_results(results_b)
            }

        except Exception as e:
            logger.warning(f"Could not load automated metrics: {e}")
            return {}

    def save_report(self, report: ComparisonReport, output_file: str):
        """
        Save comparison report to file.

        Args:
            report: ComparisonReport to save
            output_file: Path to output file (JSON)
        """
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report.to_dict(), f, ensure_ascii=False, indent=2)

        logger.info(f"Saved comparison report to: {output_file}")

    def generate_summary_text(self, report: ComparisonReport) -> str:
        """
        Generate human-readable summary text from report.

        Args:
            report: ComparisonReport

        Returns:
            Formatted summary text
        """
        lines = []
        lines.append("=" * 80)
        lines.append("CONFIGURATION COMPARISON REPORT")
        lines.append("=" * 80)
        lines.append("")
        lines.append(f"Comparison Run: {report.comparison_run_id}")
        lines.append(f"Configuration A: {report.config_a_id}")
        lines.append(f"Configuration B: {report.config_b_id}")
        lines.append("")

        # Win rates
        lines.append("HUMAN EVALUATION RESULTS")
        lines.append("-" * 80)
        lines.append(f"Total Judgments: {len(report.human_judgments)}")
        lines.append(f"Win Rate A: {report.win_rate_a:.1f}%")
        lines.append(f"Win Rate B: {report.win_rate_b:.1f}%")
        lines.append(f"Tie Rate: {report.tie_rate:.1f}%")
        lines.append("")

        # Statistical significance
        lines.append("STATISTICAL SIGNIFICANCE")
        lines.append("-" * 80)
        lines.append(f"Statistically Significant: {'Yes' if report.statistically_significant else 'No'}")
        lines.append(f"P-value: {report.p_value:.4f}")
        lines.append("")

        # Recommendation
        lines.append("RECOMMENDATION")
        lines.append("-" * 80)
        lines.append(f"Recommended Config: {report.recommended_config}")
        lines.append(f"Reasoning: {report.recommendation_reasoning}")
        lines.append("")

        # Category analysis
        if report.category_analysis:
            lines.append("CATEGORY BREAKDOWN")
            lines.append("-" * 80)
            for category, stats in report.category_analysis.items():
                lines.append(f"\n{category.upper()}:")
                lines.append(f"  Total: {stats['total_scenarios']} scenarios")
                lines.append(f"  Win Rate A: {stats['win_rate_a']:.1f}%")
                lines.append(f"  Win Rate B: {stats['win_rate_b']:.1f}%")
                lines.append(f"  Tie Rate: {stats['tie_rate']:.1f}%")
            lines.append("")

        # Automated metrics
        if report.automated_metrics:
            lines.append("AUTOMATED METRICS")
            lines.append("-" * 80)
            config_a_metrics = report.automated_metrics.get("config_a", {})
            config_b_metrics = report.automated_metrics.get("config_b", {})

            if config_a_metrics:
                lines.append(f"\nConfiguration A:")
                lines.append(f"  Pass Rate: {config_a_metrics.get('pass_rate', 0):.1%}")
                if config_a_metrics.get('avg_score') is not None:
                    lines.append(f"  Avg Score: {config_a_metrics['avg_score']:.2f}")
                lines.append(f"  Avg Execution Time: {config_a_metrics.get('avg_execution_time', 0):.2f}s")

            if config_b_metrics:
                lines.append(f"\nConfiguration B:")
                lines.append(f"  Pass Rate: {config_b_metrics.get('pass_rate', 0):.1%}")
                if config_b_metrics.get('avg_score') is not None:
                    lines.append(f"  Avg Score: {config_b_metrics['avg_score']:.2f}")
                lines.append(f"  Avg Execution Time: {config_b_metrics.get('avg_execution_time', 0):.2f}s")
            lines.append("")

        lines.append("=" * 80)

        return "\n".join(lines)
