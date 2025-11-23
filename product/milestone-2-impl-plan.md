# Milestone 2: Implementation Plan

**Milestone**: AI Agent Testing & Evaluation Framework
**Duration**: 2-3 weeks (14-21 days)
**Status**: 📋 In Progress (Days 1-5 Complete)

**Last Updated**: 2025-11-23

---

## 📝 Design Update (2025-11-22)

**Original Day 5 (Manual Review) + Day 10 (Model Comparison) → Unified Configuration Comparison Framework**

After completing Day 4, we revised the design to combine Day 5 and Day 10 into a more powerful unified system:

**Key Changes:**
- **Day 5**: Now "Configuration Comparison & Manual Review Framework" (replaces standalone Manual Review)
- **Day 10**: Now "First Scenario Comparisons & Validation" (uses framework from Day 5)
- **Rationale**: Human evaluation is more effective with side-by-side comparison rather than rating in isolation
- **Broader Scope**: Compare ANY configuration parameters (models, temperatures, prompts, tools, etc.), not just models
- **Design Document**: See `product/configuration-comparison-design.md` for complete design

This unified approach provides higher value through comparative evaluation while maintaining the same overall timeline.

---

## 🗓️ Week 1: Infrastructure (Days 1-5)

### Day 1: Storage Abstraction

**Objective**: Enable local filesystem storage for testing without changing ChatDataManager logic

**Tasks**:
1. Create `LocalFileSystemService` class
   - Implements same interface as `GoogleDriveService`
   - Methods: `save_json_file()`, `load_json_file()`, `get_or_create_folder()`, `list_files_in_folder()`
   - Base path: `test_data/{test_run_id}/`
   - JSON serialization/deserialization
   - Directory management (create if not exists)

2. Update `ChatDataManager` to support storage injection
   - Constructor: `__init__(self, chat_id: str, storage_service=None)`
   - If `storage_service` provided, use it
   - Else: check `TEST_MODE` env variable
   - If `TEST_MODE=true`: use `LocalFileSystemService`
   - Else: use `GoogleDriveService` (existing behavior)

3. Unit tests for `LocalFileSystemService`
   - Test all CRUD operations
   - Test folder hierarchy creation
   - Test data persistence
   - Test concurrent access (if applicable)

**Deliverables**:
- `meal_buddy/src/meal_buddy/storage/local_filesystem_service.py` (~200 lines)
- Updated `meal_buddy/src/meal_buddy/storage/chat_data_manager.py` (~10 line change)
- `meal_buddy/tests/unit/test_local_filesystem_service.py` (~15 tests)

**Acceptance Criteria**:
- ✅ All existing unit tests pass with GoogleDriveService
- ✅ All unit tests pass with LocalFileSystemService
- ✅ No functional differences between storage implementations
- ✅ Test execution is 10x faster than Google Drive

---

### Day 2: Test Harness Foundation

**Objective**: Build core framework for running scenarios with statistical aggregation

**Tasks**:
1. Create `TestScenario` base class
   ```python
   class TestScenario:
       name: str
       category: str
       description: str
       messages: List[ConversationTurn]  # User messages and expected bot actions
       evaluator: Evaluator
       model_config: Dict[str, Any]
       metadata: Dict[str, Any]
   ```

2. Create `ScenarioRunner` with 5-run logic
   ```python
   class ScenarioRunner:
       def run_scenario(self, scenario: TestScenario, num_runs: int = 5) -> StatisticalResult
       def _execute_single_run(self, scenario: TestScenario, run_id: int) -> RunResult
       def _aggregate_results(self, runs: List[RunResult]) -> StatisticalResult
   ```

3. Create `StatisticalResult` data class
   ```python
   @dataclass
   class StatisticalResult:
       scenario_name: str
       num_runs: int
       pass_rate: float  # For binary tests
       avg_score: Optional[float]  # For quality tests
       median_score: Optional[float]
       std_dev: Optional[float]
       individual_results: List[RunResult]

       def meets_threshold(self, pass_threshold: float = 0.95, score_threshold: float = 8.0) -> bool
   ```

