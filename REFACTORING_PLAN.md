# MealBuddy DRY Refactoring Plan

**Created**: 2025-11-23
**Updated**: 2025-11-23 (Added documentation organization rules)
**Status**: 📋 Ready for Review
**Estimated Effort**: 9-13 hours total (includes new documentation organization task)

---

## Executive Summary

This refactoring plan addresses DRY (Don't Repeat Yourself) violations across four key areas of the MealBuddy project:
1. Application Code (meal_buddy/src/)
2. Test Code (meal_buddy/tests/)
3. System/Design Documentation (product/*.md)
4. Project/Product Documentation (root *.md files)

The plan identifies **12 major refactoring tasks** prioritized by impact and effort, with specific file locations and line numbers for all duplication instances.

**Note**: This plan now incorporates the new **Documentation Organization Rules** defined in CLAUDE.md, which establish clear naming conventions (DESIGN-*, GUIDE-*, PLAN-*) for all documentation files.

---

## 📄 AREA 0: Documentation Organization (NEW)

### Task 0.1: Rename Documentation Files Per New Conventions (HIGH PRIORITY)

**Priority**: High
**Effort**: 30-45 minutes
**Impact**: Clear documentation taxonomy, consistent naming

**Problem**:
Documentation files in `product/` don't follow the new naming conventions defined in CLAUDE.md. This makes it unclear at a glance whether a document is a technical design, user guide, or implementation plan.

**New Naming Conventions** (per CLAUDE.md):
- **DESIGN-*.md**: Technical reference documentation (how the system works)
- **GUIDE-*.md**: User/integration documentation (how to use the system)
- **PLAN-*.md**: Implementation plans and roadmaps
- **STATUS-*.md**: Status tracking (or append to PROGRESS.md)

**Files to Rename**:

| Current Name | New Name | Category |
|--------------|----------|----------|
| `product/architecture.md` | `product/DESIGN-architecture.md` | Technical reference |
| `product/requirements.md` | `product/GUIDE-requirements.md` | User guide |
| `product/milestone-2-testing-framework.md` | `product/DESIGN-milestone-2-framework.md` | Technical reference |
| `product/milestone-2-impl-plan.md` | `product/PLAN-milestone-2.md` | Implementation plan |
| `product/milestone-3-production-ready.md` | `product/PLAN-milestone-3.md` | Implementation plan |
| `product/configuration-comparison-design.md` | `product/DESIGN-configuration-comparison.md` | Technical reference |
| `product/configuration-comparison-usage-guide.md` | `product/GUIDE-configuration-comparison.md` | User guide |

**Solution**:
1. Use `git mv` to rename files (preserves history)
2. Update all internal links in documentation
3. Update CLAUDE.md references
4. Update PROGRESS.md references
5. Search codebase for any hardcoded references to old filenames

**Commands**:
```bash
# Rename files
git mv product/architecture.md product/DESIGN-architecture.md
git mv product/requirements.md product/GUIDE-requirements.md
git mv product/milestone-2-testing-framework.md product/DESIGN-milestone-2-framework.md
git mv product/milestone-2-impl-plan.md product/PLAN-milestone-2.md
git mv product/milestone-3-production-ready.md product/PLAN-milestone-3.md
git mv product/configuration-comparison-design.md product/DESIGN-configuration-comparison.md
git mv product/configuration-comparison-usage-guide.md product/GUIDE-configuration-comparison.md

# Find and update all references
grep -r "architecture.md" --include="*.md" .
grep -r "requirements.md" --include="*.md" .
grep -r "milestone-2-testing-framework.md" --include="*.md" .
grep -r "milestone-2-impl-plan.md" --include="*.md" .
grep -r "configuration-comparison-design.md" --include="*.md" .
grep -r "configuration-comparison-usage-guide.md" --include="*.md" .
```

**Files to Update After Rename**:
- 📝 UPDATE: `CLAUDE.md` (update all product/ doc references)
- 📝 UPDATE: `PROGRESS.md` (update all product/ doc references)
- 📝 UPDATE: `POST_MVP_ENHANCEMENTS.md` (update references if any)
- 📝 UPDATE: All files in `product/` (update cross-references)
- 📝 UPDATE: `REFACTORING_PLAN.md` (this file - update task references)

**Benefits**:
- Clear purpose visible from filename
- Easier to find relevant documentation
- Consistent with CLAUDE.md conventions
- Better organization for future growth

---

## 🎯 AREA 1: Application Code

### Task 1.1: Extract Default Data Structures (CRITICAL)

**Priority**: Critical
**Effort**: 1-1.5 hours
**Impact**: Eliminates 62 lines of 100% duplication

**Problem**:
The `_get_default_data()` method is duplicated identically in two storage services:
- `meal_buddy/src/meal_buddy/storage/google_drive_service.py` (lines 301-362)
- `meal_buddy/src/meal_buddy/storage/local_filesystem_service.py` (lines 232-293)

Both methods return identical default JSON structures for:
- `family_profile.json` (52 lines of structure)
- `meal_plans.json` (3 fields)
- `conversation_history.json` (2 fields with metadata)
- `cooking_feedback.json` (3 fields with stats)

**Solution**:
1. Create new file: `meal_buddy/src/meal_buddy/storage/default_schemas.py`
2. Extract the `get_default_data(file_path: str) -> Dict[str, Any]` function
3. Update both GoogleDriveService and LocalFileSystemService to import and use it
4. Add unit tests for the new module

**Files to Modify**:
- ✨ CREATE: `meal_buddy/src/meal_buddy/storage/default_schemas.py`
- 📝 UPDATE: `google_drive_service.py` (remove _get_default_data, import from default_schemas)
- 📝 UPDATE: `local_filesystem_service.py` (remove _get_default_data, import from default_schemas)
- ✨ CREATE: `meal_buddy/tests/test_default_schemas.py` (unit tests)

---

### Task 1.2: Create Constants Module for File Names (HIGH PRIORITY)

**Priority**: High
**Effort**: 30-45 minutes
**Impact**: Centralizes 12+ hard-coded string occurrences

**Problem**:
File names are repeated throughout `ChatDataManager`:
- `"family_profile.json"` appears 3 times (lines 170, 184, 225)
- `"meal_plans.json"` appears 3 times (lines 238, 297, 344)
- `"conversation_history.json"` appears 2 times (lines 359, 415)
- `"cooking_feedback.json"` appears 4 times (lines 452, 525-529)

**Solution**:
1. Create new file: `meal_buddy/src/meal_buddy/storage/constants.py`
2. Define constants:
   ```python
   FAMILY_PROFILE_FILE = "family_profile.json"
   MEAL_PLANS_FILE = "meal_plans.json"
   CONVERSATION_HISTORY_FILE = "conversation_history.json"
   COOKING_FEEDBACK_FILE = "cooking_feedback.json"
   ```
3. Update ChatDataManager to import and use these constants
4. Update default_schemas.py to use these constants

**Files to Modify**:
- ✨ CREATE: `meal_buddy/src/meal_buddy/storage/constants.py`
- 📝 UPDATE: `chat_data_manager.py` (replace all hard-coded file names)
- 📝 UPDATE: `default_schemas.py` (use constants for file name matching)
- 📝 UPDATE: Any other files using these file names

---

## 🧪 AREA 2: Test Code

### Task 2.1: Create pytest conftest.py (CRITICAL)

**Priority**: Critical
**Effort**: 30 minutes
**Impact**: Eliminates 76 lines (4 lines × 19 files) of boilerplate

**Problem**:
**19 test files** contain identical `sys.path.insert()` boilerplate:
```python
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
```

**Affected Files**:
1. `test_chat_data_manager.py` (line 7)
2. `test_google_drive_service.py` (line 11)
3. `test_mealbuddy_tools.py` (line 7)
4. `test_local_filesystem_service.py` (line 13)
5. `run_tests.py` (line 13)
6. `scenario_tests/test_smoke.py` (line 10)
7. `scenario_tests/test_harness.py` (line 18)
8. `scenario_tests/run_scenario.py` (line 40)
9. `scenario_tests/run_tests.py` (line 13)
10-19. All files in `scenario_tests/unit_tests/` and `scenario_tests/demos/`

**Solution**:
Create `meal_buddy/tests/conftest.py` (pytest automatically loads this):
```python
"""Pytest configuration and shared fixtures."""
import sys
import os

# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
```

Then remove the 4-line boilerplate from all 19 files.

**Alternative Solution** (Better long-term):
Create proper Python packaging with `pyproject.toml` or `setup.py` to make the package properly importable, eliminating the need for sys.path manipulation entirely.

**Files to Modify**:
- ✨ CREATE: `meal_buddy/tests/conftest.py`
- 📝 UPDATE: Remove sys.path.insert from all 19 test files listed above

---

### Task 2.2: Create Shared Test Fixtures (HIGH PRIORITY)

**Priority**: High
**Effort**: 1-1.5 hours
**Impact**: Cleaner tests, easier maintenance

**Problem**:
Mock setup patterns are repeated in 3+ files, particularly for GoogleDriveService:
```python
with patch('meal_buddy.storage.google_drive_service.Credentials') as mock_creds, \
     patch('meal_buddy.storage.google_drive_service.build') as mock_build:
```

**Affected Files**:
- `test_google_drive_service.py` (lines 22-28, setUp method)
- `test_mealbuddy_tools.py` (lines 25-42, multiple tests)
- `test_chat_data_manager.py` (similar pattern)

**Solution**:
Add to `meal_buddy/tests/conftest.py` (or create separate `fixtures.py`):
```python
import pytest
from unittest.mock import patch, MagicMock

@pytest.fixture
def mock_google_drive_service():
    """Mock GoogleDriveService with all dependencies."""
    with patch('meal_buddy.storage.google_drive_service.Credentials') as mock_creds, \
         patch('meal_buddy.storage.google_drive_service.build') as mock_build:

        mock_creds.from_authorized_user_file.return_value = MagicMock()
        mock_service = MagicMock()
        mock_build.return_value = mock_service

        yield {
            'credentials': mock_creds,
            'service': mock_service,
            'build': mock_build
        }

@pytest.fixture
def mock_local_filesystem_service():
    """Mock LocalFileSystemService."""
    # Similar pattern
    pass

@pytest.fixture
def sample_chat_id():
    """Standard test chat ID."""
    return "test_chat_123"
```

**Files to Modify**:
- 📝 UPDATE: `conftest.py` (add fixtures)
- 📝 UPDATE: `test_google_drive_service.py` (use fixtures)
- 📝 UPDATE: `test_mealbuddy_tools.py` (use fixtures)
- 📝 UPDATE: `test_chat_data_manager.py` (use fixtures)

---

### Task 2.3: Create Shared Test Data Module (LOW PRIORITY)

**Priority**: Low
**Effort**: 45 minutes
**Impact**: Consistent test data across all tests

**Problem**:
Test data structures are duplicated across multiple test files:
- Mock family profiles appear in multiple places
- Test meal plan structures duplicated
- Similar test user data (user_123, test_user, etc.)

**Solution**:
Create `meal_buddy/tests/test_data.py`:
```python
"""Shared test data for all test suites."""

MOCK_FAMILY_PROFILE = {
    "family_id": "test_family_001",
    "members": [
        {
            "user_id": "user_123",
            "username": "test_user",
            "dietary_restrictions": ["no peanuts", "seafood allergy"],
            "preferences": ["likes spicy food"]
        }
    ],
    "eating_habits": {
        "meals_per_day": 3,
        "cooking_frequency": "daily"
    }
}

MOCK_MEAL_PLAN = {
    "plan_id": "plan_001",
    "week_of": "2025-11-23",
    "meals": [...]
}

MOCK_COOKING_FEEDBACK = {
    "feedback_id": "feedback_001",
    "meal_name": "Tomato Scrambled Eggs",
    "feedback": "A bit too salty",
    "timestamp": "2025-11-23T12:00:00Z"
}

# More shared test data...
```

**Files to Modify**:
- ✨ CREATE: `meal_buddy/tests/test_data.py`
- 📝 UPDATE: All test files that use duplicated test data

---

## 📚 AREA 3: System/Design Documentation

### Task 3.1: Consolidate Test Framework Documentation (HIGH PRIORITY)

**Priority**: High
**Effort**: 1.5-2 hours
**Impact**: Clear separation of concerns, no contradictions

**Prerequisites**: Task 0.1 must be completed first (file renaming)

**Problem**:
Milestone 2 testing framework is documented in 3 files with significant overlap:

1. **`product/DESIGN-milestone-2-framework.md`** (formerly milestone-2-testing-framework.md) (150+ lines)
   - Overview of testing framework
   - Test scenario categories
   - Success criteria
   - Component architecture

2. **`product/PLAN-milestone-2.md`** (formerly milestone-2-impl-plan.md) (150+ lines)
   - Day-by-day implementation plan
   - Also describes test scenario categories (duplication!)
   - Also describes success criteria (duplication!)

3. **`product/DESIGN-configuration-comparison.md`** (formerly configuration-comparison-design.md) (150+ lines)
   - Day 5+10 configuration comparison framework
   - Overlaps with test framework architecture

**Specific Contradictions**:
- `PLAN-milestone-2.md` says "Status: 📋 In Progress (Days 1-5 Complete)"
- `DESIGN-milestone-2-framework.md` says "Status: 📋 Planned"

**Solution**:

**A. Update `product/DESIGN-milestone-2-framework.md`**:
- Keep as high-level overview only (technical design)
- Section 1: Goals and objectives
- Section 2: Framework architecture (brief)
- Section 3: Link to PLAN-milestone-2 for implementation details
- Section 4: Link to DESIGN-configuration-comparison for Day 5+10
- Update status to reflect current reality

**B. Update `product/PLAN-milestone-2.md`**:
- Remove duplicated test scenario descriptions
- Add reference: "See DESIGN-milestone-2-framework.md for technical overview"
- Focus ONLY on day-by-day implementation steps
- Remove success criteria (link to framework doc)
- Keep status up-to-date

**C. Update `product/DESIGN-configuration-comparison.md`**:
- Keep as standalone design doc (good as-is)
- Add cross-reference to milestone-2 docs at top
- Add note: "This design was implemented as part of Milestone 2 Days 5+10"

**Files to Modify**:
- 📝 UPDATE: `product/DESIGN-milestone-2-framework.md` (renamed from milestone-2-testing-framework.md)
- 📝 UPDATE: `product/PLAN-milestone-2.md` (renamed from milestone-2-impl-plan.md)
- 📝 UPDATE: `product/DESIGN-configuration-comparison.md` (renamed from configuration-comparison-design.md)

---

### Task 3.2: Establish Architecture Single Source of Truth (MEDIUM PRIORITY)

**Priority**: Medium
**Effort**: 1 hour
**Impact**: Updates need only 1 place

**Prerequisites**: Task 0.1 must be completed first (file renaming)

**Problem**:
Architecture diagrams and component descriptions appear in 3 places:

1. **`CLAUDE.md`** (lines 68-102) - Full architecture section
   - Agent hierarchy diagram
   - Key components
   - Data storage explanation
   - 4 data files enumeration

2. **`product/DESIGN-architecture.md`** (formerly architecture.md) (lines 1-85) - Most detailed version
   - Complete system architecture
   - Data models
   - Agent design details

3. **`PROGRESS.md`** (lines 167-191) - Summary version
   - Architecture overview
   - Component list

**Solution**:

**A. `product/DESIGN-architecture.md`** (Single Source of Truth):
- Keep as the most detailed, authoritative architecture document
- All architecture details live here
- Update with any architecture changes

**B. `CLAUDE.md`** (Brief Summary):
- Replace detailed architecture section with:
  ```markdown
  ## Architecture

  MealBuddy uses CrewAI's Hierarchical Process with a single MealBuddy Agent and 6 specialized tools.

  For complete architecture details, see [product/DESIGN-architecture.md](product/DESIGN-architecture.md).

  **Quick Summary**:
  - **Agent**: Single MealBuddy agent with 6 tools
  - **Storage**: Google Drive (JSON-based, chat_id isolation)
  - **Data Files**: 4 per family (profile, meal plans, conversation history, feedback)
  ```

**C. `PROGRESS.md`** (Reference Only):
- Replace architecture section with:
  ```markdown
  ## Architecture

  See [product/DESIGN-architecture.md](product/DESIGN-architecture.md) for complete system architecture.

  Key decisions made during MVP:
  - Adopted CrewAI Hierarchical Process
  - Chose Google Drive for data persistence
  - Implemented chat_id-based data isolation
  ```

**Files to Modify**:
- 📝 UPDATE: `CLAUDE.md` (simplify architecture section, add link)
- 📝 UPDATE: `PROGRESS.md` (replace with reference)
- 📝 REVIEW: `product/DESIGN-architecture.md` (renamed from architecture.md, ensure it's current and complete)

---

## 📖 AREA 4: Project/Product Documentation

### Task 4.1: Centralize Status Information (MEDIUM PRIORITY)

**Priority**: Medium
**Effort**: 45 minutes
**Impact**: No more contradictory status information

**Problem**:
Development status appears in 4+ places with inconsistencies:

**Current Status Statements**:
- `CLAUDE.md` (line 57): "Status: ✅ MVP Complete (2025-11-03)"
- `CLAUDE.md` (line 405): "Current Development Status: Milestone 2 (Testing Framework) in progress - Days 1-5 complete"
- `PROGRESS.md` (lines 3-8): "Achievement Date: 2025-11-03"
- `POST_MVP_ENHANCEMENTS.md` (line 4): Has status field
- `milestone-2-impl-plan.md` (lines 5-6): "Status: 📋 In Progress (Days 1-5 Complete)"
- `milestone-2-testing-framework.md`: "Status: 📋 Planned" ← **CONTRADICTION!**

**Solution**:

**A. Establish `PROGRESS.md` as Single Source of Truth**:
```markdown
# MealBuddy Development Progress

## Current Status (Last Updated: 2025-11-23)

| Milestone | Status | Completion Date | Progress |
|-----------|--------|-----------------|----------|
| MVP | ✅ Complete | 2025-11-03 | 100% |
| Milestone 2 (Testing) | 🚧 In Progress | - | 50% (Days 1-5 done) |
| Milestone 3 (Production) | 📋 Planned | - | 0% |

### Latest Updates
- 2025-11-23: Milestone 2 Days 1-5 complete (Configuration Comparison Framework)
- 2025-11-03: MVP launched and tested
```

**B. Update All Other Files**:

**`CLAUDE.md`**:
```markdown
**Status**: See [PROGRESS.md](PROGRESS.md) for current development status.

**Latest**: ✅ MVP Complete | 🚧 Milestone 2 Testing Framework (50%)
```

**`POST_MVP_ENHANCEMENTS.md`**:
```markdown
Status: See [PROGRESS.md](../PROGRESS.md) for current implementation status.
```

**`milestone-2-*.md`**:
```markdown
**Status**: 🚧 In Progress (Days 1-5 Complete) - See [PROGRESS.md](../../PROGRESS.md)
```

**Files to Modify**:
- 📝 UPDATE: `PROGRESS.md` (add structured status table)
- 📝 UPDATE: `CLAUDE.md` (replace status with link)
- 📝 UPDATE: `POST_MVP_ENHANCEMENTS.md` (link to PROGRESS.md)
- 📝 UPDATE: `product/milestone-2-impl-plan.md` (link to PROGRESS.md)
- 📝 UPDATE: `product/milestone-2-testing-framework.md` (fix contradictory status)

---

### Task 4.2: Consolidate Setup Instructions (MEDIUM PRIORITY)

**Priority**: Medium
**Effort**: 1 hour
**Impact**: One definitive setup guide

**Problem**:
Setup and prerequisite information is fragmented across multiple files:
- `CLAUDE.md` (lines 147-215) - Complete setup guide
- `credentials/README.md` - OAuth setup (not analyzed but mentioned)
- Potentially duplicated in other docs

**Common Elements Repeated**:
- Prerequisites list (Docker, Telegram, DeepSeek, Google Cloud)
- Environment variable configuration
- OAuth 2.0 setup steps
- Test running instructions

**Solution**:

**A. Make `CLAUDE.md` the Definitive Setup Guide**:
- Add heading anchors to all setup sections:
  ```markdown
  ## Setup Instructions {#setup}

  ### Prerequisites {#prerequisites}

  ### 1. Get a Telegram Bot Token {#telegram-setup}

  ### 2. Get DeepSeek API Key {#deepseek-setup}

  ### 3. Set Up Google Drive API {#google-drive-setup}

  ### 4. Configure Environment {#env-config}

  ### 5. Build and Run {#build-run}
  ```

**B. Update Other Files to Link**:

**`credentials/README.md`**:
```markdown
# Google Drive OAuth Setup

This directory contains Google Drive API credentials for MealBuddy.

For complete setup instructions, see [CLAUDE.md#google-drive-setup](../CLAUDE.md#google-drive-setup).

## Quick Reference
[Keep only OAuth-specific technical details here]
```

**Any other docs with setup info**: Replace with links like:
```markdown
See [Setup Instructions](../CLAUDE.md#setup) for complete setup guide.
```

**Files to Modify**:
- 📝 UPDATE: `CLAUDE.md` (add heading anchors)
- 📝 UPDATE: `credentials/README.md` (link to CLAUDE.md)
- 📝 REVIEW: Other docs for duplicated setup instructions

---

### Task 4.3: Create Docker Commands Quick Reference (LOW PRIORITY)

**Priority**: Low
**Effort**: 30 minutes
**Impact**: Easier to find commands

**Problem**:
Docker command examples are repeated dozens of times across:
- `CLAUDE.md` (lines 17-44, 275-343)
- `PROGRESS.md` (lines 195-200)
- Various test documentation

**Examples Repeated**:
- `docker-compose exec crewai-app python ...` (dozens of times)
- `docker-compose build` / `docker-compose up -d`
- Test running commands

**Solution**:

**A. Create Quick Reference Section in `CLAUDE.md`**:
```markdown
## Docker Commands Quick Reference {#docker-commands}

### Container Management
| Task | Command |
|------|---------|
| Build container | `docker-compose build` |
| Start container | `docker-compose up -d` |
| Stop container | `docker-compose down` |
| View logs | `docker-compose logs -f crewai-app` |
| Access shell | `docker-compose exec crewai-app bash` |

### Running the Bot
```bash
docker-compose exec crewai-app python -m meal_buddy.src.meal_buddy.telegram_bot
```

### Running Tests
```bash
# All unit tests
docker-compose exec crewai-app python meal_buddy/tests/run_tests.py

# Specific test file
docker-compose exec crewai-app python -m pytest meal_buddy/tests/test_NAME.py -v

# Scenario tests
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py --list
```

### Common Scripts
```bash
# Test Google Drive
docker-compose exec crewai-app python scripts/test_google_drive.py

# Test DeepSeek
docker-compose exec crewai-app python scripts/test_deepseek.py

# Test CrewAI
docker-compose exec crewai-app python scripts/test_crew.py
```
```

**B. Replace Duplicates with Links**:
Throughout documentation, replace verbose command lists with:
```markdown
See [Docker Commands Quick Reference](../CLAUDE.md#docker-commands) for all commands.
```

**Files to Modify**:
- 📝 UPDATE: `CLAUDE.md` (add Quick Reference section)
- 📝 UPDATE: `PROGRESS.md` (remove duplicates, link to Quick Reference)
- 📝 UPDATE: Test documentation (link instead of duplicating)

---

### Task 4.4: Consolidate Performance Metrics (LOW PRIORITY)

**Priority**: Low
**Effort**: 15 minutes
**Impact**: Single location for performance data

**Problem**:
Response time metrics appear in 2 places with identical content:

1. `CLAUDE.md` (lines 487-498) - Performance Notes section
2. `PROGRESS.md` (lines 130-142) - Performance Metrics section

**Content**: Nearly identical, listing:
- Simple queries: ~5-10 seconds
- Profile updates: ~8 seconds
- Cooking instructions: ~10 seconds
- Meal planning: ~3-5 minutes
- API stability notes

**Solution**:

**A. Keep in `PROGRESS.md`** (as historical record):
```markdown
## Performance Metrics (MVP Baseline - 2025-11-03)

| Operation | Response Time | Notes |
|-----------|---------------|-------|
| Simple queries | 5-10 seconds | Good |
| Profile updates | ~8 seconds | Acceptable |
| Cooking instructions | ~10 seconds | Acceptable |
| Meal planning | 3-5 minutes | Consider async notification |

**API Stability**:
- Google Drive API: Stable and reliable
- DeepSeek LLM: Consistent performance
- Telegram Bot API: Stable
```

**B. Update `CLAUDE.md`**:
```markdown
## Performance

For performance metrics and benchmarks, see [PROGRESS.md](PROGRESS.md#performance-metrics).

**Note**: Meal planning operations take 3-5 minutes. Consider adding an immediate acknowledgment message.
```

**Files to Modify**:
- 📝 UPDATE: `CLAUDE.md` (replace with link)
- 📝 UPDATE: `PROGRESS.md` (keep as single source, format as table)

---

## 📊 Execution Strategy

### Phase 0: Documentation Organization (30-45 minutes)
**Impact**: Establishes clear documentation taxonomy for all subsequent work

- [ ] **Task 0.1**: Rename documentation files per new conventions

**Deliverables**:
- 7 renamed files in `product/` directory (using git mv)
- Updated cross-references in all documentation

**Why first?**: Tasks 3.1 and 3.2 depend on this renaming being completed first.

---

### Phase 1: Critical Fixes (2-3 hours)
**Impact**: Highest duplication elimination

- [ ] **Task 2.1**: Create `conftest.py` - eliminates 76 lines (19 files)
- [ ] **Task 1.1**: Extract `default_schemas.py` - eliminates 62-line duplication

**Deliverables**:
- `meal_buddy/tests/conftest.py`
- `meal_buddy/src/meal_buddy/storage/default_schemas.py`
- Updates to 21 files total

---

### Phase 2: High Priority (3-4 hours)
**Impact**: Centralization and maintainability

- [ ] **Task 1.2**: Create `constants.py` for file names
- [ ] **Task 3.1**: Consolidate test framework documentation (requires Phase 0 completion)
- [ ] **Task 2.2**: Create `fixtures.py` for test mocks

**Deliverables**:
- `meal_buddy/src/meal_buddy/storage/constants.py`
- Updated milestone-2 documentation (3 files with new names)
- Enhanced `conftest.py` with fixtures

---

### Phase 3: Medium Priority (2-3 hours)
**Impact**: Documentation clarity and consistency

- [ ] **Task 3.2**: Architecture doc consolidation (requires Phase 0 completion)
- [ ] **Task 4.1**: Status information centralization
- [ ] **Task 4.2**: Setup instructions consolidation

**Deliverables**:
- Simplified `CLAUDE.md` with links
- Enhanced `PROGRESS.md` with status table
- Cross-referenced documentation with new file names

---

### Phase 4: Low Priority (1-2 hours)
**Impact**: Polish and convenience

- [ ] **Task 2.3**: Create `test_data.py`
- [ ] **Task 4.3**: Docker commands quick reference
- [ ] **Task 4.4**: Performance metrics consolidation

**Deliverables**:
- `meal_buddy/tests/test_data.py`
- Docker quick reference section
- Consolidated performance metrics

---

## 🎁 Expected Benefits

### Code Quality
- **Maintainability**: Changes in 1 place instead of 10+
- **Consistency**: No more contradictory implementations
- **Testing**: Cleaner, more maintainable test code
- **Reliability**: Single source of truth reduces bugs

### Documentation Quality
- **Clear Taxonomy**: Purpose-based naming (DESIGN-*, GUIDE-*, PLAN-*) makes intent obvious
- **Onboarding**: New developers find information faster with consistent naming
- **Clarity**: Clear single sources of truth for all documentation
- **Maintenance**: Updates in 1 place, not 5
- **Accuracy**: No more contradictory information
- **Discoverability**: Documentation type visible in filename

### Metrics
- **Lines Eliminated**: ~150+ lines of duplicated code
- **Files Simplified**: 25+ files cleaned up
- **Documentation Files Renamed**: 7 files with clear purpose-based naming
- **Maintenance Points**: Reduced from ~40 to ~15 critical locations
- **Documentation Consistency**: 100% (currently ~60%)
- **Documentation Organization**: Clear taxonomy following CLAUDE.md rules

---

## 📝 Notes for Execution

### Pre-Execution Checklist
- [ ] Commit all current changes to git
- [ ] Create a new branch: `refactoring/dry-principle`
- [ ] Ensure all tests pass before starting
- [ ] Have backup of current working state

### During Execution
- [ ] **START WITH PHASE 0** - Documentation organization must be done first
- [ ] Execute phases sequentially (don't skip ahead)
- [ ] After Phase 0, verify all documentation links are updated
- [ ] Run tests after each code task to ensure nothing breaks
- [ ] Commit after each completed task with clear message
- [ ] Update this document with completion checkmarks

### Documentation Organization Rules Reference
This refactoring plan follows the documentation organization rules defined in `CLAUDE.md`:
- **DESIGN-*.md**: Technical reference (how the system works)
- **GUIDE-*.md**: User/integration docs (how to use)
- **PLAN-*.md**: Implementation plans and roadmaps
- **README.md**: In-context directory documentation

See CLAUDE.md "Documentation Organization" section for complete rules.

### Post-Execution Checklist
- [ ] Run full test suite
- [ ] Verify all documentation links work
- [ ] Review all modified files for consistency
- [ ] Update `PROGRESS.md` with refactoring completion
- [ ] Create PR with summary of changes

---

## 🔧 Testing Strategy

After each phase, run:

```bash
# Unit tests
docker-compose exec crewai-app python meal_buddy/tests/run_tests.py

# Scenario tests
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_tests.py

# Verify imports work
docker-compose exec crewai-app python -c "from meal_buddy.storage.default_schemas import get_default_data; print('OK')"
docker-compose exec crewai-app python -c "from meal_buddy.storage.constants import FAMILY_PROFILE_FILE; print('OK')"
```

---

## 📚 Reference Links

- **DRY Principle**: https://en.wikipedia.org/wiki/Don%27t_repeat_yourself
- **Pytest Fixtures**: https://docs.pytest.org/en/stable/fixture.html
- **Python Project Structure**: https://docs.python-guide.org/writing/structure/

---

## 🤝 Review Checklist

Before starting execution, review this plan for:
- [ ] Completeness: All duplication instances identified?
- [ ] Prioritization: Do priorities make sense?
- [ ] Feasibility: Are time estimates reasonable?
- [ ] Risks: Any breaking changes to consider?
- [ ] Testing: Is testing strategy adequate?

---

**Ready to begin? Start with Phase 1 in a new session.**
