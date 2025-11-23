# Configuration Comparison Framework - Usage Guide

**Status**: Complete
**Last Updated**: 2025-11-23
**Milestone**: 2 Day 5

---

## Overview

The Configuration Comparison Framework enables systematic comparison of different LLM configurations (models, temperatures, prompts, etc.) through a combination of automated metrics and blind human evaluation.

**Use Cases**:
- Compare different LLM models (DeepSeek vs GPT-4)
- Test different temperature settings (0.3 vs 0.7 vs 1.0)
- Evaluate different system prompts (v1 vs v2 vs v3)
- Validate configuration changes before production deployment
- A/B test different agent configurations

---

## Quick Start

### Complete Workflow (4 Steps)

```python
from configuration_registry import ConfigurationRegistry, AgentConfiguration
from comparative_runner import ComparativeRunner
from comparative_evaluator import ComparativeEvaluator
from comparison_analyzer import ComparisonAnalyzer

# Step 1: Register configurations
registry = ConfigurationRegistry(config_file=None)

config_a = AgentConfiguration(
    config_id="deepseek-standard",
    name="Standard DeepSeek",
    model="deepseek-chat",
    temperature=0.7,
    description="Standard configuration"
)
registry.register(config_a)

config_b = AgentConfiguration(
    config_id="deepseek-creative",
    name="Creative DeepSeek",
    model="deepseek-chat",
    temperature=1.0,
    description="Higher temperature for creativity"
)
registry.register(config_b)

# Step 2: Run scenarios with both configurations
runner = ComparativeRunner(
    storage_path="./comparison_runs",
    scenario_loader=load_scenario,
    runner_function=run_scenario_with_config
)

comparison_run = runner.run_comparison(
    config_a_id="deepseek-standard",
    config_b_id="deepseek-creative",
    scenario_ids=["onboarding_01", "recipe_planning_01", "cooking_guidance_01"]
)

# Step 3: Conduct blind human evaluation
evaluator = ComparativeEvaluator(
    storage_path="./evaluations",
    comparative_runner=runner
)

session_id = evaluator.start_blind_evaluation(
    comparison_run_id=comparison_run.run_id,
    judge_id="your-name"
)

# Interactive CLI prompts you to judge each scenario
# Configurations are shown as "A" and "B" (anonymized)

# Step 4: Analyze results and get recommendations
analyzer = ComparisonAnalyzer(
    comparative_evaluator=evaluator,
    comparative_runner=runner
)

report = analyzer.analyze_evaluation(
    session_id=session_id,
    significance_level=0.05
)

# Print summary
print(analyzer.generate_summary_text(report))

# Save report
analyzer.save_report(report, "comparison_report.json")
```

---

## Detailed Component Guide

### 1. Configuration Registry

**Purpose**: Register and manage LLM configurations for comparison.

#### Registering a Configuration

```python
from configuration_registry import ConfigurationRegistry, AgentConfiguration

registry = ConfigurationRegistry(config_file=None)

# Create configuration
config = AgentConfiguration(
    config_id="my-config-001",
    name="Baseline Config",
    model="deepseek-chat",
    temperature=0.7,
    max_tokens=4000,
    top_p=1.0,
    description="Baseline configuration for MealBuddy"
)

# Register
registry.register(config)
```

#### Loading and Listing Configurations

```python
# Get specific configuration
config = registry.get("my-config-001")

# List all configurations
all_configs = registry.list_configs()
for config in all_configs:
    print(f"{config.config_id}: {config.description}")

# Delete configuration (Note: ConfigurationRegistry doesn't have delete method currently)
```

#### Configuration ID Naming Convention

Use descriptive IDs that capture key parameters:
- `deepseek-chat-0.7-v1` - Model, temperature, prompt version
- `gpt4-standard` - Model identifier
- `deepseek-creative-1.0` - Model, purpose, temperature

---

### 2. Comparative Runner

**Purpose**: Run identical scenarios with different configurations and collect results.

#### Basic Setup