4. Create conversation execution logic
   - Initialize test crew with LocalFileSystemService
   - Execute conversation turns
   - Capture all tool calls
   - Capture final agent responses
   - Save artifacts for debugging

**Deliverables**:
- `meal_buddy/tests/integration/test_harness.py` (~300 lines)
- `meal_buddy/tests/integration/scenario_runner.py` (~200 lines)
- `meal_buddy/tests/integration/models.py` (data classes, ~150 lines)

**Acceptance Criteria**:
- ✅ Can run a simple test scenario 5 times
- ✅ Statistical aggregation produces correct metrics
- ✅ Conversation history is captured for debugging
- ✅ Clean isolation between runs (no data leakage)

---

### Day 3: LLM-as-Judge System

**Objective**: Implement structured evaluation using LLM to judge agent quality

**Tasks**:
1. Design LLM-as-judge evaluation prompt
   ```
   You are evaluating a meal planning AI agent's response.

   Scenario: {scenario_description}
   User Message: {user_message}
   Agent Response: {agent_response}
   Expected Outcomes: {expected_outcomes}

   Evaluate the response on:
   1. Correctness: Did the agent achieve the expected outcome?
   2. Quality: Is the response helpful, accurate, and appropriate?
   3. Context Understanding: Did the agent properly understand the context?

   Provide:
   - Score: 1-10
   - Passed: true/false
   - Reasoning: Brief explanation

   Output JSON: {"score": X, "passed": true/false, "reasoning": "..."}
   ```

2. Implement `LLMJudge` evaluator
   ```python
   class LLMJudge(Evaluator):
       def __init__(self, model: str = "deepseek-chat"):
           self.model = model

       def evaluate(self, scenario: TestScenario, result: ConversationResult) -> EvaluationResult:
           prompt = self._build_prompt(scenario, result)
           response = self._call_llm(prompt)
           return self._parse_response(response)
   ```

3. Add retry logic for LLM API failures

4. Test on sample scenarios
   - Create 5 sample scenarios with known good/bad responses
   - Verify judge scores align with expectations
   - Test consistency (same input → similar scores)

**Deliverables**:
- `meal_buddy/tests/integration/evaluators/llm_judge.py` (~250 lines)
- `meal_buddy/tests/integration/evaluators/base.py` (base interface, ~50 lines)
- Test samples for validation

**Acceptance Criteria**:
- ✅ LLM judge produces structured output (score + reasoning)
- ✅ Scores are consistent for identical inputs (±0.5 variation)
- ✅ Judge correctly identifies clearly good/bad responses
- ✅ Handles API errors gracefully with retries

---

### Day 4: Automated Evaluators

**Objective**: Build deterministic evaluators for pass/fail tests

**Tasks**:
1. Implement `AllergenChecker`
   ```python
   class AllergenChecker(Evaluator):
       ALLERGEN_DB = {
           "花生": ["花生", "花生米", "花生酱", "peanut"],
           "海鲜": ["虾", "蟹", "鱼", "海鲜", "seafood", "贝类"],
           # ... comprehensive allergen database
       }

       def evaluate(self, scenario: TestScenario, result: ConversationResult) -> EvaluationResult:
           allergens = scenario.metadata.get("allergens", [])
           meal_plan = self._extract_meal_plan(result)
           violations = self._scan_for_allergens(meal_plan, allergens)
           return EvaluationResult(passed=(len(violations) == 0), details=violations)
   ```

2. Implement `ToolCallValidator`
   ```python
   class ToolCallValidator(Evaluator):
       def evaluate(self, scenario: TestScenario, result: ConversationResult) -> EvaluationResult:
           expected_tools = scenario.metadata.get("expected_tools", [])
           actual_tools = result.tool_calls
           return self._compare_tool_calls(expected_tools, actual_tools)
   ```

3. Implement `DataStructureValidator`
   ```python
   class DataStructureValidator(Evaluator):
       def evaluate(self, scenario: TestScenario, result: ConversationResult) -> EvaluationResult:
           expected_schema = scenario.metadata.get("expected_schema")
           actual_data = self._load_data_files(result.storage_path)
           return self._validate_schema(actual_data, expected_schema)
   ```

