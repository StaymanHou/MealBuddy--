# MealBuddy Scripts

This directory contains setup and verification scripts for the MealBuddy project.

**For complete setup instructions**, see [README.md - Setup Instructions](../README.md#-setup-instructions) in the project root.

## Setup Scripts

### `setup_oauth.py`

**Purpose**: Initialize Google Drive OAuth 2.0 authentication for containerized environments.

**Usage**:
```bash
docker-compose exec crewai-app python scripts/setup_oauth.py
```

**What it does**:
- Guides you through OAuth 2.0 authentication flow
- Generates `credentials/token.json` for Drive API access
- Designed for Docker environments (manual auth code flow)

**Prerequisites**:
- `credentials/credentials.json` must exist (download from Google Cloud Console)
- Google Drive API enabled in your GCP project

---

## Verification Scripts

These scripts verify that each component of the tech stack is working correctly.

### `test_google_drive.py`

**Purpose**: Verify Google Drive API connection and basic CRUD operations.

**Usage**:
```bash
docker-compose exec crewai-app python scripts/test_google_drive.py
```

**What it tests**:
- ✅ Drive API authentication (OAuth 2.0)
- ✅ Folder creation
- ✅ File upload (JSON)
- ✅ File download (JSON)
- ✅ File deletion
- ✅ Cleanup

**Expected output**: All operations should succeed with green checkmarks.

---

### `test_deepseek.py`

**Purpose**: Verify DeepSeek LLM API connection and OpenAI compatibility.

**Usage**:
```bash
docker-compose exec crewai-app python scripts/test_deepseek.py
```

**What it tests**:
- ✅ API authentication
- ✅ Simple greeting (basic response)
- ✅ Context understanding (conversation continuity)
- ✅ JSON format generation (structured output)
- ✅ Model listing (optional)

**Expected output**: All 3 main tests should pass with token usage stats.

---

### `test_crewai_hierarchical.py`

**Purpose**: Verify CrewAI Hierarchical Process with Manager + Worker delegation and tool calling.

**Usage**:
```bash
docker-compose exec crewai-app python scripts/test_crewai_hierarchical.py
```

**What it tests**:
- ✅ Tool calling mechanism (direct tool invocation)
- ✅ Manager Agent creation
- ✅ Worker Agent creation with tools
- ✅ Hierarchical Process execution
- ✅ Task delegation from Manager to Worker
- ✅ Tool usage by Worker Agent
- ✅ Response generation and integration

**Expected output**: Both tool test and hierarchical test should pass with detailed execution traces.

---

### `test_bot_startup.py`

**Purpose**: Validate bot configuration without actually running it. Fast pre-flight checks with no LLM API calls.

**Usage**:
```bash
docker-compose exec crewai-app python scripts/test_bot_startup.py
```

**What it tests**:
- ✅ Environment variables (TELEGRAM_BOT_TOKEN, OPENAI_API_KEY)
- ✅ Google Drive credentials (credentials/token.json)
- ✅ Bot module imports (telegram_bot, crew_factory)
- ✅ ChatDataManager initialization
- ✅ Crew Factory creation

**Expected output**: All 5 tests should pass with green checkmarks.

**When to use**: Run before starting the bot to ensure configuration is correct. Fast validation with no API costs.

---

### `test_crew.py`

**Purpose**: Comprehensive end-to-end testing of MealBuddy crew with real LLM interactions.

**Usage**:
```bash
docker-compose exec crewai-app python scripts/test_crew.py
```

**What it tests**:
- ✅ Test 1: Profile query ("我们家有什么饮食偏好？")
- ✅ Test 2: Meal planning ("帮我规划一下这周的食谱")
- ✅ Test 3: Cooking instructions ("番茄炒蛋怎么做？")
- ✅ Test 4: Casual chat ("今天天气真好啊")

**Expected output**: All 4 tests should complete with LLM responses.

**When to use**: Manual testing of all major features. Note: This makes real LLM API calls and will incur costs.

---

## Running All Tests

### Quick Validation (Fast, No API Costs)

```bash
# Validate bot configuration
docker-compose exec crewai-app python scripts/test_bot_startup.py
```

### Component Tests (Verify Tech Stack)

```bash
# Test 1: Google Drive
docker-compose exec crewai-app python scripts/test_google_drive.py

# Test 2: DeepSeek LLM
docker-compose exec crewai-app python scripts/test_deepseek.py

# Test 3: CrewAI Hierarchical
docker-compose exec crewai-app python scripts/test_crewai_hierarchical.py
```

All tests should pass with green checkmarks (✅) for Stage 0 to be considered complete.

### End-to-End Integration Test (With LLM API Calls)

```bash
# Comprehensive crew testing (4 scenarios)
docker-compose exec crewai-app python scripts/test_crew.py
```

**Note**: This makes real LLM API calls and will incur costs (~$0.01-0.05 per full run).

---

## Environment Requirements

All scripts require:
- Docker container running (`docker-compose up -d`)
- `.env` file configured with:
  - `OPENAI_API_KEY` (DeepSeek API key)
  - `OPENAI_API_BASE=https://api.deepseek.com`
  - `OPENAI_MODEL_NAME=deepseek-chat`
- `credentials/token.json` (for Google Drive tests)

---

## Troubleshooting

### Google Drive Test Fails

- Verify `credentials/token.json` exists
- Run `setup_oauth.py` to regenerate token
- Check Google Drive API is enabled

### DeepSeek Test Fails

- Verify `OPENAI_API_KEY` in `.env`
- Check API key is valid at https://platform.deepseek.com
- Ensure container restarted after updating `.env`

### CrewAI Test Fails

- Verify both DeepSeek API key and base URL are configured
- Check that LLM is properly initialized
- Review error messages for API issues

---

## Next Steps

After all Stage 0 tests pass, proceed to **Stage 1: Data Layer + Tool Layer Implementation**