```python
from comparative_runner import ComparativeRunner

def load_scenario(scenario_id: str) -> TestScenario:
    """Load scenario from storage or database."""
    # Your scenario loading logic
    return TestScenario(...)

def run_scenario_with_config(scenario: TestScenario, config_id: str) -> ConversationResult:
    """Execute scenario with given configuration."""
    # Your scenario execution logic
    # Load config, initialize agent, run conversation
    return ConversationResult(...)

runner = ComparativeRunner(
    storage_path="./comparison_runs",
    scenario_loader=load_scenario,
    runner_function=run_scenario_with_config
)
```

#### Running a Comparison

```python
# Run comparison between two configurations
comparison_run = runner.run_comparison(
    config_a_id="deepseek-standard",
    config_b_id="deepseek-creative",
    scenario_ids=["onboarding_01", "recipe_planning_01", "cooking_guidance_01"]
)

print(f"Comparison Run ID: {comparison_run.run_id}")
print(f"Scenarios: {len(comparison_run.scenario_ids)}")
```

#### Loading Previous Runs

```python
# Load a previous comparison run
comparison_run = runner.load_comparison_run("run-2025-11-23-123456")

# Access results
config_a_id = comparison_run.config_a_id
config_b_id = comparison_run.config_b_id
results_a = comparison_run.results[config_a_id]
results_b = comparison_run.results[config_b_id]
```

---

### 3. Comparative Evaluator

**Purpose**: Conduct blind human evaluation to avoid bias.

#### Why Blind Evaluation?

Blind evaluation anonymizes configuration labels (shows as "A" and "B" instead of actual config IDs) to prevent human bias based on configuration names or prior expectations.

#### Starting an Evaluation Session

```python
from comparative_evaluator import ComparativeEvaluator

evaluator = ComparativeEvaluator(
    storage_path="./evaluations",
    comparative_runner=runner
)

# Start blind evaluation
session_id = evaluator.start_blind_evaluation(
    comparison_run_id="run-2025-11-23-123456",
    judge_id="reviewer-john"
)

print(f"Session ID: {session_id}")
```

#### Interactive Evaluation (CLI)

The evaluator provides an interactive CLI for judging scenarios:

```
============================================================
Scenario 1/3: onboarding_01
============================================================

User Message: "我们家两个人，不吃辣"

Response A:
明白了！你们家两位成员，都不能吃辣的食物。...

Response B:
好的，记住了你们的偏好。我会确保避免辛辣调料。...

------------------------------------------------------------
Which response is better?
  1. Response A is better
  2. Response B is better
  3. Tie (both equally good)
  4. Skip this scenario

Your choice [1-4]: 1

How confident are you?
  1. High - Clear winner
  2. Medium - Slight preference
  3. Low - Very close call

Confidence [1-3]: 1

Why did you choose this response? (optional):
> Response A is more comprehensive and acknowledges both members.

✅ Judgment recorded for scenario onboarding_01
```

#### Programmatic Evaluation

For automated or batch evaluation:

```python
# Record judgment programmatically
evaluator.record_judgment(
    session_id=session_id,
    scenario_id="onboarding_01",
    winner="A",  # "A", "B", or "Tie"
    confidence="high",  # "high", "medium", or "low"
    reasoning="Response A is more comprehensive"
)

# Complete evaluation
evaluator.complete_evaluation(session_id)
```

#### Resuming Interrupted Evaluations

```python
# Resume a previous session
remaining = evaluator.get_remaining_scenarios(session_id)
print(f"Remaining scenarios: {len(remaining)}")

# Continue evaluation from where you left off
# The CLI will automatically skip completed scenarios
```

#### Retrieving Judgments

```python
# Get all judgments for a session
judgments = evaluator.get_judgments(session_id)

for judgment in judgments:
    print(f"Scenario: {judgment.scenario_id}")
    print(f"Winner: {judgment.winner}")
    print(f"Confidence: {judgment.confidence}")
    print(f"Reasoning: {judgment.reasoning}")
```

---

### 4. Comparison Analyzer

**Purpose**: Perform statistical analysis and generate recommendations.

