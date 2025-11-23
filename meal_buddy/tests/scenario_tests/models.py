"""
Data models for the test harness.

This module defines the core data structures for test scenarios,
conversation results, evaluation results, and statistical aggregations.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum
from datetime import datetime


class EvaluatorType(Enum):
    """Types of evaluators available."""
    LLM_JUDGE = "llm_judge"
    ALLERGEN_CHECKER = "allergen_checker"
    TOOL_VALIDATOR = "tool_validator"
    DATA_VALIDATOR = "data_validator"
    MANUAL_REVIEW = "manual_review"


@dataclass
class ConversationTurn:
    """A single turn in a conversation."""
    user_message: str
    expected_actions: List[str] = field(default_factory=list)  # Expected tool calls
    expected_outcomes: List[str] = field(default_factory=list)  # Expected outcomes description
    timestamp: Optional[str] = None  # Simulated timestamp for temporal testing
    user_id: str = "user_001"
    username: str = "test_user"


@dataclass
class TestScenario:
    """
    A test scenario defining a complete conversation test case.

    Each scenario represents a specific behavior we want to test,
    with clear expected outcomes and evaluation criteria.
    """
    scenario_id: str
    name: str
    category: str  # e.g., "context_memory", "meal_planning", "multi_user", "dietary_restrictions"
    description: str
    conversation: List[ConversationTurn]
    evaluator_type: EvaluatorType
    model_config: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    evaluation_criteria: Optional[List[str]] = None  # Custom criteria for LLM judge

    def __post_init__(self):
        """Validate scenario after initialization."""
        if not self.scenario_id:
            raise ValueError("scenario_id cannot be empty")
        if not self.conversation:
            raise ValueError("conversation must have at least one turn")
        if not self.model_config:
            # Default model config
            self.model_config = {
                "model": "deepseek-chat",
                "temperature": 0.7
            }


@dataclass
class ToolCall:
    """Record of a tool call made by the agent."""
    tool_name: str
    arguments: Dict[str, Any]
    result: Any
    timestamp: str


@dataclass
class ConversationResult:
    """Result of executing a single conversation."""
    scenario_id: str
    run_id: int
    chat_id: str
    storage_path: str
    conversation_log: List[Dict[str, Any]]  # Full conversation with bot responses
    tool_calls: List[ToolCall]
    execution_time_seconds: float
    success: bool
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EvaluationResult:
    """Result of evaluating a conversation."""
    scenario_id: str
    run_id: int
    evaluator_type: EvaluatorType
    passed: bool
    score: Optional[float] = None  # 1-10 for quality tests, None for binary tests
    reasoning: str = ""
    details: Dict[str, Any] = field(default_factory=dict)
    evaluation_time_seconds: float = 0.0


@dataclass
class RunResult:
    """Complete result of a single scenario run (conversation + evaluation)."""
    scenario_id: str
    run_id: int
    conversation_result: ConversationResult
    evaluation_result: EvaluationResult
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    @property
    def passed(self) -> bool:
        """Whether this run passed."""
        return self.conversation_result.success and self.evaluation_result.passed

    @property
    def score(self) -> Optional[float]:
        """Score for this run (if applicable)."""
        return self.evaluation_result.score

    @property
    def total_time_seconds(self) -> float:
        """Total time for conversation + evaluation."""
        return (
            self.conversation_result.execution_time_seconds +
            self.evaluation_result.evaluation_time_seconds
        )


@dataclass
class StatisticalResult:
    """
    Aggregated statistical results from multiple runs of a scenario.

    This is the primary output format for test results, providing
    statistical confidence through multiple runs.
    """
    scenario_id: str
    scenario_name: str
    category: str
    num_runs: int
    individual_results: List[RunResult]

    # Computed fields (calculated in __post_init__)
    pass_rate: float = 0.0
    avg_score: Optional[float] = None
    median_score: Optional[float] = None
    std_dev: Optional[float] = None
    min_score: Optional[float] = None
    max_score: Optional[float] = None
    avg_execution_time: float = 0.0

    def __post_init__(self):
        """Calculate statistical metrics."""
        if not self.individual_results:
            return

        # Calculate pass rate
        passed_count = sum(1 for r in self.individual_results if r.passed)
        self.pass_rate = passed_count / self.num_runs

        # Calculate score statistics if applicable
        scores = [r.score for r in self.individual_results if r.score is not None]
        if scores:
            self.avg_score = sum(scores) / len(scores)
            sorted_scores = sorted(scores)
            mid = len(sorted_scores) // 2
            if len(sorted_scores) % 2 == 0:
                self.median_score = (sorted_scores[mid - 1] + sorted_scores[mid]) / 2
            else:
                self.median_score = sorted_scores[mid]

            # Standard deviation
            if len(scores) > 1:
                mean = self.avg_score
                variance = sum((x - mean) ** 2 for x in scores) / len(scores)
                self.std_dev = variance ** 0.5

            self.min_score = min(scores)
            self.max_score = max(scores)

        # Calculate average execution time
        times = [r.total_time_seconds for r in self.individual_results]
        self.avg_execution_time = sum(times) / len(times)

    def meets_threshold(
        self,
        pass_threshold: float = 0.95,
        score_threshold: float = 8.0
    ) -> bool:
        """
        Check if results meet quality thresholds.

        Args:
            pass_threshold: Minimum pass rate (0.95 = 95%)
            score_threshold: Minimum average score for quality tests

        Returns:
            True if thresholds are met
        """
        # Binary tests: check pass rate
        if self.avg_score is None:
            return self.pass_rate >= pass_threshold

        # Quality tests: check both pass rate and average score
        return (
            self.pass_rate >= pass_threshold and
            self.avg_score >= score_threshold
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for reporting."""
        return {
            "scenario_id": self.scenario_id,
            "scenario_name": self.scenario_name,
            "category": self.category,
            "num_runs": self.num_runs,
            "pass_rate": self.pass_rate,
            "avg_score": self.avg_score,
            "median_score": self.median_score,
            "std_dev": self.std_dev,
            "min_score": self.min_score,
            "max_score": self.max_score,
            "avg_execution_time": self.avg_execution_time,
            "passed_runs": sum(1 for r in self.individual_results if r.passed),
            "failed_runs": sum(1 for r in self.individual_results if not r.passed)
        }