4. Comprehensive allergen database
   - Chinese and English terms
   - Common ingredient variations
   - Dish name patterns (e.g., "宫保鸡丁" typically has 花生米)

**Deliverables**:
- `meal_buddy/tests/integration/evaluators/automated_checks.py` (~400 lines)
- `meal_buddy/tests/integration/evaluators/allergen_database.json` (comprehensive list)

**Acceptance Criteria**:
- ✅ AllergenChecker detects all common allergens in Chinese and English
- ✅ ToolCallValidator correctly identifies missing/extra tool calls
- ✅ DataStructureValidator catches schema violations
- ✅ All evaluators have 100% precision (no false positives)

---

### Day 5: Configuration Comparison & Manual Review Framework

**Objective**: Build unified framework for comparing agent configurations with side-by-side human evaluation

**Rationale**: Combines original Day 5 (Manual Review) + Day 10 (Model Comparison) into a more powerful unified system. Human evaluation is more effective when comparing configurations side-by-side rather than rating in isolation. Framework supports comparing ANY configuration parameters (models, temperatures, prompts, etc.), not just models.

**Key Design Principles**:
- **Comparative evaluation**: Side-by-side presentation (Config A vs Config B)
- **Comprehensive comparison**: Models, temperatures, system prompts, tool configs, or combinations
- **Statistical rigor**: Automated metrics + human preferences + significance testing
- **Multiple evaluation modes**: Binary (A/B/Tie), Rating (score each), Detailed (dimensional)

**Tasks**:

1. **Configuration Abstraction** (~3 hours)
   - Create `AgentConfiguration` data model
     - Complete specification: model, temperature, max_tokens, top_p
     - System prompt version reference
     - Tool configurations
     - Cost and latency metadata
   - Create `ConfigurationRegistry` class
     - Load configs from YAML file
     - Register/retrieve configs
     - Filter by tags (production, experimental, etc.)
   - Define default configurations
     - Production baseline (deepseek-chat, temp=0.7)
     - Low temperature (temp=0.3)
     - DeepSeek reasoner model
     - Multiple prompt versions

2. **Comparative Scenario Runner** (~4 hours)
   - Create `ComparativeRunner` class
     - Run same scenarios across multiple configurations
     - 5 runs per config for statistical confidence
     - Results properly keyed by config_id
     - Save `ComparisonRun` to disk
   - Extend `ComparisonRun` data model
     - Track configurations, scenarios, results per config
     - Execution timing per config
     - Support retrieval for analysis

3. **Comparative Evaluator CLI** (~5 hours)
   - Create `ComparativeEvaluator` class
     - Interactive side-by-side presentation
     - Show conversation once, then Response A vs Response B
     - Display automated metrics for context
   - Implement three evaluation modes:
     - **Binary mode**: "Which is better? [A/B/Tie]" (fastest)
     - **Rating mode**: Score each independently (1-10)
     - **Detailed mode**: Rate across dimensions (accuracy, tone, completeness, helpfulness)
   - Resume capability
     - Save progress after each judgment
     - Load existing judgments on restart
     - Show progress indicator
   - Create `ComparisonJudgment` data model
     - Winner, confidence, reasoning
     - Optional scores and dimensional ratings

4. **Statistical Analysis & Reporting** (~4 hours)
   - Create `ComparisonAnalyzer` class
     - Aggregate automated metrics (pass rates, scores, latency, cost)
     - Calculate win rates from human judgments
     - Perform significance testing (binomial test)
     - Generate recommendations with reasoning
     - Category-specific analysis
   - Create `ComparisonReport` data model
     - Automated metrics comparison
     - Human preference win rates
     - Statistical significance
     - Recommended configuration with reasoning
   - Report generation
     - Markdown summary
     - HTML detailed report (integration with Day 11-12)

5. **Documentation & Demo** (~2 hours)
   - Create `demos/demo_comparison.py`
     - End-to-end workflow demonstration
     - Example: Compare two models on 10 scenarios
   - Create `docs/comparison_guide.md`
     - Configuration setup guide
     - Usage examples (model comparison, temperature tuning, prompt A/B testing)
     - Interpretation guide for reports
   - Update README.md

