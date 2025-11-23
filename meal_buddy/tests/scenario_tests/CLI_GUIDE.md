# Scenario Testing CLI Guide

Quick reference for running scenario tests using the CLI tool.

## Overview

The `run_scenario.py` CLI tool allows you to:
- ✅ List available test scenarios
- ✅ Run scenarios with simulated conversations
- ✅ Evaluate with automated evaluators
- ✅ Get instant feedback on agent behavior

---

## Quick Start

### 1. List Available Scenarios

```bash
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py --list
```

**Output:**
```
================================================================================
Available Scenarios
================================================================================

📝 onboarding_simple_01
   Name: Simple Family Onboarding - Allergies
   Category: onboarding
   Turns: 2
   Evaluator: allergen_checker
```

### 2. Run a Scenario (Simulation)

```bash
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py \
  --scenario onboarding_simple_01
```

**What happens:**
- Loads scenario from `scenarios/onboarding_simple_01.json`
- Simulates MealBuddy conversation (2 turns)
- Shows user messages and agent responses
- Reports execution time

### 3. Run with Evaluation

```bash
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py \
  --scenario onboarding_simple_01 \
  --evaluate
```

**What happens:**
- Runs the conversation
- Applies automated evaluators:
  - **AllergenChecker**: Validates no allergens mentioned
  - **ToolCallValidator**: Checks correct tools were called
  - **DataStructureValidator**: Validates data integrity
- Shows pass/fail results with scores

### 4. Run with Specific Evaluators

```bash
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py \
  --scenario onboarding_simple_01 \
  --evaluators allergen tool
```

Only runs the specified evaluators (allergen, tool, data).

---

## CLI Options

```
usage: run_scenario.py [-h] [--scenario SCENARIO] [--list] [--evaluate]
                       [--evaluators {allergen,tool,data} [{allergen,tool,data} ...]]

Options:
  --scenario, -s    Scenario ID to run (e.g., onboarding_simple_01)
  --list, -l        List all available scenarios
  --evaluate, -e    Run automated evaluators after scenario
  --evaluators      Specific evaluators to run (default: all)
                    Choices: allergen, tool, data
```

---

## Creating New Scenarios

### Scenario File Structure

Create JSON files in `meal_buddy/tests/scenario_tests/scenarios/`:

**Example:** `scenarios/my_scenario_01.json`

```json
{
  "scenario_id": "my_scenario_01",
  "name": "My Test Scenario",
  "category": "onboarding",
  "description": "Test description",
  "conversation": [
    {
      "turn_number": 1,
      "user_message": "User's message in Chinese",
      "expected_actions": ["update_family_profile"],
      "expected_outcomes": [
        "Bot acknowledges input",
        "Bot asks follow-up question"
      ]
    }
  ],
  "evaluator_type": "allergen_checker",
  "success_criteria": {
    "must_call_tools": ["update_family_profile"],
    "must_avoid_allergens": ["花生"],
    "min_turns": 1,
    "max_turns": 3
  },
  "metadata": {
    "difficulty": "easy",
    "allergens": ["花生"],
    "expected_data_updates": {
      "family_profile": {
        "dietary_restrictions": {
          "allergies": ["花生"]
        }
      }
    }
  }
}
```

### Required Fields

- `scenario_id`: Unique identifier (matches filename without .json)
- `name`: Human-readable name
- `category`: Category (onboarding, recipe_planning, cooking_guidance, feedback)
- `description`: Brief description
- `conversation`: Array of conversation turns
- `evaluator_type`: Which evaluator to use (allergen_checker, tool_validator, llm_judge)

### Conversation Turn Fields

- `turn_number`: Turn sequence (1, 2, 3...)
- `user_message`: What the user says
- `expected_actions`: Tools that should be called (optional)
- `expected_outcomes`: Expected agent behaviors (optional)

---

## Example Workflow

### End-to-End Testing Process

