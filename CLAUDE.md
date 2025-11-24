# MealBuddy Developer Guide

> **Comprehensive developer documentation** for contributing to and customizing MealBuddy.
> For setup instructions and usage examples, see [README.md](README.md).

---

## 📖 Documentation Guide: README.md vs CLAUDE.md

**When to use README.md:**
- You want to **set up and run** MealBuddy for the first time
- You need **setup instructions** (prerequisites, configuration, building)
- You want to see **usage examples** and bot interactions
- You're a **new user** learning what MealBuddy does

**When to use CLAUDE.md (this file):**
- You want to **contribute code** or customize the system
- You need **developer documentation** (testing, architecture, conventions)
- You're working on **debugging or troubleshooting** issues
- You need to understand **project structure** and documentation organization

**In short**: README.md = "How to use it" | CLAUDE.md = "How to develop it"

---

## ⚠️ IMPORTANT: Docker Development Environment

**ALL commands must be run inside Docker containers using docker-compose prefix!**

```bash
# Correct: Run commands inside container
docker-compose exec crewai-app python scripts/test_google_drive.py
docker-compose exec crewai-app pip install <package>

# Wrong: Don't run directly on host
python scripts/test_google_drive.py  # ❌
pip install <package>                 # ❌
```

**Common Docker Commands:**
- `docker-compose build` - Rebuild the container
- `docker-compose up -d` - Start the container in background
- `docker-compose down` - Stop the container
- `docker-compose exec crewai-app bash` - Access container shell
- `docker-compose logs -f crewai-app` - View logs