#### Analyzing an Evaluation

```python
from comparison_analyzer import ComparisonAnalyzer

analyzer = ComparisonAnalyzer(
    comparative_evaluator=evaluator,
    comparative_runner=runner
)

# Analyze completed evaluation
report = analyzer.analyze_evaluation(
    session_id=session_id,
    significance_level=0.05  # Alpha for significance testing
)
```

#### Understanding the Report

The `ComparisonReport` contains:

```python
# Win rates
print(f"Config A Win Rate: {report.win_rate_a:.1f}%")
print(f"Config B Win Rate: {report.win_rate_b:.1f}%")
print(f"Tie Rate: {report.tie_rate:.1f}%")

# Statistical significance
if report.statistically_significant:
    print(f"Result is statistically significant (p={report.p_value:.4f})")
else:
    print(f"No significant difference (p={report.p_value:.4f})")

# Recommendation
print(f"Recommended Config: {report.recommended_config}")
print(f"Reasoning: {report.recommendation_reasoning}")

# Category analysis
for category, stats in report.category_analysis.items():
    print(f"\n{category}:")
    print(f"  A wins: {stats['wins_a']}")
    print(f"  B wins: {stats['wins_b']}")
    print(f"  Ties: {stats['ties']}")
```

#### Generating Reports

```python
# Human-readable text summary
summary = analyzer.generate_summary_text(report)
print(summary)

# Save JSON report
analyzer.save_report(report, "comparison_report.json")

# Save text summary
with open("comparison_summary.txt", "w") as f:
    f.write(summary)
```

#### Statistical Testing Details

The analyzer uses a **two-tailed binomial test** with null hypothesis H₀: P(A wins) = 0.5

- **Small samples (n < 30)**: Exact binomial test
- **Large samples (n ≥ 30)**: Normal approximation with continuity correction
- **Significance level**: Default α = 0.05 (configurable)

**Recommendation Logic**:
- If p < α: Recommend the winning configuration
- If p ≥ α: Recommend "Neither" (no significant difference)

---

## Best Practices

### 1. Sample Size Recommendations

**Minimum Scenarios for Statistical Power**:

| Win Margin | Minimum Scenarios | Example Win-Loss |
|------------|-------------------|------------------|
| Extreme    | 10                | 9-1 or 10-0      |
| Strong     | 20                | 16-4 or better   |
| Moderate   | 50                | 35-15 or better  |
| Small      | 100               | 65-35 or better  |

**Recommendations**:
- **Quick validation**: 10-20 scenarios (detect only large differences)
- **Standard evaluation**: 30-50 scenarios (detect moderate differences)
- **Rigorous evaluation**: 100+ scenarios (detect small differences)

### 2. Scenario Selection

**Ensure scenarios are**:
- **Representative**: Cover all key use cases (onboarding, planning, cooking, feedback)
- **Diverse**: Include easy, medium, and hard cases
- **Realistic**: Based on actual user interactions
- **Balanced**: Equal distribution across categories

**Example balanced set (30 scenarios)**:
- Onboarding: 8 scenarios
- Recipe Planning: 8 scenarios
- Cooking Guidance: 8 scenarios
- Feedback & Learning: 6 scenarios

### 3. Blind Evaluation Tips

**For judges**:
- Evaluate in a quiet environment without distractions
- Take breaks between batches of 5-10 scenarios
- Be consistent in your evaluation criteria
- If truly uncertain, mark as "Tie" rather than guessing
- Write brief reasoning to help analyze patterns later

**For setup**:
- Randomize scenario order to avoid order effects
- Use multiple judges when possible (improves reliability)
- Define clear evaluation criteria beforehand:
  - Accuracy: Does it answer correctly?
  - Completeness: Does it cover all aspects?
  - Clarity: Is it easy to understand?
  - Tone: Is it appropriate for the context?

### 4. Configuration Comparison Strategy

**When to use which comparison**:

