# Configuration Comparison & Manual Review Framework
## Design Document

**Created**: 2025-11-22
**Part of**: Milestone 2 Testing Framework (Days 5 + 10 unified)
**Framework Overview**: See [DESIGN-milestone-2-framework.md](DESIGN-milestone-2-framework.md) for complete testing framework
**Implementation**: See [PLAN-milestone-2.md](PLAN-milestone-2.md) Days 5 and 10 for implementation steps
**Implementation Status**: See [PLAN-milestone-2.md](PLAN-milestone-2.md) for current progress

**Note**: This design unified the original Day 5 (Manual Review) and Day 10 (Model Comparison) into a single, more powerful framework for comparing ANY agent configuration parameters (models, temperatures, prompts, tools, etc.) through side-by-side human evaluation.

---

## Problem Statement

### Original Plans Had Two Issues:

1. **Day 5 (Manual Review)**: Asked humans to rate agent responses in isolation
   - **Problem**: Hard to judge quality without comparison baseline
   - **Reality**: Humans naturally evaluate better with side-by-side comparison

2. **Day 10 (Model Comparison)**: Only compared different models
   - **Problem**: Too narrow - we need to compare many types of configurations:
     - Different LLM models (deepseek-chat vs deepseek-reasoner vs gpt-4)
     - Different temperatures (0.3 vs 0.7 vs 1.0)
     - Different agent system prompts (v1 vs v2 vs v3)
     - Different tool configurations
     - Different combinations of the above

### Revised Approach

Create a **unified Configuration Comparison Framework** that:
- Runs same scenarios across multiple agent configurations
- Enables side-by-side comparison for human evaluation
- Supports automated metrics comparison (pass rates, scores, latency, cost)
- Works for any configuration parameter, not just models

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    Configuration Registry                    │
│  - Config A: deepseek-chat, temp=0.7, prompt_v1            │
│  - Config B: deepseek-reasoner, temp=0.3, prompt_v1        │
│  - Config C: deepseek-chat, temp=0.7, prompt_v2            │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│              Comparative Scenario Runner                     │
│  - Runs same scenarios with each configuration              │
│  - 5 runs per config for statistical confidence             │
│  - Stores results keyed by config                           │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌──────────────────────────┬──────────────────────────────────┐
│   Automated Comparison   │    Human Comparison (CLI)       │
│  - Pass rates            │  - Side-by-side presentation     │
│  - Average scores        │  - Binary choice (A/B/Tie)       │
│  - Latency               │  - Rating mode (score each)      │
│  - Cost estimation       │  - Reasoning capture             │
│  - Statistical tests     │  - Resume capability             │
└──────────────────────────┴──────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                  Comparison Report                          │
│  - Win rates per config                                     │
│  - Statistical significance                                 │
│  - Category-specific analysis                               │
│  - Recommendations                                          │
└─────────────────────────────────────────────────────────────┘
```

---

## Core Data Models

### 1. AgentConfiguration

Complete specification of agent behavior:

```python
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
```

### 2. ComparisonRun

Results from running scenarios across multiple configs:

```python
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
    results: Dict[str, Dict[str, StatisticalResult]]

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
        }
```

### 3. ComparisonJudgment

Human judgment comparing two configurations:

```python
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
    dimensions: Dict[str, str] = field(default_factory=dict)  # e.g., {"accuracy": "A", "tone": "B", "completeness": "Tie"}
```

### 4. ComparisonReport

Aggregated comparison results:

```python
@dataclass
class ComparisonReport:
    """
    Aggregated comparison results across all scenarios.
    """
    comparison_run_id: str
    config_a_id: str
    config_b_id: str

    # Automated Metrics
    automated_metrics: Dict[str, Any]  # {
        #   "pass_rate_a": 0.95,
        #   "pass_rate_b": 0.92,
        #   "avg_score_a": 8.3,
        #   "avg_score_b": 7.9,
        #   "avg_latency_a": 5.2,
        #   "avg_latency_b": 8.7,
        # }

    # Human Judgments
    human_judgments: List[ComparisonJudgment]
    win_rate_a: float  # Percentage of scenarios where A won
    win_rate_b: float
    tie_rate: float

    # Statistical Significance
    statistically_significant: bool
    p_value: Optional[float] = None

    # Recommendations
    recommended_config: str  # "A", "B", or "Neither"
    recommendation_reasoning: str

    # Category Breakdown
    category_analysis: Dict[str, Dict[str, Any]] = field(default_factory=dict)
