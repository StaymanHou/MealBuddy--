# LLM Profiles

This directory contains LLM configuration profiles for testing different agent behaviors.

## Profile Format

Each profile is a JSON file with the following structure:

```json
{
  "profile_id": "unique-id",
  "name": "Human-readable name",
  "description": "What this profile is for",
  "model": "deepseek-chat",
  "temperature": 0.7,
  "max_tokens": 4000,
  "api_base": "https://api.deepseek.com"
}
```

### Fields

- **profile_id**: Unique identifier (matches filename without .json)
- **name**: Human-readable name
- **description**: Purpose of this profile
- **model**: Model name (e.g., "deepseek-chat", "deepseek-reasoner", "gpt-4")
- **temperature**: 0.0-1.0 (lower = more focused, higher = more creative)
- **max_tokens**: Maximum response length
- **api_base**: API endpoint URL

**Note**: Set any field to `null` to use environment variable defaults.

## Available Profiles

### deepseek-standard.json
- **Temperature**: 0.7 (balanced)
- **Use case**: Standard production configuration

### deepseek-creative.json
- **Temperature**: 1.0 (high)
- **Use case**: Testing creative/varied responses

### deepseek-precise.json
- **Temperature**: 0.3 (low)
- **Use case**: Testing focused/deterministic responses

### default.json
- **All fields**: null (uses environment variables)
- **Use case**: Backward compatibility

## Usage

```bash
# Run with a profile
python run_scenario.py --scenario onboarding_simple_01 --profile deepseek-standard

# Compare two profiles
python run_scenario.py --scenario onboarding_simple_01 --compare deepseek-standard deepseek-creative

# Dry run (simulation)
python run_scenario.py --scenario onboarding_simple_01 --dry-run
```

## Creating Custom Profiles

1. Create a new JSON file in this directory
2. Use the format above
3. Set `profile_id` to match the filename (without .json)
4. Run: `python run_scenario.py --list-profiles` to verify

### Example: GPT-4 Profile

```json
{
  "profile_id": "gpt4-standard",
  "name": "GPT-4 Standard",
  "description": "OpenAI GPT-4 with standard settings",
  "model": "gpt-4",
  "temperature": 0.7,
  "max_tokens": 4000,
  "api_base": "https://api.openai.com/v1"
}
```

**Note**: You'll need to set `OPENAI_API_KEY` environment variable with your OpenAI API key.

## Best Practices

### Temperature Guidelines

- **0.0-0.3**: Very focused, deterministic, factual
- **0.4-0.7**: Balanced (recommended for production)
- **0.8-1.0**: Creative, varied, exploratory

### When to Create New Profiles

- Testing different models (DeepSeek vs GPT-4)
- Optimizing temperature for specific use cases
- A/B testing before production deployment
- Comparing prompt versions (add `system_prompt_version` field)

### Profile Naming Convention

- `{model}-{purpose}.json` - e.g., "deepseek-standard.json"
- `{model}-temp{value}.json` - e.g., "deepseek-temp0.3.json"
- Keep names short and descriptive

## Integration with Configuration Comparison Framework

These profiles integrate with the Day 5 Configuration Comparison Framework:

```python
from configuration_registry import ConfigurationRegistry, AgentConfiguration

# Load profile
with open("profiles/deepseek-standard.json") as f:
    profile = json.load(f)

# Convert to AgentConfiguration
config = AgentConfiguration(
    config_id=profile["profile_id"],
    name=profile["name"],
    model=profile["model"],
    temperature=profile["temperature"],
    description=profile["description"]
)

# Register for comparison
registry = ConfigurationRegistry()
registry.register(config)
```

See `product/configuration-comparison-usage-guide.md` for full workflow.