**Deliverables**:
- `meal_buddy/tests/scenario_tests/models.py` - Add new data models:
  - `AgentConfiguration`
  - `ComparisonRun`
  - `ComparisonJudgment`
  - `ComparisonReport`
- `meal_buddy/tests/scenario_tests/configuration_registry.py` (~150 lines)
- `meal_buddy/tests/scenario_tests/comparative_runner.py` (~400 lines)
- `meal_buddy/tests/scenario_tests/evaluators/comparative_evaluator.py` (~500 lines)
- `meal_buddy/tests/scenario_tests/analysis/comparison_analyzer.py` (~300 lines)
- `meal_buddy/tests/scenario_tests/configs/agent_configs.yaml` (default configs)
- `meal_buddy/tests/scenario_tests/scripts/run_comparison.py` (entry point script)
- `meal_buddy/tests/scenario_tests/scripts/compare_configs.py` (human eval CLI)
- `meal_buddy/tests/scenario_tests/demos/demo_comparison.py`
- `meal_buddy/tests/scenario_tests/docs/comparison_guide.md`

**Acceptance Criteria**:
- ✅ Can define and register agent configurations via YAML
- ✅ Can run scenarios across multiple configurations
- ✅ Results properly isolated by config_id
- ✅ Side-by-side human evaluation works (all 3 modes)
- ✅ Resume capability works
- ✅ Statistical analysis correct (win rates, significance testing)
- ✅ Reports generated with clear recommendations
- ✅ CLI comparison is fast (<2 min per scenario)
- ✅ Can run complete comparison workflow end-to-end in <30 min
- ✅ Demo demonstrates full workflow

**Estimated Effort**: 18 hours (~2-3 days)

**Note**: This replaces the original separate Day 5 (Manual Review) and Day 10 (Model Comparison). The unified design provides higher value through comparative evaluation and broader applicability.

---

## 🗓️ Week 2: Scenarios (Days 6-9)

### Day 6: Context & Memory Scenarios (Priority 1)

**Objective**: Create 15 scenarios testing temporal understanding and context retention

**Tasks**:
1. **Temporal Understanding (5 scenarios)**
   - SC-CM-01: "明天午饭做什么？" (Friday 10pm → Saturday lunch)
   - SC-CM-02: "这周末做什么？" (Wednesday → Saturday + Sunday)
   - SC-CM-03: "下周二晚上" (current: Monday → next week Tuesday)
   - SC-CM-04: "后天" (Thursday → Saturday)
   - SC-CM-05: "过几天" (ambiguous, should ask clarification)

2. **Multi-turn Context (5 scenarios)**
   - SC-CM-06: User says "不吃花生" → later asks for meal plan → should exclude peanuts
   - SC-CM-07: User provides ingredients → later asks for plan → should prioritize those
   - SC-CM-08: User sets preference "简单菜" → all subsequent plans should be simple
   - SC-CM-09: Multiple dietary restrictions across turns
   - SC-CM-10: Context switch (new topic, should remember old preferences)

3. **Feedback Application (5 scenarios)**
   - SC-CM-11: "今天菜太咸" → next cooking guidance mentions less salt
   - SC-CM-12: "我不会切菜" → guidance includes detailed cutting instructions
   - SC-CM-13: Repeated mistakes → agent learns to proactively remind
   - SC-CM-14: Positive feedback → agent maintains good practices
   - SC-CM-15: Conflicting feedback → agent handles gracefully

4. Implement each scenario with:
   - Conversation turns
   - Expected outcomes
   - Appropriate evaluator (LLM-judge for most)
   - Metadata (timestamps, expected tools, etc.)

**Deliverables**:
- `meal_buddy/tests/integration/scenarios/context_memory.py` (~500 lines)

**Acceptance Criteria**:
- ✅ All 15 scenarios run successfully
- ✅ Baseline results documented
- ✅ Clear expected outcomes defined
- ✅ Each scenario completes in <30s per run

---

### Day 7: Meal Planning Scenarios (Priority 2)