```

---

## Component Design

### Component 1: Configuration Registry

**File**: `configuration_registry.py` (~150 lines)

**Purpose**: Centralized management of agent configurations

```python
class ConfigurationRegistry:
    """
    Registry for managing and retrieving agent configurations.
    """

    def __init__(self, config_file: Optional[str] = None):
        """Load configurations from YAML or JSON file."""
        self.configs: Dict[str, AgentConfiguration] = {}
        if config_file:
            self.load_from_file(config_file)

    def register(self, config: AgentConfiguration):
        """Register a configuration."""
        self.configs[config.config_id] = config

    def get(self, config_id: str) -> AgentConfiguration:
        """Retrieve a configuration by ID."""
        return self.configs[config_id]

    def list_configs(self, tags: Optional[List[str]] = None) -> List[AgentConfiguration]:
        """List all configurations, optionally filtered by tags."""
        if tags:
            return [c for c in self.configs.values() if any(t in c.tags for t in tags)]
        return list(self.configs.values())

    @staticmethod
    def create_default_configs() -> 'ConfigurationRegistry':
        """Create registry with default comparison configs."""
        registry = ConfigurationRegistry()

        # Production baseline
        registry.register(AgentConfiguration(
            config_id="prod-baseline",
            name="Production Baseline",
            description="Current production configuration",
            model="deepseek-chat",
            temperature=0.7,
            system_prompt_version="v1",
            tags=["production", "baseline"]
        ))

        # Lower temperature for consistency
        registry.register(AgentConfiguration(
            config_id="low-temp",
            name="Low Temperature (0.3)",
            description="More deterministic responses",
            model="deepseek-chat",
            temperature=0.3,
            system_prompt_version="v1",
            tags=["experimental", "low-variance"]
        ))

        # Reasoner model
        registry.register(AgentConfiguration(
            config_id="reasoner",
            name="DeepSeek Reasoner",
            description="Extended reasoning model",
            model="deepseek-reasoner",
            temperature=0.7,
            system_prompt_version="v1",
            tags=["experimental", "reasoner"]
        ))

        return registry
```

**Configuration File Format** (`configs/agent_configs.yaml`):

```yaml
configs:
  - config_id: prod-baseline
    name: Production Baseline
    description: Current production configuration
    model: deepseek-chat
    temperature: 0.7
    max_tokens: 4096
    system_prompt_version: v1
    tags:
      - production
      - baseline
    cost_per_1k_tokens: 0.0014

  - config_id: reasoner
    name: DeepSeek Reasoner
    description: Extended reasoning capabilities
    model: deepseek-reasoner
    temperature: 0.7
    max_tokens: 4096
    system_prompt_version: v1
    tags:
      - experimental
      - reasoner
    cost_per_1k_tokens: 0.0028