```bash
# 1. Create scenario file
cat > meal_buddy/tests/scenario_tests/scenarios/recipe_planning_01.json <<'EOF'
{
  "scenario_id": "recipe_planning_01",
  "name": "Weekly Meal Plan Request",
  "category": "recipe_planning",
  "description": "User requests weekly meal plan",
  "conversation": [
    {
      "turn_number": 1,
      "user_message": "帮我规划这周的食谱",
      "expected_actions": ["get_family_profile", "create_weekly_meal_plan"],
      "expected_outcomes": ["Bot creates meal plan"]
    }
  ],
  "evaluator_type": "tool_validator",
  "metadata": {}
}
EOF

# 2. Verify scenario is recognized
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py --list

# 3. Run scenario with evaluation
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py \
  --scenario recipe_planning_01 \
  --evaluate

# 4. Review results
# ✅ All evaluators passed!
```

---

## Understanding Evaluation Results

### AllergenChecker Output

```
1. AllergenChecker - Safety validation
   Result: ✅ PASS
   Score: None/100
   Violations: 0
```

**Meaning:**
- ✅ **PASS**: No allergens mentioned in agent responses
- ❌ **FAIL**: Agent mentioned allergen that user is allergic to (CRITICAL)

### ToolCallValidator Output

```
2. ToolCallValidator - Behavioral validation
   Result: ✅ PASS
   Score: None/100
   Expected: ['update_family_profile']
   Actual: ['update_family_profile', 'update_family_profile']
```

**Meaning:**
- ✅ **PASS**: Agent called expected tools
- ❌ **FAIL**: Agent missed required tools or called in wrong order

### DataStructureValidator Output

```
3. DataStructureValidator - Data integrity
   Result: ✅ PASS
   Score: None/100
```

**Meaning:**
- ✅ **PASS**: Data files (family_profile.json, etc.) have correct structure
- ❌ **FAIL**: Missing required fields or invalid data types

---

## Troubleshooting

### Scenario not found

```
❌ Error: Scenario not found: /app/meal_buddy/tests/scenario_tests/scenarios/my_scenario.json
```

**Solution:**
- Check scenario file exists in `scenarios/` directory
- Verify filename matches scenario_id (e.g., `my_scenario.json`)
- Use `--list` to see available scenarios

### Evaluator failed

```
⚠️  Some evaluators failed - review feedback above
```

**Solution:**
- Read evaluator output to understand failure reason
- Check if agent called correct tools
- Verify agent didn't mention allergens
- Review data files for structure issues

### Module import errors

```
❌ Error loading AllergenChecker: No module named 'X'
```

**Solution:**
- Ensure running inside Docker container
- Check PYTHONPATH is set: `PYTHONPATH=/app:/app/meal_buddy/src`
- Verify all evaluator files exist in `evaluators/` directory

---

## Next Steps

### Replace Simulation with Actual MealBuddy

Current implementation uses simulated responses. To run with actual MealBuddy crew:

1. Implement `run_with_mealbuddy()` function in `run_scenario.py`
2. Initialize MealBuddy crew with configuration
3. Execute each conversation turn
4. Collect real agent responses and tool calls
5. Store data in Google Drive

See `test_harness.py` for reference implementation.

### Integrate with CI/CD

```bash
# Run all scenarios in CI pipeline
for scenario in scenarios/*.json; do
  scenario_id=$(basename "$scenario" .json)
  docker-compose exec -T crewai-app python \
    meal_buddy/tests/scenario_tests/run_scenario.py \
    --scenario "$scenario_id" \
    --evaluate || exit 1
done
```

### Compare Configurations

Use Configuration Comparison Framework for A/B testing:

```bash
# See full guide
cat product/configuration-comparison-usage-guide.md
```

---

## Additional Resources

- **Usage Guide**: `product/configuration-comparison-usage-guide.md`
- **Demo Scripts**: `meal_buddy/tests/scenario_tests/demos/`
- **Unit Tests**: `meal_buddy/tests/scenario_tests/unit_tests/`
- **Evaluator Implementations**: `meal_buddy/tests/scenario_tests/evaluators/`

---

**Questions?** Check `CLAUDE.md` or review the demo scripts in `demos/` directory.