@dataclass
class TestSuiteResult:
    """Aggregated results for an entire test suite."""
    suite_name: str
    timestamp: str
    model_config: Dict[str, Any]
    scenario_results: List[StatisticalResult]
    total_scenarios: int = 0
    total_runs: int = 0
    total_execution_time: float = 0.0

    def __post_init__(self):
        """Calculate suite-level metrics."""
        self.total_scenarios = len(self.scenario_results)
        self.total_runs = sum(r.num_runs for r in self.scenario_results)
        self.total_execution_time = sum(r.avg_execution_time * r.num_runs for r in self.scenario_results)

    def get_summary(self) -> Dict[str, Any]:
        """Get high-level summary of test suite results."""
        if not self.scenario_results:
            return {
                "total_scenarios": 0,
                "total_runs": 0,
                "overall_pass_rate": 0.0
            }

        # Calculate overall metrics
        all_pass_rates = [r.pass_rate for r in self.scenario_results]
        overall_pass_rate = sum(all_pass_rates) / len(all_pass_rates)

        # Scenarios that meet threshold
        scenarios_passing_threshold = sum(
            1 for r in self.scenario_results if r.meets_threshold()
        )

        # Category breakdown
        category_stats = {}
        for result in self.scenario_results:
            cat = result.category
            if cat not in category_stats:
                category_stats[cat] = {
                    "count": 0,
                    "pass_rates": []
                }
            category_stats[cat]["count"] += 1
            category_stats[cat]["pass_rates"].append(result.pass_rate)

        # Calculate average pass rate per category
        for cat, stats in category_stats.items():
            stats["avg_pass_rate"] = sum(stats["pass_rates"]) / len(stats["pass_rates"])
            del stats["pass_rates"]

        return {
            "suite_name": self.suite_name,
            "timestamp": self.timestamp,
            "total_scenarios": self.total_scenarios,
            "total_runs": self.total_runs,
            "overall_pass_rate": overall_pass_rate,
            "scenarios_meeting_threshold": scenarios_passing_threshold,
            "threshold_percentage": scenarios_passing_threshold / self.total_scenarios if self.total_scenarios > 0 else 0.0,
            "total_execution_time": self.total_execution_time,
            "category_breakdown": category_stats
        }


# ============================================================================
# Configuration Comparison Models (Day 5)
# ============================================================================