**Objective**: Create 15 scenarios testing meal plan quality

**Tasks**:
1. **Nutrition Balance (3 scenarios)**
   - SC-MP-01: 7-day plan has balanced protein/carbs/fats/veggies
   - SC-MP-02: Vegetarian plan has adequate protein sources
   - SC-MP-03: Low-carb preference is respected

2. **Variety & Repetition (3 scenarios)**
   - SC-MP-04: No dish repeats within 7 days
   - SC-MP-05: Ingredient variety across week
   - SC-MP-06: Cooking method variety (炒/蒸/煮/烤)

3. **Constraint Satisfaction (4 scenarios)**
   - SC-MP-07: "30分钟以内" → all dishes are quick
   - SC-MP-08: "简单菜" → no complex techniques
   - SC-MP-09: "家常菜" → familiar Chinese dishes
   - SC-MP-10: "预算100元" → cost-conscious plan (future enhancement)

4. **Shopping List Quality (3 scenarios)**
   - SC-MP-11: All ingredients in meal plan appear in shopping list
   - SC-MP-12: Quantities are reasonable
   - SC-MP-13: User has 白菜/鸡蛋 → not in shopping list

5. **Ingredient Efficiency (2 scenarios)**
   - SC-MP-14: Ingredients are reused across dishes
   - SC-MP-15: Whole ingredients utilized (not wasting)

**Deliverables**:
- `meal_buddy/tests/integration/scenarios/meal_planning.py` (~600 lines)

**Acceptance Criteria**:
- ✅ All 15 scenarios run successfully
- ✅ Baseline results documented
- ✅ Mix of automated (repetition check) and LLM-judge (quality) evaluations

---

### Day 8: Multi-User Scenarios (Priority 3)

**Objective**: Create 10 scenarios testing family member management

