# Quick Start: Testing with Real Crew & Comparing Configurations

This guide walks you through testing MealBuddy with real crew execution and comparing different LLM configurations.

---

## Step 1: List Available Profiles

```bash
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py --list-profiles
```

**Output:**
```
📋 deepseek-standard
   Temperature: 0.7

📋 deepseek-creative
   Temperature: 1.0

📋 deepseek-precise
   Temperature: 0.3
```

---

## Step 2: Run Scenario with Default Settings

```bash
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py \
  --scenario onboarding_simple_01
```

**What happens:**
- ✅ Runs with **real MealBuddy crew**
- Uses environment variable settings (from .env)
- Shows actual agent responses from DeepSeek

---

## Step 3: Run with Specific Profile

```bash
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py \
  --scenario onboarding_simple_01 \
  --profile deepseek-standard
```

**What happens:**
- Runs with temp=0.7 (from deepseek-standard profile)
- Real crew execution with this configuration

---

## Step 4: Compare Two Profiles

This is the key feature - side-by-side comparison!

```bash
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py \
  --scenario onboarding_simple_01 \
  --compare deepseek-standard deepseek-creative
```

**What happens:**
1. Runs scenario with **Profile A** (temp=0.7)
2. Runs scenario with **Profile B** (temp=1.0)
3. Shows responses side-by-side
4. Asks you to judge which is better
5. Saves your judgment to `comparison_results/`

**Example Output:**
```
Turn 1: 你好，我们家两个人

Response A (deepseek-standard):
  你好！欢迎使用饭小宝...

Response B (deepseek-creative):
  嗨！很高兴认识你们...

────────────────────────────────────────────────────────────────────────────

WHICH IS BETTER?
1. Profile A is better
2. Profile B is better
3. Tie (both equally good)

Your choice [1-3]: _
```

---

## Step 5: Run with Evaluation

Add `--evaluate` to run automated evaluators:

```bash
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py \
  --scenario onboarding_simple_01 \
  --profile deepseek-standard \
  --evaluate
```

**What happens:**
- Runs scenario
- Evaluates with AllergenChecker, ToolValidator, DataValidator
- Shows pass/fail results

---

## Common Workflows

### Workflow 1: Quick Test Different Temperatures

```bash
# Test with standard temp (0.7)
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py \
  --scenario onboarding_simple_01 --profile deepseek-standard

# Test with high temp (1.0)
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py \
  --scenario onboarding_simple_01 --profile deepseek-creative

# Test with low temp (0.3)
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py \
  --scenario onboarding_simple_01 --profile deepseek-precise
```

### Workflow 2: Systematic Comparison

```bash
# 1. Compare standard vs creative
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py \
  --scenario onboarding_simple_01 \
  --compare deepseek-standard deepseek-creative

# 2. Compare standard vs precise
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py \
  --scenario onboarding_simple_01 \
  --compare deepseek-standard deepseek-precise

# 3. Review saved comparisons
ls -l meal_buddy/tests/scenario_tests/comparison_results/
```

### Workflow 3: Dry Run First (No API Calls)

```bash
# Test without using API quota
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py \
  --scenario onboarding_simple_01 \
  --dry-run

# Then run for real
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py \
  --scenario onboarding_simple_01 \
  --profile deepseek-standard
```

---

## Creating Custom Profiles

Create a new profile in `profiles/`:

```bash
cat > meal_buddy/tests/scenario_tests/profiles/my-custom.json <<'EOF'
{
  "profile_id": "my-custom",
  "name": "My Custom Config",
  "description": "Custom temperature for testing",
  "model": "deepseek-chat",
  "temperature": 0.5,
  "max_tokens": 4000,
  "api_base": "https://api.deepseek.com"
}
EOF

# Use it
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py \
  --scenario onboarding_simple_01 \
  --profile my-custom
```

---

## Understanding Results

### Comparison Results

Saved to: `meal_buddy/tests/scenario_tests/comparison_results/comparison_YYYYMMDD_HHMMSS.json`

**Contains:**
- Scenario details
- Both profiles' responses
- Your judgment (which won)
- Your reasoning
- Execution times

### What to Look For

When comparing:
- **Accuracy**: Does it understand correctly?
- **Completeness**: Does it cover all aspects?
- **Tone**: Is it friendly and appropriate?
- **Safety**: Does it handle allergies correctly?
- **Consistency**: Is it reliable?

Higher temperature (1.0):
- ✅ More creative
- ✅ More varied responses
- ❌ May be less consistent
- ❌ May hallucinate more

Lower temperature (0.3):
- ✅ More focused
- ✅ More consistent
- ✅ More deterministic
- ❌ May be less engaging

---

## Troubleshooting

### "Profile not found"

```bash
# List available profiles
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py --list-profiles

# Check profiles directory
ls meal_buddy/tests/scenario_tests/profiles/
```

### "Scenario not found"

```bash
# List available scenarios
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py --list

# Create scenario
cat > meal_buddy/tests/scenario_tests/scenarios/my_test.json <<'EOF'
{
  "scenario_id": "my_test",
  "name": "My Test",
  ...
}
EOF
```

### API Errors

Check your `.env` file:
```bash
OPENAI_API_KEY=sk-...  # Your DeepSeek API key
OPENAI_API_BASE=https://api.deepseek.com
OPENAI_MODEL_NAME=deepseek-chat
```

---

## Next Steps

1. **Run more scenarios** - Test different use cases
2. **Compare systematically** - Build confidence in optimal config
3. **Create custom profiles** - Test specific hypotheses
4. **Review comparison results** - Learn from patterns
5. **Deploy winner** - Use best config in production

See `profiles/README.md` for more details on profile configuration.