```

---

### Component 2: Comparative Scenario Runner

**File**: `comparative_runner.py` (~400 lines)

**Purpose**: Run scenarios across multiple configurations

```python
class ComparativeRunner:
    """
    Runs scenarios across multiple configurations for comparison.
    """

    def __init__(self, scenario_runner: ScenarioRunner):
        self.scenario_runner = scenario_runner
        self.logger = logging.getLogger(__name__)

    def run_comparison(
        self,
        scenarios: List[TestScenario],
        configurations: List[AgentConfiguration],
        num_runs: int = 5,
        parallel: bool = False
    ) -> ComparisonRun:
        """
        Run scenarios with multiple configurations.

        Args:
            scenarios: List of scenarios to run
            configurations: List of configurations to compare
            num_runs: Number of runs per scenario per config
            parallel: Whether to run configs in parallel

        Returns:
            ComparisonRun with all results
        """
        run_id = f"comparison_{uuid.uuid4().hex[:8]}"
        start_time = time.time()

        self.logger.info(f"Starting comparison run: {run_id}")
        self.logger.info(f"  Scenarios: {len(scenarios)}")
        self.logger.info(f"  Configurations: {len(configurations)}")
        self.logger.info(f"  Runs per scenario: {num_runs}")
        self.logger.info(f"  Total executions: {len(scenarios) * len(configurations) * num_runs}")

        # Results storage
        results = {config.config_id: {} for config in configurations}

        # Run each scenario with each config
        for scenario in scenarios:
            self.logger.info(f"\nRunning scenario: {scenario.scenario_id}")

            for config in configurations:
                self.logger.info(f"  Configuration: {config.config_id}")

                # Override scenario's model_config
                scenario_copy = self._apply_config_to_scenario(scenario, config)

                # Run scenario N times with this config
                stat_result = self.scenario_runner.run_scenario(
                    scenario_copy,
                    num_runs=num_runs
                )

                results[config.config_id][scenario.scenario_id] = stat_result

                self.logger.info(f"    Pass rate: {stat_result.pass_rate:.1%}")
                self.logger.info(f"    Avg score: {stat_result.avg_score:.2f}/10")

        # Create comparison run
        comparison_run = ComparisonRun(
            run_id=run_id,
            timestamp=datetime.now().isoformat(),
            configurations={c.config_id: c for c in configurations},
            scenario_ids=[s.scenario_id for s in scenarios],
            results=results,
            num_runs_per_scenario=num_runs,
            total_execution_time=time.time() - start_time
        )

        # Save to disk
        self._save_comparison_run(comparison_run)

        self.logger.info(f"\nComparison complete! Total time: {comparison_run.total_execution_time:.1f}s")
        return comparison_run

    def _apply_config_to_scenario(
        self,
        scenario: TestScenario,
        config: AgentConfiguration
    ) -> TestScenario:
        """Create scenario copy with config applied."""
        scenario_copy = copy.deepcopy(scenario)
        scenario_copy.model_config = config.to_model_config()
        scenario_copy.metadata["config_id"] = config.config_id
        return scenario_copy

    def _save_comparison_run(self, run: ComparisonRun):
        """Save comparison run to disk."""
        output_dir = Path("test_data/comparisons")
        output_dir.mkdir(parents=True, exist_ok=True)

        output_file = output_dir / f"{run.run_id}.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(self._comparison_run_to_dict(run), f, indent=2, ensure_ascii=False)

        self.logger.info(f"Comparison saved to: {output_file}")