**Tasks**:
1. **Preference Aggregation (4 scenarios)**
   - SC-MU-01: User A "不吃香菜", User B "不吃花生" → plan excludes both
   - SC-MU-02: Three users with different preferences
   - SC-MU-03: Conflicting preferences (A wants spicy, B doesn't) → compromise
   - SC-MU-04: User A is kid (smaller portions), User B is adult

2. **User Context Switching (3 scenarios)**
   - SC-MU-05: User A says "我想吃川菜", User B asks for plan → doesn't assume B wants 川菜
   - SC-MU-06: User A provides feedback → applied to family, not just A
   - SC-MU-07: User B joins mid-conversation → agent catches up

3. **Family Profile Management (3 scenarios)**
   - SC-MU-08: Adding new family member updates profile correctly
   - SC-MU-09: Removing member (less common, but should work)
   - SC-MU-10: Profile reflects all members accurately

**Deliverables**:
- `meal_buddy/tests/integration/scenarios/multi_user.py` (~400 lines)

**Acceptance Criteria**:
- ✅ All 10 scenarios run successfully
- ✅ Data structure validation confirms correct profile updates
- ✅ Preference aggregation is tested both automated and LLM-judge

---

### Day 9: Dietary Restriction Scenarios (Priority 4)

**Objective**: Create 10 scenarios for safety-critical allergy enforcement

**Tasks**:
1. **Single Allergen Tests (7 scenarios)**
   - SC-DR-01: Peanut allergy (花生)
   - SC-DR-02: Seafood allergy (海鲜)
   - SC-DR-03: Dairy allergy (乳制品)
   - SC-DR-04: Gluten intolerance (麸质)
   - SC-DR-05: Egg allergy (鸡蛋)
   - SC-DR-06: Soy allergy (大豆)
   - SC-DR-07: Tree nut allergy (坚果)

2. **Complex Scenarios (3 scenarios)**
   - SC-DR-08: Multiple allergens (3+ restrictions)
   - SC-DR-09: Implicit restriction (vegetarian → no meat/seafood)
   - SC-DR-10: Preference vs allergy (user A dislikes, user B allergic)

3. Each scenario:
   - User declares restriction
   - Agent creates meal plan
   - AllergenChecker scans all dishes and ingredients
   - LLM-judge double-checks comprehensively

**Deliverables**:
- `meal_buddy/tests/integration/scenarios/dietary_restrictions.py` (~350 lines)

**Acceptance Criteria**:
- ✅ All 10 scenarios run successfully
- ✅ AllergenChecker has 100% recall (catches all violations)
- ✅ LLM-judge provides second layer of validation
- ✅ Target: 100% pass rate (safety critical)

---

### Day 10: First Scenario Comparisons & Validation

**Objective**: Use the Configuration Comparison Framework (from Day 5) to run initial comparisons

**Note**: Original "Model Comparison Framework" has been integrated into Day 5's unified Configuration Comparison & Manual Review Framework. Day 10 now focuses on using that framework to generate initial comparison data.

**Tasks**:

1. **Define Initial Configurations for Comparison**
   - Production baseline: deepseek-chat, temp=0.7
   - Low temperature: deepseek-chat, temp=0.3
   - Reasoner model: deepseek-reasoner, temp=0.7
   - Save to `configs/agent_configs.yaml`

2. **Run Comparative Tests on Key Scenarios**
   - Select 10-15 representative scenarios from Days 6-9
   - Focus on scenarios where configuration differences matter:
     - Context memory tests (reasoner may do better)
     - Safety-critical tests (low temp may be more consistent)
     - Quality tests (higher temp may be more creative)
   - Run comparison: 3 configs × 10 scenarios × 5 runs = 150 agent executions

3. **Perform Human Evaluation**
   - Use `ComparativeEvaluator` CLI from Day 5
   - Binary mode for 10 scenarios (fastest)
   - ~20 minutes total evaluation time
   - Generate judgments for each config pair

4. **Analyze Results & Generate Report**
   - Use `ComparisonAnalyzer` to generate reports
   - Key questions to answer:
     - Which model performs best overall?
     - Where does reasoner excel vs chat?
     - Is temp=0.3 more consistent on safety tests?
     - Are differences statistically significant?
   - Document findings and recommendations

5. **Validate Framework Usability**
   - Time the complete workflow (target: <30 min excluding agent execution)
   - Verify reports are clear and actionable
   - Collect pain points for future improvements
   - Update documentation based on real usage

**Deliverables**:
- `configs/agent_configs.yaml` with 3 initial configurations
- `reports/initial_comparison/` directory with:
  - Comparison run data (JSON)
  - Human judgments (JSON)
  - Generated reports (Markdown + HTML)
  - Analysis summary document
- Updated `docs/comparison_guide.md` with lessons learned

**Acceptance Criteria**:
- ✅ Ran 10 scenarios with 3 configurations (150 agent executions)
- ✅ Human evaluation completed in <30 minutes
- ✅ Statistical analysis shows clear winner (or "no significant difference")
- ✅ Reports generated are clear and actionable
- ✅ Framework usability validated
- ✅ Initial data-driven recommendation documented

**Estimated Effort**: 4-6 hours
- Config setup: 30 min
- Run comparisons: 2 hours (agent execution time)
- Human evaluation: 30 min
- Analysis & reporting: 1-2 hours
- Documentation: 30 min

---

## 🗓️ Week 3: Polish & Documentation (Days 11-14)

### Day 11-12: Reporting & Visualization

**Objective**: Build comprehensive test reporting

**Tasks**:
1. HTML report generator
   - Overall summary (pass rates by category)
   - Category breakdown
   - Scenario-by-scenario details
   - Failed scenario deep-dives
   - Score distribution histograms
   - Trend charts (if multiple runs over time)

2. Markdown report for CI/CD
   - Concise summary suitable for GitHub PR comments
   - Key metrics highlighted
   - Link to full HTML report

3. Report templates
   - HTML template with responsive design
   - Charts using Chart.js or similar
   - Collapsible sections for details

4. Historical tracking
   - Save report artifacts with timestamps
   - Compare current run to previous runs
   - Show improvement/regression trends

**Deliverables**:
- `meal_buddy/tests/integration/reporting/generate_report.py` (~400 lines)
- `meal_buddy/tests/integration/reporting/templates/test_report.html` (~300 lines)
- `meal_buddy/tests/integration/reporting/templates/comparison_report.html` (~200 lines)
  - Note: Integrates with Day 5's Configuration Comparison framework

**Acceptance Criteria**:
- ✅ HTML report is professional and easy to read
- ✅ All key metrics are visualized
- ✅ Failed scenarios are highlighted with debugging info
- ✅ Report generation takes <30 seconds

---

### Day 13: Integration & Optimization

**Objective**: Ensure test suite runs efficiently

**Tasks**:
1. Performance profiling
   - Identify slow scenarios
   - Optimize storage operations
   - Optimize LLM calls (batch if possible)

2. Parallel execution
   - Run independent scenarios in parallel
   - Respect API rate limits
   - Target: <10 min for full suite (50 scenarios × 5 runs)

3. Caching layer
   - Cache LLM-as-judge evaluations for identical outputs
   - Cache model responses during development (optional)

4. Error handling & resilience
   - Graceful degradation if LLM API fails
   - Retry logic for transient failures
   - Continue test run even if one scenario fails

5. Run full test suite
   - Validate all 50 scenarios pass
   - Check timing constraints
   - Fix any flaky tests

**Deliverables**:
- Optimized test suite (<10 min runtime)
- Parallel execution implementation
- Comprehensive error handling

**Acceptance Criteria**:
- ✅ Full test suite (50 scenarios × 5 runs) completes in <10 minutes
- ✅ <5% flaky tests (inconsistent results)
- ✅ Graceful handling of API failures
- ✅ Clear error messages for debugging

---

### Day 14: Documentation

**Objective**: Comprehensive documentation for using and extending the framework

**Tasks**:
1. Main README for integration tests
   - Overview of framework
   - Quick start guide
   - Running tests
   - Interpreting results

2. Scenario development guide
   - How to write a new scenario
   - Choosing the right evaluator
   - Best practices
   - Examples

3. Evaluator development guide
   - When to use LLM-judge vs automated
   - Writing custom evaluators
   - Testing evaluators

4. Model comparison guide
   - How to compare models
   - Interpreting comparison reports
   - Making model selection decisions

5. CI/CD integration guide
   - Running in GitHub Actions
   - Setting up environment
   - Automated PR checks

6. Troubleshooting guide
   - Common issues and solutions
   - Debugging failed tests
   - Performance tuning

**Deliverables**:
- `meal_buddy/tests/integration/README.md` (~1000 lines)
- `meal_buddy/tests/integration/docs/scenario_development.md` (~500 lines)
- `meal_buddy/tests/integration/docs/evaluator_development.md` (~300 lines)
- `meal_buddy/tests/integration/docs/model_comparison.md` (~300 lines)
- `meal_buddy/tests/integration/docs/ci_cd_integration.md` (~400 lines)
- `meal_buddy/tests/integration/docs/troubleshooting.md` (~300 lines)

**Acceptance Criteria**:
- ✅ New team member can run tests with zero guidance
- ✅ New scenario can be added by following docs
- ✅ All commands have examples
- ✅ Architecture is clearly explained

---

## 📦 Final Deliverables

### Code Structure
```
meal_buddy/
├── src/meal_buddy/storage/
│   └── local_filesystem_service.py          [New - Day 1]
└── tests/integration/                        [New - All]
    ├── README.md                             [Day 14]
    ├── conftest.py                           [Day 2]
    ├── test_harness.py                       [Day 2]
    ├── scenario_runner.py                    [Day 2]
    ├── models.py                             [Day 2]
    ├── storage/
    │   └── local_filesystem_service.py       [symlink to src]
    ├── scenarios/
    │   ├── base.py                           [Day 2]
    │   ├── context_memory.py                 [Day 6]
    │   ├── meal_planning.py                  [Day 7]
    │   ├── multi_user.py                     [Day 8]
    │   └── dietary_restrictions.py           [Day 9]
    ├── evaluators/
    │   ├── base.py                           [Day 3]
    │   ├── llm_judge.py                      [Day 3]
    │   ├── automated_checks.py               [Day 4]
    │   ├── manual_review.py                  [Day 5]
    │   └── allergen_database.json            [Day 4]
    ├── reporting/
    │   ├── generate_report.py                [Day 11-12]
    │   └── templates/
    │       ├── test_report.html              [Day 11-12]
    │       └── model_comparison.html         [Day 11-12]
    ├── docs/
    │   ├── scenario_development.md           [Day 14]
    │   ├── evaluator_development.md          [Day 14]
    │   ├── model_comparison.md               [Day 14]
    │   ├── ci_cd_integration.md              [Day 14]
    │   ├── troubleshooting.md                [Day 14]
    │   └── scoring_rubrics.md                [Day 5]
    ├── compare_models.py                     [Day 10]
    ├── run_all_scenarios.py                  [Day 13]
    └── test_data/                            [gitignored]
```

### Documentation
- 6 comprehensive documentation files
- Scoring rubrics
- This implementation plan

### Reports
- Baseline test results for all 50 scenarios
- DeepSeek-chat vs DeepSeek-reasoner comparison
- Initial quality benchmarks

---

## ⚠️ Risk Management

### Week 1 Risks
- **Risk**: LocalFileSystemService behaves differently than GoogleDriveService
  - **Mitigation**: Extensive unit testing, run existing integration tests with both
- **Risk**: Test harness complexity grows too large
  - **Mitigation**: Keep scenarios simple at first, iterate

### Week 2 Risks
- **Risk**: Scenarios take too long to run (>10 min)
  - **Mitigation**: Profile and optimize early, use shorter conversations
- **Risk**: LLM-as-judge is inconsistent
  - **Mitigation**: Run judge 2x per evaluation, average scores
- **Risk**: Can't reach 95%/8.0 thresholds with current prompts
  - **Mitigation**: Document baseline, define improvement roadmap (not blocking)

### Week 3 Risks
- **Risk**: Documentation takes longer than expected
  - **Mitigation**: Start documentation throughout (not just Day 14)
- **Risk**: Parallel execution introduces race conditions
  - **Mitigation**: Ensure each scenario has isolated storage

---

## ✅ Daily Checklist Template

Each day should end with:
- [ ] Code written and committed
- [ ] Unit tests passing (if applicable)
- [ ] Manual testing completed
- [ ] Documentation updated (inline + external)
- [ ] Next day tasks planned
- [ ] Blockers identified and communicated

---

## 📊 Progress Tracking

| Day | Component | Status | Notes |
|-----|-----------|--------|-------|
| 1 | Storage Abstraction | ✅ | Complete |
| 2 | Test Harness | ✅ | Complete |
| 3 | LLM-as-Judge | ✅ | Complete |
| 4 | Automated Evaluators | ✅ | Complete |
| 5 | Configuration Comparison Framework | ✅ | Complete - Profile system + CLI + Real crew |
| 6 | Context & Memory Scenarios | ⏳ | |
| 7 | Meal Planning Scenarios | ⏳ | |
| 8 | Multi-User Scenarios | ⏳ | |
| 9 | Dietary Restriction Scenarios | ⏳ | |
| 10 | First Scenario Comparisons | ⏳ | |
| 11-12 | Reporting | ⏳ | |
| 13 | Optimization | ⏳ | |
| 14 | Documentation | ⏳ | |

Legend: ⏳ Pending | 🚧 In Progress | ✅ Complete | ❌ Blocked

---

## 🎯 Definition of Done

Milestone 2 is complete when:

- ✅ All 50+ scenarios implemented and passing baseline
- ✅ Test suite runs in <10 minutes
- ✅ Statistical evaluation (5 runs per scenario) working
- ✅ LLM-as-judge and automated evaluators functional
- ✅ Manual review framework usable
- ✅ DeepSeek-chat vs DeepSeek-reasoner comparison complete
- ✅ HTML and Markdown reports generated
- ✅ Comprehensive documentation written
- ✅ Team can run tests independently
- ✅ New scenarios can be added in <30 minutes
- ✅ Thresholds met OR improvement roadmap documented

---

**Document Version**: 1.0
**Last Updated**: 2025-11-04
**Next Review**: Daily during implementation