@dataclass
class AgentConfiguration:
    """
    Complete configuration for agent execution.

    This defines ALL parameters that affect agent behavior,
    enabling precise comparison of different setups.
    """
    config_id: str  # e.g., "deepseek-chat-0.7-v1"
    name: str  # Human-readable name
    description: str  # What this config represents

    # LLM Configuration
    model: str  # e.g., "deepseek-chat", "deepseek-reasoner", "gpt-4"
    temperature: float  # 0.0 to 1.0
    max_tokens: int = 4096
    top_p: float = 1.0

    # Agent Configuration
    system_prompt_version: str = "v1"  # References prompt registry
    agent_role_description: Optional[str] = None  # Override agent role

    # Tool Configuration
    tool_config: Dict[str, Any] = field(default_factory=dict)

    # Metadata
    cost_per_1k_tokens: Optional[float] = None  # For cost estimation
    expected_latency_ms: Optional[int] = None  # Historical baseline
    tags: List[str] = field(default_factory=list)  # e.g., ["experimental", "production"]

    def to_model_config(self) -> Dict[str, Any]:
        """Convert to model_config dict for TestScenario."""
        return {
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "top_p": self.top_p,
        }


@dataclass
class ComparisonRun:
    """
    Results from running a set of scenarios across multiple configurations.
    """
    run_id: str  # Unique ID for this comparison
    timestamp: str
    configurations: Dict[str, AgentConfiguration]  # config_id -> config
    scenario_ids: List[str]  # Scenarios included in comparison

    # Results: config_id -> scenario_id -> StatisticalResult
    results: Dict[str, Dict[str, StatisticalResult]] = field(default_factory=dict)

    # Metadata
    num_runs_per_scenario: int = 5
    total_execution_time: float = 0.0

    def get_config_result(self, config_id: str, scenario_id: str) -> StatisticalResult:
        """Get result for specific config + scenario."""
        return self.results[config_id][scenario_id]

    def get_all_configs_for_scenario(self, scenario_id: str) -> Dict[str, StatisticalResult]:
        """Get all config results for a scenario (for side-by-side comparison)."""
        return {
            config_id: self.results[config_id][scenario_id]
            for config_id in self.configurations.keys()
            if scenario_id in self.results[config_id]
        }


@dataclass
class ComparisonJudgment:
    """
    Human judgment comparing two configurations on a scenario.
    """
    scenario_id: str
    config_a_id: str
    config_b_id: str

    # Judgment
    winner: str  # "A", "B", or "Tie"
    confidence: str  # "high", "medium", "low"
    reasoning: str

    # Optional detailed ratings
    score_a: Optional[float] = None  # 1-10
    score_b: Optional[float] = None  # 1-10

    # Metadata
    judge_id: str = "human_001"
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    # Specific evaluation dimensions (optional)
    dimensions: Dict[str, str] = field(default_factory=dict)  # e.g., {"accuracy": "A", "tone": "B"}

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "scenario_id": self.scenario_id,
            "config_a_id": self.config_a_id,
            "config_b_id": self.config_b_id,
            "winner": self.winner,
            "confidence": self.confidence,
            "reasoning": self.reasoning,
            "score_a": self.score_a,
            "score_b": self.score_b,
            "judge_id": self.judge_id,
            "timestamp": self.timestamp,
            "dimensions": self.dimensions
        }


@dataclass
class ComparisonReport:
    """
    Aggregated comparison results across all scenarios.
    """
    comparison_run_id: str
    config_a_id: str
    config_b_id: str

    # Automated Metrics
    automated_metrics: Dict[str, Any] = field(default_factory=dict)  # {
        #   "pass_rate_a": 0.95,
        #   "pass_rate_b": 0.92,
        #   "avg_score_a": 8.3,
        #   "avg_score_b": 7.9,
        #   "avg_latency_a": 5.2,
        #   "avg_latency_b": 8.7,
        # }

    # Human Judgments
    human_judgments: List[ComparisonJudgment] = field(default_factory=list)
    win_rate_a: float = 0.0  # Percentage of scenarios where A won
    win_rate_b: float = 0.0
    tie_rate: float = 0.0

    # Statistical Significance
    statistically_significant: bool = False
    p_value: Optional[float] = None

    # Recommendations
    recommended_config: str = "Neither"  # "A", "B", or "Neither"
    recommendation_reasoning: str = ""

    # Category Breakdown
    category_analysis: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for reporting."""
        return {
            "comparison_run_id": self.comparison_run_id,
            "config_a_id": self.config_a_id,
            "config_b_id": self.config_b_id,
            "automated_metrics": self.automated_metrics,
            "human_judgments": [j.to_dict() for j in self.human_judgments],
            "win_rate_a": self.win_rate_a,
            "win_rate_b": self.win_rate_b,
            "tie_rate": self.tie_rate,
            "statistically_significant": self.statistically_significant,
            "p_value": self.p_value,
            "recommended_config": self.recommended_config,
            "recommendation_reasoning": self.recommendation_reasoning,
            "category_analysis": self.category_analysis
        }