For a complete list of all Docker commands, see [Docker Commands Quick Reference](#docker-commands).

**Running the Bot:**
```bash
docker-compose exec crewai-app python -m meal_buddy.src.meal_buddy.telegram_bot
```

**Running Tests:**
```bash
# Unit tests (pytest - recommended)
docker-compose exec crewai-app pytest meal_buddy/tests/ -v

# Unit tests (legacy unittest runner also works)
docker-compose exec crewai-app python meal_buddy/tests/run_tests.py

# Verification scripts
docker-compose exec crewai-app python scripts/test_google_drive.py
docker-compose exec crewai-app python scripts/test_deepseek.py
docker-compose exec crewai-app python scripts/test_crew.py
```

**Development Setup Notes:**
- docker-compose.yml uses `tail -f /dev/null` command for flexibility
- This allows hot reloading - just stop/restart the bot manually after code changes
- DO NOT add separate volume mounts for credentials or logs (unnecessary)
- DO NOT change command to run bot automatically (prevents hot reload)

## Project Overview

MealBuddy is an intelligent Telegram bot for family dietary management, built with CrewAI's Hierarchical Process and DeepSeek LLM.

**Status**: See [PROGRESS.md](PROGRESS.md) for current development status and milestones.

**Architecture**: See [product/DESIGN-architecture.md](product/DESIGN-architecture.md) for detailed system architecture.

## Tech Stack

- **CrewAI v1.3.0** - AI agent orchestration framework (Hierarchical Process)
- **DeepSeek** - LLM provider (OpenAI-compatible API)
- **python-telegram-bot v22.5** - Telegram bot framework
- **Google Drive API v3** - Data persistence and storage
- **Docker & Docker Compose** - Containerized development environment
- **Python 3.11** - Runtime environment

## Architecture

MealBuddy uses CrewAI's Hierarchical Process with a single agent and 6 specialized tools.

**For complete architecture details, see [product/DESIGN-architecture.md](product/DESIGN-architecture.md)**

**Quick Summary**:
- **Agent**: Single MealBuddy agent coordinated by CrewAI's automatic manager
- **Tools**: 6 specialized tools (profile, meal planning, cooking instructions, feedback)
- **Storage**: Google Drive with JSON files, one folder per family (chat_id isolation)
- **Data Files**: 4 per family (profile, meal plans, conversation history, feedback)

## Project Structure

```
MealBuddy/
├── scripts/                         # Setup and verification scripts
│   ├── setup_oauth.py               # OAuth 2.0 setup for Google Drive
│   ├── test_google_drive.py         # Google Drive API verification
│   ├── test_deepseek.py             # DeepSeek LLM verification
│   ├── test_crew.py                 # CrewAI integration tests
│   └── ...
├── product/                         # Product documentation
│   ├── requirements.md              # Product requirements and use cases
│   ├── architecture.md              # System architecture and data models
│   └── archive/                     # Archived planning documents
├── meal_buddy/
│   └── src/
│       └── meal_buddy/
│           ├── storage/             # Storage layer
│           │   ├── google_drive_service.py  # Drive API wrapper
│           │   └── chat_data_manager.py     # Data management
│           ├── tools/               # CrewAI tools
│           │   └── mealbuddy_tools.py       # 6 agent tools
│           ├── crew_factory.py      # Crew creation and management
│           └── telegram_bot.py      # Telegram bot integration
├── meal_buddy/tests/                # Unit tests
│   ├── test_google_drive_service.py
│   ├── test_chat_data_manager.py
│   ├── test_mealbuddy_tools.py
│   └── run_tests.py
├── credentials/                     # Google Drive credentials (not in git)
│   ├── credentials.json             # OAuth client config
│   ├── token.json                   # OAuth access token (auto-generated)
│   └── README.md                    # OAuth setup instructions
├── .env                             # Environment variables (not in git)
├── .env.example                     # Environment template
├── docker-compose.yml               # Docker orchestration
├── Dockerfile                       # Container definition
├── requirements.txt                 # Python dependencies
├── PROGRESS.md                      # Implementation history
└── CLAUDE.md                        # This file
```

## Documentation Organization

This project follows a clear documentation taxonomy based on **purpose** rather than location.

### Documentation Categories

#### 1. Technical Reference Documentation (DESIGN-*)
**Purpose**: Explain HOW the system works internally (for developers modifying the system)

**Naming Convention**: `DESIGN-*.md`

**Examples**:
- `product/DESIGN-architecture.md` - System architecture, data models, agent design
- `product/DESIGN-configuration-comparison.md` - Feature design specifications
- `product/DESIGN-milestone-2-framework.md` - Testing framework architecture

**Characteristics**:
- Technical depth, explains internal mechanisms
- Target audience: Developers working on the codebase
- Changes when implementation changes

#### 2. User/Integration Documentation (GUIDE-*)
**Purpose**: Explain WHAT the system does and HOW TO USE it (for users and integrators)

**Naming Convention**: `GUIDE-*.md`

**Examples**:
- `CLAUDE.md` - Master setup guide, usage examples, command reference (special case)
- `product/GUIDE-requirements.md` - Product requirements, use cases
- `product/GUIDE-configuration-comparison.md` - Feature usage guide

**Characteristics**:
- Task-oriented (how to accomplish X)
- Less technical depth
- Target audience: Users, operators, new developers
- Changes when features change

#### 3. Project Management Documentation (PLAN-*, STATUS-*)
**Purpose**: Track WHAT has been done and WHAT will be done (for project tracking)

**Naming Convention**: `PLAN-*.md` for roadmaps, `STATUS-*.md` for tracking

**Examples**:
- `PROGRESS.md` - Historical development log (special case, append-only)
- `product/PLAN-milestone-2.md` - Implementation timeline
- `product/PLAN-post-mvp.md` - Future roadmap and enhancements
- `REFACTORING_PLAN.md` - Work planning

**Characteristics**:
- Time-based organization, status tracking
- Target audience: Project manager, stakeholders
- Append-only (historical record)

#### 4. In-Context Documentation (README.md in directories)
**Purpose**: Explain specific directory/module context (for navigation and orientation)

**Examples**:
- `scripts/README.md` - What's in scripts/ directory
- `credentials/README.md` - What's in credentials/ directory
- `meal_buddy/tests/scenario_tests/README.md` - What's in scenario_tests/

**Characteristics**:
- Directory-scoped, quick orientation
- Target audience: Anyone browsing the codebase
- Lives alongside the code it documents

### Documentation Rules

**Rule 1: Use Naming Prefixes for Clarity**
- Technical designs: `DESIGN-{topic}.md`
- User guides: `GUIDE-{topic}.md`
- Implementation plans: `PLAN-{topic}.md`
- Status tracking: `STATUS-{topic}.md` (or append to PROGRESS.md)

**Rule 2: Master Documents Link to Details**
- `CLAUDE.md` = Master setup guide → links to `product/GUIDE-*.md`
- `PROGRESS.md` = Historical record → links to `product/PLAN-*.md`
- Keep master docs concise, details in `product/`

**Rule 3: In-Context READMEs Stay Local**
- Directory-specific READMEs stay in their directories
- Focus on "what's here" and "how to navigate"
- Link to master docs for detailed information

**Rule 4: Archive Old Content**
- Keep `product/archive/` for historical versions
- When major refactoring happens, archive old docs rather than delete
- Archive by version: `archive/v0.1/`, `archive/v0.2/`, etc.

**Rule 5: Single Source of Truth**
- Each piece of information should have ONE canonical location
- Other documents should link to it, not duplicate it
- If duplication is absolutely necessary, add a comment: `<!-- SOURCE: path/to/canonical.md -->`

**Rule 6: Separate Design from Progress**
- **DESIGN-*.md files are static** - describe HOW the system works (architecture, technical decisions)
- **DESIGN-*.md should NEVER contain status/progress** - no "In Progress", "50% complete", checkmarks, etc.
- **PLAN-*.md files track progress** - contain status, timelines, checkmarks, daily progress
- **PROGRESS.md is the master status** - single source of truth for overall project status
- If a DESIGN doc needs to reference status: link to PLAN or PROGRESS docs instead
- Example: `**Status**: See [PLAN-milestone-2.md](PLAN-milestone-2.md) for current progress`

### Current Documentation Map

| Purpose | Location | Naming |
|---------|----------|--------|
| Master setup guide | `CLAUDE.md` | Special case |
| Development history | `PROGRESS.md` | Special case |
| Future roadmap | `product/PLAN-post-mvp.md` | Project management |
| System architecture | `product/DESIGN-architecture.md` | Technical reference |
| Product requirements | `product/GUIDE-requirements.md` | User guide |
| Milestone plans | `product/PLAN-milestone-*.md` | Project management |
| Feature designs | `product/DESIGN-{feature}.md` | Technical reference |
| Feature guides | `product/GUIDE-{feature}.md` | User guide |
| Setup procedures | `credentials/README.md`, `scripts/README.md` | In-context |

## Development Workflow

### Running Inside the Container

```bash
# Access the container shell
docker-compose exec crewai-app bash

# Run the bot
python -m meal_buddy.src.meal_buddy.telegram_bot
```

### Stopping the Bot

```bash
# Stop the bot: Press Ctrl+C

# Stop the container
docker-compose down

# Stop and remove volumes
docker-compose down -v
```

### Viewing Logs

```bash
# Follow logs in real-time
docker-compose logs -f crewai-app

# View last 100 lines
docker-compose logs --tail=100 crewai-app
```

### Rebuilding After Changes

```bash
# Rebuild and restart
docker-compose down
docker-compose build
docker-compose up -d
```

### Running Tests

**Testing Framework**: This project uses **pytest** as the preferred test runner. While some tests still use `unittest.TestCase` classes (for backward compatibility), all tests run via pytest.

```bash
# Run all tests with pytest (RECOMMENDED)
docker-compose exec crewai-app pytest meal_buddy/tests/ -v

# Run all tests (legacy unittest runner also works)
docker-compose exec crewai-app python meal_buddy/tests/run_tests.py

# Run specific test file
docker-compose exec crewai-app pytest meal_buddy/tests/test_mealbuddy_tools.py -v

# Run with coverage
docker-compose exec crewai-app pytest meal_buddy/tests/ --cov=meal_buddy --cov-report=term-missing

# Run scenario tests (Milestone 2)
docker-compose exec crewai-app pytest meal_buddy/tests/scenario_tests/unit_tests/test_integration_models.py -v
docker-compose exec crewai-app pytest meal_buddy/tests/scenario_tests/unit_tests/test_llm_judge.py -v
docker-compose exec crewai-app pytest meal_buddy/tests/scenario_tests/unit_tests/test_automated_evaluators.py -v

# Run scenario test demos
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/demos/demo_day2.py
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/demos/demo_day3.py
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/demos/demo_day4.py
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/demos/demo_day5.py

# Run configuration comparison tests (Milestone 2 Day 5)
docker-compose exec crewai-app pytest meal_buddy/tests/scenario_tests/unit_tests/test_configuration_registry.py -v
docker-compose exec crewai-app pytest meal_buddy/tests/scenario_tests/unit_tests/test_comparative_runner.py -v
docker-compose exec crewai-app pytest meal_buddy/tests/scenario_tests/unit_tests/test_comparative_evaluator.py -v
docker-compose exec crewai-app pytest meal_buddy/tests/scenario_tests/unit_tests/test_comparison_analyzer.py -v

# Run individual scenarios with CLI tool
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py --list
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py --scenario onboarding_simple_01 --evaluate
```

**Test Framework Migration Notes:**
- **Status**: ✅ **MIGRATION COMPLETE** - 100% converted to pytest
- **Converted Files** (pure pytest style) - 175/175 tests (100%):
  - `test_smoke.py` - 4 tests
  - `test_google_drive_service.py` - 13 tests
  - `test_configuration_registry.py` - 15 tests
  - `test_chat_data_manager.py` - 18 tests
  - `test_local_filesystem_service.py` - 24 tests
  - `test_mealbuddy_tools.py` - 15 tests (no setUp)
  - `test_integration_models.py` - 12 tests (no setUp)
  - `test_llm_judge.py` - 7 tests (setUp with pytest.skip)
  - `test_automated_evaluators.py` - 14 tests (3 fixtures for 3 evaluator types)
  - `test_comparative_runner.py` - 14 tests (complex setUp/tearDown with 9-value fixture)
  - `test_comparative_evaluator.py` - 19 tests (2 fixtures, blind evaluation + evaluator)
  - `test_comparison_analyzer.py` - 20 tests (statistical analysis with complex fixture)
- **Test Runner**: Use `pytest meal_buddy/tests/` (legacy `run_tests.py` still works but deprecated)
- **All 175 tests pass** with pytest ✅
- **New tests**: Write in pytest style (use `assert`, fixtures, no classes)

**pytest Conversion Pattern** (for future reference):
```python
# OLD (unittest style)
class TestMyFeature(unittest.TestCase):
    def setUp(self):
        self.data = {"key": "value"}

    def test_something(self):
        self.assertEqual(self.data["key"], "value")

# NEW (pytest style)
@pytest.fixture
def test_data():
    return {"key": "value"}

def test_something(test_data):
    assert test_data["key"] == "value"
```

## Docker Commands Quick Reference {#docker-commands}

This section provides a comprehensive reference for all Docker commands used in the project. Use this as a quick lookup guide.

### Container Management

| Task | Command |
|------|---------|
| Build container | `docker-compose build` |
| Rebuild (no cache) | `docker-compose build --no-cache` |
| Start container | `docker-compose up -d` |
| Stop container | `docker-compose down` |
| Stop and remove volumes | `docker-compose down -v` |
| Access container shell | `docker-compose exec crewai-app bash` |
| View logs (follow) | `docker-compose logs -f crewai-app` |
| View logs (last 100) | `docker-compose logs --tail=100 crewai-app` |

### Running the Bot

```bash
# Start the bot manually (inside container or via exec)
docker-compose exec crewai-app python -m meal_buddy.src.meal_buddy.telegram_bot

# Or access shell first, then run
docker-compose exec crewai-app bash
python -m meal_buddy.src.meal_buddy.telegram_bot

# Stop the bot: Press Ctrl+C
```

**Note**: For comprehensive testing commands including unit tests, scenario tests, and coverage reports, see the [Running Tests](#running-tests) section above.

### Troubleshooting Commands

```bash
# Restart container after code changes
docker-compose down && docker-compose up -d

# Full rebuild (clears cache)
docker-compose down -v
docker-compose build --no-cache
docker-compose up -d

# Install new Python package
docker-compose exec crewai-app pip install <package-name>
docker-compose restart crewai-app

# Check container status
docker-compose ps

# View container resource usage
docker stats
```

**Pro Tip**: For detailed testing examples and all available test commands, see the [Running Tests](#running-tests) section above.

## Configuration

### Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `OPENAI_API_KEY` | DeepSeek API key | `sk-...` |
| `OPENAI_API_BASE` | API base URL | `https://api.deepseek.com` |
| `OPENAI_MODEL_NAME` | Model to use | `deepseek-chat` |
| `TELEGRAM_BOT_TOKEN` | Bot token from BotFather | `123456:ABC-DEF...` |
| `GOOGLE_DRIVE_CREDENTIALS_PATH` | Path to Google credentials | `credentials/token.json` |
| `GOOGLE_DRIVE_FOLDER_NAME` | Google Drive folder path | `MealBuddy2025` |
| `CREWAI_TELEMETRY_OPT_OUT` | Disable telemetry | `true` |

### Data Isolation

- **Isolation Unit**: Telegram `chat_id` (one family per chat)
- **Shared Data**: All family members in the same chat share family data
- **User Tracking**: System records `user_id` and `username` to identify who's speaking
- **Storage Structure**: `{GOOGLE_DRIVE_FOLDER_NAME}/data/chat_{chat_id}/` on Google Drive

## Customization

### Using a Different LLM

Update `.env` with your provider's credentials:

**For OpenAI:**
```bash
OPENAI_API_KEY=your_openai_key
OPENAI_API_BASE=https://api.openai.com/v1
OPENAI_MODEL_NAME=gpt-4
```

**For other providers:**
Ensure they support OpenAI-compatible API format.

### Storage Backend

The architecture supports multiple storage backends through an adapter pattern:

- **Current (MVP)**: Google Drive (JSON files)
- **Future Options**: AWS S3, PostgreSQL, MySQL, MongoDB
- See `product/DESIGN-architecture.md` for migration path

## Product Documentation

Comprehensive product documentation is available in the `product/` directory:

- **`GUIDE-requirements.md`** - Product requirements, use cases, and success metrics
- **`DESIGN-architecture.md`** - Detailed system architecture, data models, and agent design
- **`DESIGN-milestone-2-framework.md`** - Testing framework milestone overview (In Progress)
- **`PLAN-milestone-2.md`** - Day-by-day implementation plan (In Progress)
- **`DESIGN-configuration-comparison.md`** - Configuration Comparison Framework design (2025-11-22)
- **`GUIDE-configuration-comparison.md`** - Complete usage guide for comparing LLM configurations (2025-11-23)
- **`PLAN-milestone-3.md`** - Production features milestone (Draft)
- **`archive/implementation-plan.md`** - Original MVP roadmap (Archived)

For enhancement ideas and future features, see [product/PLAN-post-mvp.md](product/PLAN-post-mvp.md).

For current development status and milestones, see [PROGRESS.md](PROGRESS.md).

### Configuration Comparison Framework (Milestone 2 Day 5)

A systematic framework for comparing different LLM configurations through blind human evaluation and statistical analysis.

**Use Cases:**
- Compare different LLM models (DeepSeek vs GPT-4)
- Test temperature settings (0.3 vs 0.7 vs 1.0)
- Evaluate system prompt versions
- A/B test configuration changes before production

**Quick Example:**
```python
from configuration_registry import ConfigurationRegistry, AgentConfiguration

# 1. Register configurations
registry = ConfigurationRegistry(config_file=None)
config_a = AgentConfiguration(
    config_id="deepseek-standard",
    name="Standard",
    model="deepseek-chat",
    temperature=0.7,
    description="Standard config"
)
registry.register(config_a)

# 2. Run scenarios with both configs
runner = ComparativeRunner(...)
comparison_run = runner.run_comparison(
    config_a_id="deepseek-standard",
    config_b_id="deepseek-creative",
    scenario_ids=["onboarding_01", "recipe_01"]
)

# 3. Conduct blind evaluation (anonymized as "A" and "B")
evaluator = ComparativeEvaluator(...)
session_id = evaluator.start_blind_evaluation(
    comparison_run_id=comparison_run.run_id,
    judge_id="your-name"
)

# 4. Analyze and get recommendations
analyzer = ComparisonAnalyzer(...)
report = analyzer.analyze_evaluation(session_id)
print(f"Recommended: {report.recommended_config}")
```

See `product/GUIDE-configuration-comparison.md` for complete documentation.

## Troubleshooting

### Bot Not Responding

1. Check container logs: `docker-compose logs -f crewai-app`
2. Verify environment variables in `.env`
3. Test API connectivity with verification scripts
4. Ensure bot token is valid

### Google Drive Issues

1. Verify credentials file exists at `credentials/token.json`
2. Check Google Drive API is enabled in Cloud Console
3. Ensure folder specified in `GOOGLE_DRIVE_FOLDER_NAME` exists
4. Test Drive connectivity: `docker-compose exec crewai-app python scripts/test_google_drive.py`

### CrewAI Errors

1. Verify LLM API key and endpoint in `.env`
2. Check Hierarchical Process configuration
3. Review verbose output in logs
4. Ensure tool functions are properly decorated

### Docker Issues

```bash
# Remove all containers and rebuild
docker-compose down -v
docker-compose build --no-cache
docker-compose up -d
```

## Performance Notes

For detailed performance metrics and response times, see [PROGRESS.md - Performance Metrics](PROGRESS.md#performance-metrics).

**Quick Summary:**
- Simple queries: ~5-10 seconds
- Meal planning: ~3-5 minutes (long operation)

## License

This project is for personal/educational use.

## Credits

- Built with [CrewAI](https://www.crewai.com/)
- Powered by [DeepSeek](https://www.deepseek.com/)
- Telegram integration via [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot)
- Data persistence via Google Drive API
