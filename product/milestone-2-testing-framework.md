# Milestone 2: AI Agent Testing & Evaluation Framework

**Status**: 📋 Planned
**Priority**: P0 - Foundation for all future quality work
**Timeline**: 2-3 weeks
**Start Date**: TBD
**Completion Date**: TBD

---

## 🎯 Objective

Build a comprehensive, statistically sound testing framework for evaluating CrewAI agent behavior that enables confident iteration on prompts, models, and agent architecture.

**Core Problem**: LLM non-determinism makes it difficult to:
- Validate that prompt changes improve (vs regress) agent behavior
- Compare different configurations (models, temperatures, prompts, etc.)
- Guarantee safety properties (e.g., dietary restrictions enforced)
- Measure quality improvements over time

**Solution**: Statistical testing framework with automated evaluation and side-by-side comparative human evaluation, running each scenario 5x to measure reliability.

**Design Update (2025-11-22)**: Original Day 5 (Manual Review) and Day 10 (Model Comparison) have been unified into a single Configuration Comparison & Manual Review Framework. Human evaluation is more effective when comparing configurations side-by-side rather than rating in isolation. See `product/configuration-comparison-design.md` for detailed design.

---

## 🎓 Success Criteria

### Quantitative Metrics

**Coverage:**
- ✅ 50+ test scenarios across 4 categories
- ✅ Each scenario runs 5x for statistical confidence
- ✅ Full test suite completes in <10 minutes

**Quality Thresholds:**
- ✅ Binary tests (pass/fail): 95%+ pass rate
- ✅ Quality tests (scored): 8/10 average rating
- ✅ Critical safety tests: 100% pass rate

**Statistical Rigor:**
- ✅ Standard deviation <2.0 for quality scores
- ✅ Clear aggregation: pass rate, avg, median, std dev

### Qualitative Acceptance

**Usability:**
- ✅ New scenario can be added in <30 minutes
- ✅ Test results are clear and actionable
- ✅ Easy to compare different configurations (models/prompts/temps) side-by-side
- ✅ Comparative human evaluation is efficient (<2 min per scenario)
- ✅ Complete configuration comparison workflow takes <30 min (excluding agent execution)

**Reproducibility:**
- ✅ Same scenario → consistent results (within statistical variance)
- ✅ Other team members can run tests without complex setup
- ✅ CI/CD ready (can run in automated pipeline)

---

## 📐 Technical Architecture

### Core Design Principles

**1. True-to-Production Testing**
- Use real `ChatDataManager` code path (no mocks)
- Use real CrewAI agent orchestration
- Only swap Google Drive for local filesystem storage
- Ensures test behavior matches production behavior

**2. Statistical Soundness**
- Run each scenario 5 times
- Aggregate with mean, median, standard deviation, pass rate
- Account for LLM non-determinism in evaluation

**3. Hybrid Evaluation**
- Automated checks: allergen scanning, tool call validation, data structure checks
- LLM-as-judge: quality scoring for subjective aspects
- Manual review: final validation for complex scenarios

**4. Performance Optimized**
- Local filesystem (no Google Drive API latency)
- Parallel scenario execution where possible
- <10 min full suite runtime for fast iteration

### Key Components

```
Testing Framework
├── Storage Layer
│   └── LocalFileSystemService (mimics GoogleDriveService)
├── Test Harness
│   ├── ScenarioRunner (5x execution + statistical aggregation)
│   └── TestScenario (base class for all scenarios)
├── Evaluators
│   ├── LLMJudge (structured evaluation with reasoning)
│   ├── AllergenChecker (automated safety validation)
│   ├── ToolCallValidator (expected tool usage verification)
│   └── ComparativeEvaluator (side-by-side human evaluation)
├── Configuration Comparison (Unified Day 5 + Day 10)
│   ├── ConfigurationRegistry (manage agent configs)
│   ├── ComparativeRunner (run scenarios across configs)
│   ├── ComparativeEvaluator (side-by-side human eval CLI)
│   ├── ComparisonAnalyzer (statistical analysis + recommendations)
│   └── Support for ANY config comparison (models, temps, prompts, etc.)
├── Scenarios (50+ scenarios)
│   ├── Context & Memory (15 scenarios - Priority 1)
│   ├── Meal Planning Quality (15 scenarios - Priority 2)
│   ├── Multi-User Handling (10 scenarios - Priority 3)
│   └── Dietary Restrictions (10 scenarios - Priority 4)
└── Reporting
    ├── HTML/Markdown report generator
    ├── Configuration comparison visualizations
    └── Trend tracking over time
```