| Goal | Configurations to Compare |
|------|---------------------------|
| Model selection | deepseek-chat vs deepseek-reasoner vs gpt-4 |
| Temperature tuning | temp=0.3 vs 0.7 vs 1.0 |
| Prompt optimization | prompt_v1 vs prompt_v2 vs prompt_v3 |
| Comprehensive A/B | All parameters combined |

**Progressive approach** (recommended):
1. **Start broad**: Compare different models with default settings
2. **Narrow down**: Select best model, then tune temperature
3. **Optimize prompts**: With selected model+temp, test prompt variations
4. **Final validation**: Best config vs current production config

### 5. Interpreting Results

**Statistically Significant Winner (p < 0.05)**:
- ✅ Recommend adopting the winning configuration
- Document win margin and key scenarios where it excelled
- Consider category-specific analysis for targeted improvements

**No Significant Difference (p ≥ 0.05)**:
- 🤔 Consider secondary factors:
  - Cost: Is one configuration cheaper?
  - Latency: Is one faster?
  - Stability: Is one more consistent?
- If equivalent, prefer simpler/cheaper option
- May need more scenarios to detect smaller differences

**High Tie Rate (>30%)**:
- Both configurations perform similarly
- Consider if evaluation criteria are too lenient
- May indicate scenarios are too easy (both pass easily)

### 6. When to Avoid Blind Evaluation

Blind evaluation is not always necessary:

**Skip blind evaluation when**:
- Automated metrics clearly show one config is better (90%+ pass rate difference)
- Testing safety-critical features (allergen checking) where pass/fail is objective
- Comparing obviously different models (e.g., GPT-4 vs GPT-2)

**Use blind evaluation when**:
- Comparing similar configurations (small temperature changes)
- Evaluating subjective qualities (tone, creativity, helpfulness)
- Results from automated metrics are close or inconclusive
- Configuration labels might bias human judgment

---

## Common Workflows

### Workflow 1: Quick Temperature Comparison

```python
# Register configurations
configs = [
    AgentConfiguration("deepseek-0.3", "DeepSeek 0.3", "deepseek-chat", temperature=0.3, description="Low temp"),
    AgentConfiguration("deepseek-0.7", "DeepSeek 0.7", "deepseek-chat", temperature=0.7, description="Medium temp"),
    AgentConfiguration("deepseek-1.0", "DeepSeek 1.0", "deepseek-chat", temperature=1.0, description="High temp"),
]

for config in configs:
    registry.register(config)

# Run pairwise comparisons
pairs = [
    ("deepseek-0.3", "deepseek-0.7"),
    ("deepseek-0.7", "deepseek-1.0"),
    ("deepseek-0.3", "deepseek-1.0"),
]

for config_a, config_b in pairs:
    # Run comparison
    run = runner.run_comparison(config_a, config_b, scenario_ids)

    # Evaluate
    session = evaluator.start_blind_evaluation(run.run_id, "judge-1")

    # Analyze
    report = analyzer.analyze_evaluation(session)

    # Save results
    analyzer.save_report(report, f"temp_comparison_{config_a}_vs_{config_b}.json")
```

### Workflow 2: Production Validation Before Deployment

```python
# Current production config
prod_config = AgentConfiguration(
    config_id="production-current",
    name="Production Current",
    model="deepseek-chat",
    temperature=0.7,
    description="Current production configuration"
)

# Proposed new config
candidate_config = AgentConfiguration(
    config_id="production-candidate",
    name="Production Candidate",
    model="deepseek-reasoner",
    temperature=0.5,
    description="Proposed new configuration"
)

registry.register(prod_config)
registry.register(candidate_config)

# Run with 50+ scenarios for rigorous evaluation
comparison = runner.run_comparison(
    config_a_id="production-current",
    config_b_id="production-candidate",
    scenario_ids=production_test_scenarios  # 50+ scenarios
)

# Blind evaluation by 2 judges
judges = ["judge-alice", "judge-bob"]
reports = []

for judge in judges:
    session = evaluator.start_blind_evaluation(comparison.run_id, judge)
    report = analyzer.analyze_evaluation(session)
    reports.append(report)

# Aggregate results
for i, report in enumerate(reports):
    print(f"\nJudge {judges[i]} Results:")
    print(f"  Winner: {report.recommended_config}")
    print(f"  P-value: {report.p_value:.4f}")
    print(f"  Win rates: A={report.win_rate_a:.1f}%, B={report.win_rate_b:.1f}%")

# Decision rule: Adopt candidate only if both judges agree AND statistically significant
if all(r.recommended_config == "production-candidate" for r in reports):
    print("\n✅ Deploy candidate configuration")
else:
    print("\n❌ Keep current production configuration")
```