```

---

### Component 3: Comparative Human Evaluator (CLI)

**File**: `evaluators/comparative_evaluator.py` (~500 lines)

**Purpose**: Interactive CLI for humans to compare configs side-by-side

```python
class ComparativeEvaluator:
    """
    Interactive CLI for comparing agent configurations side-by-side.
    """

    def __init__(self, comparison_run: ComparisonRun):
        self.comparison_run = comparison_run
        self.judgments: List[ComparisonJudgment] = []
        self.current_index = 0

    def compare_configs(
        self,
        config_a_id: str,
        config_b_id: str,
        mode: str = "binary"  # "binary", "rating", or "detailed"
    ):
        """
        Start interactive comparison session.

        Args:
            config_a_id: First configuration to compare
            config_b_id: Second configuration to compare
            mode: Comparison mode (binary/rating/detailed)
        """
        config_a = self.comparison_run.configurations[config_a_id]
        config_b = self.comparison_run.configurations[config_b_id]

        print("=" * 80)
        print("Configuration Comparison")
        print("=" * 80)
        print(f"\nConfiguration A: {config_a.name}")
        print(f"  {config_a.description}")
        print(f"  Model: {config_a.model}, Temp: {config_a.temperature}")
        print(f"\nConfiguration B: {config_b.name}")
        print(f"  {config_b.description}")
        print(f"  Model: {config_b.model}, Temp: {config_b.temperature}")
        print(f"\nMode: {mode}")
        print(f"Scenarios: {len(self.comparison_run.scenario_ids)}")
        print("=" * 80)
        print()

        # Load existing judgments if resuming
        self._load_existing_judgments(config_a_id, config_b_id)

        # Present each scenario
        for idx, scenario_id in enumerate(self.comparison_run.scenario_ids, 1):
            if idx < self.current_index:
                continue  # Skip already judged

            self._present_scenario_comparison(
                scenario_id, config_a_id, config_b_id, mode, idx
            )

            # Save progress after each judgment
            self._save_progress()

        print("\n✅ Comparison complete!")
        self._print_summary(config_a_id, config_b_id)

    def _present_scenario_comparison(
        self,
        scenario_id: str,
        config_a_id: str,
        config_b_id: str,
        mode: str,
        idx: int
    ):
        """Present single scenario side-by-side and collect judgment."""
        print("\n" + "=" * 80)
        print(f"Scenario {idx}/{len(self.comparison_run.scenario_ids)}: {scenario_id}")
        print("=" * 80)

        # Get results
        result_a = self.comparison_run.get_config_result(config_a_id, scenario_id)
        result_b = self.comparison_run.get_config_result(config_b_id, scenario_id)

        # Show conversation (using first run as representative)
        self._print_conversation(result_a.individual_results[0].conversation_result)

        print("\n" + "-" * 80)
        print("RESPONSE A:")
        print("-" * 80)
        self._print_response(result_a.individual_results[0].conversation_result)

        print("\n" + "-" * 80)
        print("RESPONSE B:")
        print("-" * 80)
        self._print_response(result_b.individual_results[0].conversation_result)

        # Show automated metrics
        print("\n" + "-" * 80)
        print("Automated Metrics:")
        print(f"  Config A: Pass {result_a.pass_rate:.0%}, Score {result_a.avg_score:.1f}/10, Time {result_a.avg_execution_time:.1f}s")
        print(f"  Config B: Pass {result_b.pass_rate:.0%}, Score {result_b.avg_score:.1f}/10, Time {result_b.avg_execution_time:.1f}s")
        print("-" * 80)

        # Collect judgment based on mode
        judgment = self._collect_judgment(scenario_id, config_a_id, config_b_id, mode)
        self.judgments.append(judgment)
        self.current_index = idx + 1

    def _collect_judgment(
        self,
        scenario_id: str,
        config_a_id: str,
        config_b_id: str,
        mode: str
    ) -> ComparisonJudgment:
        """Collect human judgment."""
        print("\n📊 Your Judgment:")

        if mode == "binary":
            # Simple A/B/Tie choice
            while True:
                choice = input("Which is better? [A/B/T(ie)/S(kip)]: ").strip().upper()
                if choice in ["A", "B", "T", "S"]:
                    break
                print("Invalid choice. Please enter A, B, T, or S.")

            if choice == "S":
                winner = "Tie"
                confidence = "low"
                reasoning = "Skipped"
            else:
                winner = "Tie" if choice == "T" else choice

                confidence_input = input("Confidence [H(igh)/M(edium)/L(ow)]: ").strip().upper()
                confidence = {"H": "high", "M": "medium", "L": "low"}.get(confidence_input, "medium")

                reasoning = input("Reasoning (optional): ").strip()
                if not reasoning:
                    reasoning = f"Preferred {winner}"

        elif mode == "rating":
            # Rate each independently
            score_a = float(input("Rate Response A (1-10): ").strip())
            score_b = float(input("Rate Response B (1-10): ").strip())

            if score_a > score_b:
                winner = "A"
            elif score_b > score_a:
                winner = "B"
            else:
                winner = "Tie"

            confidence = "high" if abs(score_a - score_b) >= 2 else "medium"
            reasoning = input("Comments (optional): ").strip()

            return ComparisonJudgment(
                scenario_id=scenario_id,
                config_a_id=config_a_id,
                config_b_id=config_b_id,
                winner=winner,
                confidence=confidence,
                reasoning=reasoning,
                score_a=score_a,
                score_b=score_b
            )

        elif mode == "detailed":
            # Detailed dimensional analysis
            dimensions = {}
            print("\nRate each dimension (A/B/T):")
            for dim in ["accuracy", "completeness", "tone", "helpfulness"]:
                choice = input(f"  {dim.capitalize()}: ").strip().upper()
                dimensions[dim] = choice

            # Overall winner based on dimensions
            a_wins = sum(1 for v in dimensions.values() if v == "A")
            b_wins = sum(1 for v in dimensions.values() if v == "B")

            if a_wins > b_wins:
                winner = "A"
            elif b_wins > a_wins:
                winner = "B"
            else:
                winner = "Tie"

            confidence = input("Overall confidence [H/M/L]: ").strip().upper()
            confidence = {"H": "high", "M": "medium", "L": "low"}.get(confidence, "medium")

            reasoning = input("Overall comments: ").strip()

            return ComparisonJudgment(
                scenario_id=scenario_id,
                config_a_id=config_a_id,
                config_b_id=config_b_id,
                winner=winner,
                confidence=confidence,
                reasoning=reasoning,
                dimensions=dimensions
            )

        return ComparisonJudgment(
            scenario_id=scenario_id,
            config_a_id=config_a_id,
            config_b_id=config_b_id,
            winner=winner,
            confidence=confidence,
            reasoning=reasoning
        )

    def _save_progress(self):
        """Save judgments to disk for resume capability."""
        output_dir = Path("test_data/comparisons/judgments")
        output_dir.mkdir(parents=True, exist_ok=True)

        output_file = output_dir / f"{self.comparison_run.run_id}_judgments.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            judgments_dict = [self._judgment_to_dict(j) for j in self.judgments]
            json.dump({
                "comparison_run_id": self.comparison_run.run_id,
                "current_index": self.current_index,
                "judgments": judgments_dict
            }, f, indent=2, ensure_ascii=False)

    def _load_existing_judgments(self, config_a_id: str, config_b_id: str):
        """Load existing judgments to support resume."""
        output_file = Path(f"test_data/comparisons/judgments/{self.comparison_run.run_id}_judgments.json")
        if output_file.exists():
            with open(output_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.current_index = data.get("current_index", 0)
                # Reconstruct judgments
                for j_dict in data.get("judgments", []):
                    self.judgments.append(ComparisonJudgment(**j_dict))

            print(f"\n✅ Resumed from scenario {self.current_index + 1}")
```

---

### Component 4: Statistical Comparison Analyzer

**File**: `analysis/comparison_analyzer.py` (~300 lines)

**Purpose**: Aggregate comparison results and perform statistical analysis

```python
class ComparisonAnalyzer:
    """
    Analyzes comparison results and generates reports.
    """

    def generate_report(
        self,
        comparison_run: ComparisonRun,
        config_a_id: str,
        config_b_id: str,
        human_judgments: Optional[List[ComparisonJudgment]] = None
    ) -> ComparisonReport:
        """
        Generate comprehensive comparison report.

        Args:
            comparison_run: Comparison run data
            config_a_id: First config ID
            config_b_id: Second config ID
            human_judgments: Optional human judgments

        Returns:
            ComparisonReport with aggregated analysis
        """
        # Collect automated metrics
        automated_metrics = self._compute_automated_metrics(
            comparison_run, config_a_id, config_b_id
        )

        # Analyze human judgments
        win_rate_a = 0.0
        win_rate_b = 0.0
        tie_rate = 0.0

        if human_judgments:
            total = len(human_judgments)
            wins_a = sum(1 for j in human_judgments if j.winner == "A")
            wins_b = sum(1 for j in human_judgments if j.winner == "B")
            ties = sum(1 for j in human_judgments if j.winner == "Tie")

            win_rate_a = wins_a / total
            win_rate_b = wins_b / total
            tie_rate = ties / total

        # Statistical significance test
        significant, p_value = self._test_significance(human_judgments)

        # Determine recommendation
        recommended_config, reasoning = self._determine_recommendation(
            automated_metrics, win_rate_a, win_rate_b, significant
        )

        # Category breakdown
        category_analysis = self._analyze_by_category(
            comparison_run, config_a_id, config_b_id, human_judgments
        )

        report = ComparisonReport(
            comparison_run_id=comparison_run.run_id,
            config_a_id=config_a_id,
            config_b_id=config_b_id,
            automated_metrics=automated_metrics,
            human_judgments=human_judgments or [],
            win_rate_a=win_rate_a,
            win_rate_b=win_rate_b,
            tie_rate=tie_rate,
            statistically_significant=significant,
            p_value=p_value,
            recommended_config=recommended_config,
            recommendation_reasoning=reasoning,
            category_analysis=category_analysis
        )

        return report

    def _compute_automated_metrics(
        self,
        comparison_run: ComparisonRun,
        config_a_id: str,
        config_b_id: str
    ) -> Dict[str, Any]:
        """Compute automated metrics across all scenarios."""
        results_a = comparison_run.results[config_a_id]
        results_b = comparison_run.results[config_b_id]

        # Aggregate across scenarios
        pass_rates_a = [r.pass_rate for r in results_a.values()]
        pass_rates_b = [r.pass_rate for r in results_b.values()]

        scores_a = [r.avg_score for r in results_a.values() if r.avg_score is not None]
        scores_b = [r.avg_score for r in results_b.values() if r.avg_score is not None]

        latencies_a = [r.avg_execution_time for r in results_a.values()]
        latencies_b = [r.avg_execution_time for r in results_b.values()]

        return {
            "pass_rate_a": np.mean(pass_rates_a),
            "pass_rate_b": np.mean(pass_rates_b),
            "avg_score_a": np.mean(scores_a) if scores_a else None,
            "avg_score_b": np.mean(scores_b) if scores_b else None,
            "avg_latency_a": np.mean(latencies_a),
            "avg_latency_b": np.mean(latencies_b),
            "total_scenarios": len(results_a),
        }

    def _test_significance(
        self,
        judgments: Optional[List[ComparisonJudgment]]
    ) -> Tuple[bool, Optional[float]]:
        """
        Perform statistical significance test.

        Uses binomial test: is win rate significantly different from 50%?
        """
        if not judgments or len(judgments) < 10:
            return False, None

        wins_a = sum(1 for j in judgments if j.winner == "A")
        wins_b = sum(1 for j in judgments if j.winner == "B")
        total = wins_a + wins_b  # Exclude ties

        if total == 0:
            return False, None

        # Binomial test: is win rate significantly != 0.5?
        from scipy.stats import binom_test
        p_value = binom_test(max(wins_a, wins_b), total, 0.5, alternative='greater')

        significant = p_value < 0.05
        return significant, p_value

    def _determine_recommendation(
        self,
        automated_metrics: Dict[str, Any],
        win_rate_a: float,
        win_rate_b: float,
        significant: bool
    ) -> Tuple[str, str]:
        """Determine recommended configuration."""
        # Weigh multiple factors
        score_a = 0.0
        score_b = 0.0
        reasons = []

        # Pass rate (weight: 40%)
        if automated_metrics["pass_rate_a"] > automated_metrics["pass_rate_b"]:
            score_a += 0.4
            reasons.append("Config A has higher pass rate")
        elif automated_metrics["pass_rate_b"] > automated_metrics["pass_rate_a"]:
            score_b += 0.4
            reasons.append("Config B has higher pass rate")

        # Quality score (weight: 30%)
        if automated_metrics["avg_score_a"] and automated_metrics["avg_score_b"]:
            if automated_metrics["avg_score_a"] > automated_metrics["avg_score_b"]:
                score_a += 0.3
                reasons.append("Config A has higher quality score")
            elif automated_metrics["avg_score_b"] > automated_metrics["avg_score_a"]:
                score_b += 0.3
                reasons.append("Config B has higher quality score")

        # Human preference (weight: 30%)
        if significant:
            if win_rate_a > win_rate_b:
                score_a += 0.3
                reasons.append("Config A preferred by humans (statistically significant)")
            elif win_rate_b > win_rate_a:
                score_b += 0.3
                reasons.append("Config B preferred by humans (statistically significant)")

        # Determine winner
        if abs(score_a - score_b) < 0.1:
            return "Neither", "Configs perform similarly across metrics. " + "; ".join(reasons)
        elif score_a > score_b:
            return "A", "Config A recommended. " + "; ".join(reasons)
        else:
            return "B", "Config B recommended. " + "; ".join(reasons)
```

---

## Implementation Plan

### Phase 1: Configuration Abstraction (2-3 hours)

**Files to create:**
- `models.py` - Add `AgentConfiguration`, `ComparisonRun`, `ComparisonJudgment`, `ComparisonReport`
- `configuration_registry.py` - Configuration management
- `configs/agent_configs.yaml` - Default configurations

**Acceptance:**
- ✅ Can define and register agent configurations
- ✅ Can load configs from YAML file
- ✅ Config registry has basic CRUD operations

### Phase 2: Comparative Runner (3-4 hours)

**Files to create:**
- `comparative_runner.py` - Run scenarios across configs
- Update `scenario_runner.py` - Support config override

**Acceptance:**
- ✅ Can run same scenario with different configs
- ✅ Results properly keyed by config_id
- ✅ ComparisonRun saved to disk
- ✅ Execution time tracked per config

### Phase 3: Comparative Evaluator CLI (4-5 hours)

**Files to create:**
- `evaluators/comparative_evaluator.py` - Interactive comparison
- `scripts/compare_configs.py` - Entry point script

**Acceptance:**
- ✅ Side-by-side presentation of responses
- ✅ Binary mode (A/B/Tie) works
- ✅ Rating mode (score each) works
- ✅ Resume capability works
- ✅ Progress saved after each judgment

### Phase 4: Statistical Analysis & Reporting (3-4 hours)

**Files to create:**
- `analysis/comparison_analyzer.py` - Statistical analysis
- `reporting/comparison_report.py` - Report generation

**Acceptance:**
- ✅ Automated metrics aggregated correctly
- ✅ Win rates calculated
- ✅ Statistical significance tested
- ✅ Recommendation logic works
- ✅ Reports generated in markdown/HTML

### Phase 5: Documentation & Demo (1-2 hours)

**Files to create:**
- `demos/demo_comparison.py` - End-to-end demo
- `docs/comparison_guide.md` - Usage guide
- Update README.md

**Acceptance:**
- ✅ Demo shows full workflow
- ✅ Documentation clear and complete

---

## Total Effort Estimate

**13-18 hours** (approximately 2-3 days of focused work)

This is more comprehensive than original Day 5 + Day 10 separately, but provides much higher value:
- ✅ Unified framework instead of fragmented tools
- ✅ Human evaluation is more effective (comparative)
- ✅ Supports ANY configuration comparison (not just models)
- ✅ Statistical rigor built-in
- ✅ Extensible for future needs

---

## Usage Examples

### Example 1: Compare Two Models

```bash
# Step 1: Run scenarios with both configs
python scripts/run_comparison.py \
  --configs prod-baseline reasoner \
  --scenarios scenarios/context_memory.py \
  --runs 5

# Output: comparison_abc123.json saved

# Step 2: Human evaluation
python scripts/compare_configs.py \
  --run comparison_abc123 \
  --config-a prod-baseline \
  --config-b reasoner \
  --mode binary

# Interactive CLI presents side-by-side, collects judgments

# Step 3: Generate report
python scripts/generate_report.py \
  --run comparison_abc123 \
  --output reports/baseline_vs_reasoner.html

# Report shows:
# - Win rate: prod-baseline 35%, reasoner 55%, tie 10%
# - Automated: reasoner has lower pass rate but higher quality
# - Recommendation: Reasoner (p=0.02, significant)
```

### Example 2: Compare Temperature Settings

```bash
# Define configs
python scripts/define_config.py \
  --config-id temp-0.3 \
  --model deepseek-chat \
  --temperature 0.3

python scripts/define_config.py \
  --config-id temp-0.7 \
  --model deepseek-chat \
  --temperature 0.7

# Run comparison
python scripts/run_comparison.py \
  --configs temp-0.3 temp-0.7 \
  --scenarios scenarios/dietary_restrictions.py \
  --runs 5

# Evaluate
python scripts/compare_configs.py \
  --run comparison_xyz789 \
  --config-a temp-0.3 \
  --config-b temp-0.7 \
  --mode rating

# Result: temp-0.3 more consistent (lower variance), but temp-0.7 more creative
```

### Example 3: A/B Test Prompt Changes

```bash
# Create configs with different prompt versions
python scripts/define_config.py \
  --config-id prompt-v1 \
  --system-prompt-version v1

python scripts/define_config.py \
  --config-id prompt-v2 \
  --system-prompt-version v2

# Run full test suite
python scripts/run_comparison.py \
  --configs prompt-v1 prompt-v2 \
  --scenarios scenarios/*.py \
  --runs 5

# Evaluate critically important scenarios with humans
python scripts/compare_configs.py \
  --run comparison_def456 \
  --config-a prompt-v1 \
  --config-b prompt-v2 \
  --scenarios-filter category=dietary_restrictions \
  --mode detailed

# Decision: v2 has 20% higher win rate on safety scenarios → deploy
```

---

## Success Criteria

### Functionality
- ✅ Can define and register agent configurations
- ✅ Can run scenarios across multiple configurations
- ✅ Results properly isolated by config
- ✅ Side-by-side human evaluation works
- ✅ Multiple evaluation modes supported (binary/rating/detailed)
- ✅ Resume capability works
- ✅ Statistical analysis correct
- ✅ Reports generated

### Usability
- ✅ Configuration YAML format is intuitive
- ✅ CLI comparison is fast (<2 min per scenario)
- ✅ Reports are clear and actionable
- ✅ Can run comparison end-to-end in <30 min

### Performance
- ✅ Comparison runs in reasonable time (<10 min for 10 scenarios)
- ✅ Supports parallel execution (future optimization)

### Documentation
- ✅ Usage guide with examples
- ✅ Demo script demonstrates full workflow
- ✅ README updated

---

## Future Enhancements

### Phase 2 Enhancements (Post-Milestone 2):

1. **Multi-way Comparison**
   - Compare 3+ configurations simultaneously
   - Ranking mode (1st, 2nd, 3rd)
   - ELO rating system

2. **Automated Preference Learning**
   - Train a model to predict human preferences
   - Reduce human evaluation burden
   - Active learning: only ask humans for uncertain cases

3. **Cost-Quality Tradeoffs**
   - Visualize cost vs quality curves
   - Find Pareto-optimal configurations
   - Budget-constrained recommendations

4. **CI/CD Integration**
   - Automated comparison runs on PR
   - Block deployment if regression detected
   - Historical trend tracking

5. **Parallel Execution**
   - Run configs in parallel for speed
   - Distributed execution support

---

## Open Questions

1. **How many human judgments needed?**
   - Proposal: 10-15 scenarios minimum for statistical power
   - Can supplement with automated metrics for other scenarios

2. **Inter-rater reliability?**
   - Should we have multiple humans rate same scenarios?
   - Or trust single human judgment per scenario?
   - Proposal: Start with single rater, add multi-rater later if needed

3. **What if configs have different failure modes?**
   - Config A: 95% pass rate, high quality
   - Config B: 80% pass rate, but failures are less severe
   - Proposal: Weight safety-critical scenarios higher

4. **How to handle ties?**
   - Include in analysis or exclude?
   - Proposal: Include, but also report "decisive" win rate (exclude ties)

---

## Conclusion

This revised design provides a **unified, extensible framework** for comparing any agent configuration, not just models. By combining automated metrics with side-by-side human evaluation, we get:

- **Better human judgments** (comparative evaluation is easier)
- **Broader applicability** (any config parameter)
- **Statistical rigor** (proper significance testing)
- **Actionable insights** (clear recommendations)

This replaces both Day 5 (Manual Review) and Day 10 (Model Comparison) with a more cohesive, powerful system.

**Estimated effort**: 13-18 hours (2-3 days)
**Value delivered**: High - enables data-driven decision making for any config change