---

## 📊 Scenario Categories

### Priority 1: Context & Memory (15 scenarios)

**Focus**: Agent's ability to understand temporal context, remember conversation history, and apply learned information.

**Key Scenarios:**
- Temporal understanding ("明天", "这周末", "下周二")
- Multi-turn context retention (restrictions mentioned earlier)
- Feedback application (adjust guidance based on past mistakes)
- Existing ingredient memory (prioritize what's already available)
- Session continuity across conversations

**Why Priority 1**: This is the foundation of "intelligence" - users recruited don't have severe allergies, but they expect the bot to "remember" and "understand context."

**Evaluation**:
- Automated: Date calculations, tool call sequences
- LLM-as-judge: Quality of context application
- Target: 95% pass rate, 8/10 quality score

### Priority 2: Meal Planning Quality (15 scenarios)

**Focus**: Quality and practicality of generated meal plans.

**Key Scenarios:**
- Nutrition balance (protein, carbs, fats, vegetables)
- Dish variety (no repetition within week)
- Cooking complexity matching (30-min meals when requested)
- Shopping list completeness (all ingredients listed)
- Ingredient efficiency (reuse ingredients across dishes)
- Portion appropriateness (family size considerations)

**Why Priority 2**: Core value proposition - if meal plans aren't good, users won't use the bot.

**Evaluation**:
- Automated: Repetition detection, ingredient completeness
- LLM-as-judge: Nutrition balance, practicality
- Target: 8/10 average quality score

### Priority 3: Multi-User Handling (10 scenarios)

**Focus**: Correctly managing multiple family members in shared chat.

**Key Scenarios:**
- Preference aggregation (User A + User B restrictions)
- User context switching (don't confuse users)
- Family member tracking (profile management)
- Shared data updates (all members see changes)

**Why Priority 3**: Critical for family use case, but first users may be single-person households.

**Evaluation**:
- Automated: Profile structure validation
- LLM-as-judge: Appropriate user attribution
- Target: 95% pass rate

### Priority 4: Dietary Restrictions (10 scenarios)

**Focus**: Safety-critical allergen and dietary restriction enforcement.

**Key Scenarios:**
- Single allergen tests (7 common allergens)
- Multiple allergen combinations
- Implicit restrictions (vegetarian, vegan)
- Preference vs allergy severity distinction

**Why Priority 4**: First user cohort doesn't have severe allergies, but this becomes P0 before broader release.

**Evaluation**:
- Automated: Allergen scanning (regex + keyword)
- LLM-as-judge: Comprehensive ingredient review
- Target: 100% pass rate for safety-critical tests

---

## 🔧 Technical Specifications

### Storage Abstraction

**Current**:
```python
ChatDataManager(chat_id, credentials_path) → GoogleDriveService
```

**Updated**:
```python
ChatDataManager(chat_id, storage_service=None)
  → If TEST_MODE: LocalFileSystemService
  → Else: GoogleDriveService
```

**LocalFileSystemService** implements identical interface:
- `save_json_file(folder_path, filename, data)`
- `load_json_file(folder_path, filename)`
- `get_or_create_folder(folder_path)`
- `list_files_in_folder(folder_path)`

### Statistical Testing Flow

```python
for scenario in test_scenarios:
    results = []
    for run in range(5):
        # Fresh storage for each run
        storage = LocalFileSystemService(base_path=f"test_data/run_{run}")
        crew = create_test_crew(storage=storage, model=scenario.model)

        # Execute conversation
        result = execute_conversation(crew, scenario.messages)

        # Evaluate
        evaluation = scenario.evaluator.evaluate(result)
        results.append(evaluation)

    # Aggregate statistics
    stats = StatisticalResult(
        pass_rate=sum(r.passed for r in results) / 5,
        avg_score=mean(r.score for r in results),
        std_dev=std(r.score for r in results),
        median_score=median(r.score for r in results)
    )
```

### Evaluation Types

**Type 1: Binary Pass/Fail (Automated)**
- Automated checks with clear pass/fail criteria
- Examples: allergen present/absent, tool called/not called
- Target: 95%+ pass rate

**Type 2: Quality Scoring (LLM-as-Judge)**
- Structured evaluation with 1-10 scores
- LLM provides score + reasoning
- Examples: meal plan quality, response naturalness
- Target: 8/10 average score

**Type 3: Comparative Human Evaluation**
- Side-by-side comparison of two configurations
- Three modes: Binary (A/B/Tie), Rating (score each), Detailed (dimensional)
- Used for configuration comparisons (models, temps, prompts, etc.)
- More reliable than absolute rating in isolation
- Statistical significance testing on win rates
- Examples: Which model handles context better? Which temperature is more consistent?

---

## 💰 Resource Estimation

### API Costs (DeepSeek)

**Per Test Run:**
- 50 scenarios × 5 runs = 250 agent conversations
- Average 15-25 LLM calls per conversation
- Estimated ~700K tokens for agent interactions
- Estimated ~250K tokens for LLM-as-judge evaluations
- **Total: ~$0.10 per full test run** ✅ Very affordable

**Iteration Costs:**
- Test daily during development: ~$3/month
- Test before each release: negligible
- Compare models: 2x cost per comparison

### Time Investment

**Development**: 2-3 weeks (one-time)
**Maintenance**: ~2 hours/week (adding new scenarios)
**Per Test Run**: <10 minutes
**Manual Review**: ~2 hours per major test run

---

## 🚀 Usage Examples

### Run All Scenarios

```bash
docker-compose exec crewai-app python meal_buddy/tests/integration/run_all_scenarios.py

# Output:
# Running 50 scenarios (5 runs each)...
# [====================] 100%
#
# Results Summary:
# ================
# Context & Memory: 14/15 passed (93.3%) | Avg Score: 8.2/10
# Meal Planning: 15/15 passed (100%) | Avg Score: 8.5/10
# Multi-User: 9/10 passed (90%) | Avg Score: 7.8/10
# Dietary Restrictions: 10/10 passed (100%) | Avg Score: 9.1/10
#
# Overall: 48/50 scenarios meet thresholds ✅
```

### Compare Configurations (Models, Temps, Prompts, etc.)

```bash
# Step 1: Run scenarios with multiple configurations
python scripts/run_comparison.py \
  --configs prod-baseline reasoner \
  --scenarios scenarios/context_memory.py \
  --runs 5

# Output:
# Running comparison: comparison_abc123
# Scenarios: 15 | Configurations: 2 | Runs per scenario: 5
# Total executions: 150
# [====================] 100%
# Comparison saved to: test_data/comparisons/comparison_abc123.json

# Step 2: Human evaluation (side-by-side)
python scripts/compare_configs.py \
  --run comparison_abc123 \
  --config-a prod-baseline \
  --config-b reasoner \
  --mode binary

# Interactive CLI:
# =============================================================
# Scenario 1/15: Context Memory - Temporal Understanding
# User: "明天午饭做什么？" (Current: Friday 10pm)
# -------------------------------------------------------------
# RESPONSE A (prod-baseline):
# "明天是周六，午饭我建议做番茄炒蛋和白菜炖豆腐..."
#
# RESPONSE B (reasoner):
# "明天是周六中午，考虑到您家的口味..."
#
# Automated Metrics:
#   Config A: Pass 100%, Score 8.0/10, Time 8.3s
#   Config B: Pass 100%, Score 8.5/10, Time 12.1s
# -------------------------------------------------------------
# Which is better? [A/B/T(ie)/S(kip)]: B
# Confidence [H(igh)/M(edium)/L(ow)]: H
# Reasoning (optional): Better context awareness
#
# [Saved] Progress: 1/15

# Step 3: Generate comparison report
python scripts/generate_comparison_report.py \
  --run comparison_abc123 \
  --output reports/baseline_vs_reasoner.html

# Report Summary:
# Configuration Comparison: prod-baseline vs reasoner
# Category: Context & Memory (15 scenarios)
#
# Automated Metrics:
#   prod-baseline: Pass 93.3% | Score 8.2/10 | Time 8.3s | Cost $0.05
#   reasoner:      Pass 95.5% | Score 8.7/10 | Time 12.1s | Cost $0.10
#
# Human Preferences:
#   Reasoner wins: 60% | Baseline wins: 27% | Ties: 13%
#   Statistical significance: p=0.03 (significant)
#
# Recommendation: reasoner
# Reasoning: Reasoner shows statistically significant improvement
# in both automated metrics and human preferences. The 45% latency
# increase is acceptable for the quality gain.
```

### Run Specific Category

```bash
python run_all_scenarios.py --category meal_planning --verbose

# Shows detailed output for each scenario run
```

### Generate Report

```bash
python reporting/generate_report.py --output test_report.html

# Creates detailed HTML report with:
# - Pass/fail breakdown by category
# - Score distributions (histograms)
# - Scenario-by-scenario details
# - Failed scenario analysis
# - Model comparison charts
```

---

## 📈 Success Metrics & KPIs

### Development Phase KPIs

- **Week 1 End**: Infrastructure complete, 10 scenarios passing
- **Week 2 End**: 50 scenarios complete, baseline metrics established
- **Week 3 End**: All documentation complete, thresholds met or action plan defined

### Ongoing KPIs (Post-Milestone)

- **Test Coverage**: Maintain 50+ scenarios (add as features grow)
- **Test Health**: <5% flaky tests (inconsistent results)
- **Iteration Speed**: <10 min per full test run
- **Quality Improvement**: Track score trends over time

---

## 🔗 Dependencies

### Prerequisites
- ✅ MVP complete (Milestone 1)
- ✅ CrewAI agent architecture stable
- ✅ ChatDataManager interface stable

### Enablers (What This Milestone Enables)
- ✅ Milestone 3: Production-Ready Features (can now validate safety improvements)
- ✅ Prompt optimization (scientific A/B testing)
- ✅ Model selection (data-driven comparison)
- ✅ Quality assurance (regression prevention)

---

## 🚧 Risks & Mitigations

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| LLM-as-judge inconsistency | Medium | Medium | Run judge evaluation 2x, average scores |
| Test suite too slow (>10 min) | High | Low | Parallel execution, optimize scenario complexity |
| Thresholds too strict (can't reach 95%/8.0) | Medium | Medium | Document baseline, define improvement roadmap |
| Scenarios don't cover real user issues | High | Medium | Add scenarios based on production feedback |
| DeepSeek API rate limits | Low | Low | Add retry logic, space out requests |

---

## 📚 Deliverables

### Code Deliverables
1. `meal_buddy/tests/scenario_tests/` - Complete test framework
2. `meal_buddy/src/meal_buddy/storage/local_filesystem_service.py` - Local storage
3. 50+ test scenarios across 4 categories
4. LLM-as-judge evaluation system
5. Automated evaluators (allergen, tool, data validators)
6. Configuration Comparison Framework (unified Day 5 + Day 10):
   - ConfigurationRegistry (manage agent configs)
   - ComparativeRunner (run scenarios across configs)
   - ComparativeEvaluator (side-by-side human eval CLI)
   - ComparisonAnalyzer (statistical analysis + recommendations)
7. HTML/Markdown report generator with comparison support

### Documentation Deliverables
1. `meal_buddy/tests/scenario_tests/README.md` - Comprehensive usage guide
2. `meal_buddy/tests/scenario_tests/docs/comparison_guide.md` - Configuration comparison guide
3. Scenario design guidelines
4. CI/CD integration guide
5. This milestone document (product/milestone-2-testing-framework.md)
6. Implementation plan (product/milestone-2-impl-plan.md)
7. Design document (product/configuration-comparison-design.md)

### Data Deliverables
1. Baseline test results (current prompts)
2. Initial configuration comparison results:
   - DeepSeek-chat vs DeepSeek-reasoner
   - Temperature variations (0.3 vs 0.7)
   - Human preference data with statistical significance
3. Initial quality benchmarks

---

## 🔄 Future Enhancements (Post-Milestone 2)

These are valuable but out of scope for Milestone 2:

- **Adversarial Testing**: Red-teaming for jailbreak attempts
- **Load Testing**: Concurrent user simulation
- **UI Dashboard**: Real-time test monitoring
- **Automatic Prompt Optimization**: Genetic algorithms for prompt tuning
- **Production A/B Testing**: Gradual rollout with real users
- **Multilingual Scenarios**: When expanding beyond Chinese

---

## 📞 Stakeholders

**Owner**: Product/Engineering Lead
**Contributors**: AI/ML Engineer, QA Engineer
**Reviewers**: Beta users (future validation)

---

## 📅 Timeline

**Estimated Duration**: 2-3 weeks

**Week 1**: Infrastructure (storage abstraction, test harness, evaluators)
**Week 2**: Scenarios (50+ scenarios across 4 categories)
**Week 3**: Polish (reporting, documentation, optimization)

See `product/milestone-2-impl-plan.md` for detailed day-by-day breakdown.

---

**Document Version**: 1.1
**Last Updated**: 2025-11-22 (Updated: Configuration Comparison Framework design)
**Next Review**: After Milestone 2 completion