### Workflow 3: Multi-Configuration Tournament

```python
# Register all candidate configurations
candidates = [
    AgentConfiguration("config-a", "Config A", "deepseek-chat", temperature=0.7, description="DeepSeek Chat"),
    AgentConfiguration("config-b", "Config B", "deepseek-reasoner", temperature=0.5, description="DeepSeek Reasoner"),
    AgentConfiguration("config-c", "Config C", "gpt-4", temperature=0.7, description="GPT-4"),
]

for config in candidates:
    registry.register(config)

# Round-robin comparison (all pairs)
from itertools import combinations

results = {}
for config_a, config_b in combinations([c.config_id for c in candidates], 2):
    run = runner.run_comparison(config_a, config_b, scenario_ids)
    session = evaluator.start_blind_evaluation(run.run_id, "judge")
    report = analyzer.analyze_evaluation(session)

    # Track wins
    winner = report.recommended_config
    if winner != "Neither":
        results[winner] = results.get(winner, 0) + 1

# Determine overall winner
overall_winner = max(results, key=results.get)
print(f"\n🏆 Tournament Winner: {overall_winner}")
print(f"Wins: {results[overall_winner]}/{len(list(combinations(candidates, 2)))}")
```

---

## Troubleshooting

### Issue: All results are ties

**Possible causes**:
- Scenarios are too easy (both configs perform well)
- Evaluation criteria are too lenient
- Configs are genuinely similar

**Solutions**:
- Include more challenging scenarios
- Define stricter evaluation criteria
- Use category-specific analysis to find differences

### Issue: Results not statistically significant

**Possible causes**:
- Sample size too small
- Configurations perform similarly
- High variance in results

**Solutions**:
- Increase number of scenarios (aim for 50+)
- Try more distinct configurations
- Check for consistency in evaluation

### Issue: High variance in judgments

**Possible causes**:
- Unclear evaluation criteria
- Judge fatigue
- Scenarios are ambiguous

**Solutions**:
- Define clear rubrics before evaluation
- Take breaks between batches
- Review and improve scenario quality

---

## Command-Line Reference

### Running the Demo

```bash
# Run complete Day 5 demo
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/demos/demo_day5.py
```

### Running Tests

```bash
# All Day 5 tests
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/unit_tests/test_configuration_registry.py
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/unit_tests/test_comparative_runner.py
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/unit_tests/test_comparative_evaluator.py
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/unit_tests/test_comparison_analyzer.py
```

---

## Next Steps

After mastering the Configuration Comparison Framework:

1. **Create Production Scenarios** (Milestone 2 Days 6-9)
   - Develop 50+ realistic test scenarios
   - Cover all MealBuddy use cases
   - Include edge cases and error conditions

2. **Run Baseline Evaluation** (Milestone 2 Day 10)
   - Evaluate current production configuration
   - Establish performance benchmarks
   - Identify areas for improvement

3. **Continuous Improvement** (Ongoing)
   - Regularly compare new configurations
   - A/B test prompt changes
   - Monitor configuration performance over time

---

## Additional Resources

- **Design Document**: `product/configuration-comparison-design.md`
- **Implementation Plan**: `product/milestone-2-impl-plan.md`
- **Demo Script**: `meal_buddy/tests/scenario_tests/demos/demo_day5.py`
- **Unit Tests**: `meal_buddy/tests/scenario_tests/unit_tests/test_*.py`

---

**Questions or Issues?**

Refer to the implementation code or run the demo for practical examples.
