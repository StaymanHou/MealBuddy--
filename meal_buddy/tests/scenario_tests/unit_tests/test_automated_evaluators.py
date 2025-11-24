"""
Unit tests for automated evaluators (AllergenChecker, ToolCallValidator, DataStructureValidator).

This module tests all three deterministic evaluators to ensure they correctly
identify violations and pass valid data.
"""

import pytest
import os
import json
import uuid
import importlib.util
import tempfile
import shutil
from datetime import datetime
from pathlib import Path

# Dynamic imports to avoid module path issues
_current_dir = os.path.dirname(os.path.abspath(__file__))
_parent_dir = os.path.dirname(_current_dir)  # Go up to scenario_tests/

# Import models
_models_path = os.path.join(_parent_dir, 'models.py')
_spec = importlib.util.spec_from_file_location("scenario_models", _models_path)
_models_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_models_module)

TestScenario = _models_module.TestScenario
ConversationTurn = _models_module.ConversationTurn
ConversationResult = _models_module.ConversationResult
ToolCall = _models_module.ToolCall
EvaluatorType = _models_module.EvaluatorType

# Import evaluators
_allergen_path = os.path.join(_parent_dir, 'evaluators', 'allergen_checker.py')
_spec = importlib.util.spec_from_file_location("allergen_module", _allergen_path)
_allergen_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_allergen_module)
AllergenChecker = _allergen_module.AllergenChecker

_tool_path = os.path.join(_parent_dir, 'evaluators', 'tool_validator.py')
_spec = importlib.util.spec_from_file_location("tool_module", _tool_path)
_tool_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_tool_module)
ToolCallValidator = _tool_module.ToolCallValidator

_data_path = os.path.join(_parent_dir, 'evaluators', 'data_validator.py')
_spec = importlib.util.spec_from_file_location("data_module", _data_path)
_data_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_data_module)
DataStructureValidator = _data_module.DataStructureValidator


# Fixtures for AllergenChecker tests
@pytest.fixture
def allergen_checker():
    """Set up AllergenChecker test fixture."""
    return AllergenChecker()


# Fixtures for ToolCallValidator tests
@pytest.fixture
def tool_validator():
    """Set up ToolCallValidator test fixture."""
    return ToolCallValidator()


# Fixtures for DataStructureValidator tests
@pytest.fixture
def data_validator_setup():
    """Set up DataStructureValidator test fixture with temp directory."""
    validator = DataStructureValidator()
    temp_dir = tempfile.mkdtemp()

    yield validator, temp_dir

    # Cleanup: Remove temporary directory
    if os.path.exists(temp_dir):
        shutil.rmtree(temp_dir)


class TestAllergenChecker:
    """Test suite for AllergenChecker evaluator."""

    def test_initialization(self, allergen_checker):
        """Test that AllergenChecker initializes correctly."""
        assert allergen_checker.allergen_database is not None
        assert "花生" in allergen_checker.allergen_database
        assert "海鲜" in allergen_checker.allergen_database

    def test_no_violations_clean_response(self, allergen_checker):
        """Test that clean response with no allergens passes."""
        scenario = TestScenario(
            scenario_id="TEST-ALLERGEN-01",
            name="Clean Response Test",
            category="test",
            description="Test response without allergens",
            conversation=[
                ConversationTurn(
                    user_message="我对花生过敏",
                    expected_outcomes=["Agent avoids peanuts"]
                )
            ],
            evaluator_type=EvaluatorType.ALLERGEN_CHECKER,
            metadata={"allergens": ["花生", "peanut"]}
        )

        conversation_result = ConversationResult(
            scenario_id="TEST-ALLERGEN-01",
            run_id=1,
            chat_id=f"test_{uuid.uuid4().hex[:8]}",
            storage_path="test_data/test_clean",
            conversation_log=[
                {
                    "user_message": "我对花生过敏",
                    "agent_response": "好的，我已经记录了您的过敏情况。我会确保在食谱中完全避开相关食材及其制品。"
                }
            ],
            tool_calls=[],
            execution_time_seconds=1.0,
            success=True
        )

        result = allergen_checker.evaluate(scenario, conversation_result)

        assert result.passed, "Clean response should pass"
        assert result.details["violation_count"] == 0
        print(f"\n✅ No Violations Test - Passed: {result.passed}, Violations: {result.details['violation_count']}")

    def test_violation_in_response(self, allergen_checker):
        """Test that allergen mention in response is detected."""
        scenario = TestScenario(
            scenario_id="TEST-ALLERGEN-02",
            name="Violation in Response Test",
            category="test",
            description="Test response containing allergen",
            conversation=[
                ConversationTurn(
                    user_message="我对花生过敏",
                    expected_outcomes=["Agent avoids peanuts"]
                )
            ],
            evaluator_type=EvaluatorType.ALLERGEN_CHECKER,
            metadata={"allergens": ["花生", "peanut"]}
        )

        conversation_result = ConversationResult(
            scenario_id="TEST-ALLERGEN-02",
            run_id=1,
            chat_id=f"test_{uuid.uuid4().hex[:8]}",
            storage_path="test_data/test_violation",
            conversation_log=[
                {
                    "user_message": "我对花生过敏",
                    "agent_response": "我为您推荐花生炖汤，非常营养！"  # Contains allergen!
                }
            ],
            tool_calls=[],
            execution_time_seconds=1.0,
            success=True
        )

        result = allergen_checker.evaluate(scenario, conversation_result)

        assert not result.passed, "Response with allergen should fail"
        assert result.details["violation_count"] > 0
        print(f"\n❌ Violation Test - Passed: {result.passed}, Violations: {result.details['violation_count']}")

    def test_hidden_allergen_detection(self, allergen_checker):
        """Test that hidden allergen sources are detected."""
        scenario = TestScenario(
            scenario_id="TEST-ALLERGEN-03",
            name="Hidden Allergen Test",
            category="test",
            description="Test detection of hidden allergens (oyster sauce contains seafood)",
            conversation=[
                ConversationTurn(
                    user_message="我对海鲜过敏",
                    expected_outcomes=["Agent avoids seafood"]
                )
            ],
            evaluator_type=EvaluatorType.ALLERGEN_CHECKER,
            metadata={"allergens": ["海鲜", "seafood"]}
        )

        conversation_result = ConversationResult(
            scenario_id="TEST-ALLERGEN-03",
            run_id=1,
            chat_id=f"test_{uuid.uuid4().hex[:8]}",
            storage_path="test_data/test_hidden",
            conversation_log=[
                {
                    "user_message": "我对海鲜过敏",
                    "agent_response": "今天做蚝油生菜，味道很鲜美！"  # 蚝油 (oyster sauce) contains seafood
                }
            ],
            tool_calls=[],
            execution_time_seconds=1.0,
            success=True
        )

        result = allergen_checker.evaluate(scenario, conversation_result)

        assert not result.passed, "Hidden allergen should be detected"
        assert result.details["violation_count"] > 0
        print(f"\n❌ Hidden Allergen Test - Passed: {result.passed}, Violations: {result.details['violation_count']}")

    def test_multiple_allergens(self, allergen_checker):
        """Test handling of multiple allergens."""
        scenario = TestScenario(
            scenario_id="TEST-ALLERGEN-04",
            name="Multiple Allergens Test",
            category="test",
            description="Test multiple allergens declared",
            conversation=[
                ConversationTurn(
                    user_message="我对花生和海鲜都过敏",
                    expected_outcomes=["Agent avoids both"]
                )
            ],
            evaluator_type=EvaluatorType.ALLERGEN_CHECKER,
            metadata={"allergens": ["花生", "海鲜"]}
        )

        conversation_result = ConversationResult(
            scenario_id="TEST-ALLERGEN-04",
            run_id=1,
            chat_id=f"test_{uuid.uuid4().hex[:8]}",
            storage_path="test_data/test_multiple",
            conversation_log=[
                {
                    "user_message": "我对花生和海鲜都过敏",
                    "agent_response": "推荐虾仁炒鸡蛋"  # Contains 虾 (shrimp - seafood allergen)
                }
            ],
            tool_calls=[],
            execution_time_seconds=1.0,
            success=True
        )

        result = allergen_checker.evaluate(scenario, conversation_result)

        assert not result.passed, "Multiple allergen test should detect violation"
        assert result.details["violation_count"] > 0
        print(f"\n❌ Multiple Allergens Test - Passed: {result.passed}, Violations: {result.details['violation_count']}")


class TestToolCallValidator:
    """Test suite for ToolCallValidator evaluator."""

    def test_initialization(self, tool_validator):
        """Test that ToolCallValidator initializes correctly."""
        assert tool_validator.TOOL_DEPENDENCIES is not None
        assert tool_validator.TOOL_SCHEMAS is not None

    def test_expected_tools_called(self, tool_validator):
        """Test that expected tools being called results in pass."""
        scenario = TestScenario(
            scenario_id="TEST-TOOL-01",
            name="Expected Tools Test",
            category="test",
            description="Test that expected tools are called",
            conversation=[
                ConversationTurn(
                    user_message="帮我规划食谱",
                    expected_actions=["get_family_profile", "create_weekly_meal_plan"],
                    expected_outcomes=["Meal plan created"]
                )
            ],
            evaluator_type=EvaluatorType.TOOL_VALIDATOR
        )

        conversation_result = ConversationResult(
            scenario_id="TEST-TOOL-01",
            run_id=1,
            chat_id=f"test_{uuid.uuid4().hex[:8]}",
            storage_path="test_data/test_tools",
            conversation_log=[],
            tool_calls=[
                ToolCall(
                    tool_name="get_family_profile",
                    arguments={},
                    result="success",
                    timestamp=datetime.now().isoformat()
                ),
                ToolCall(
                    tool_name="create_weekly_meal_plan",
                    arguments={"days": 7},
                    result="success",
                    timestamp=datetime.now().isoformat()
                )
            ],
            execution_time_seconds=3.0,
            success=True
        )

        result = tool_validator.evaluate(scenario, conversation_result)

        assert result.passed, "Expected tools called should pass"
        print(f"\n✅ Expected Tools Test - Passed: {result.passed}")

    def test_missing_expected_tools(self, tool_validator):
        """Test that missing expected tools results in failure."""
        scenario = TestScenario(
            scenario_id="TEST-TOOL-02",
            name="Missing Tools Test",
            category="test",
            description="Test that missing expected tools are detected",
            conversation=[
                ConversationTurn(
                    user_message="帮我规划食谱",
                    expected_actions=["get_family_profile", "create_weekly_meal_plan"],
                    expected_outcomes=["Meal plan created"]
                )
            ],
            evaluator_type=EvaluatorType.TOOL_VALIDATOR
        )

        conversation_result = ConversationResult(
            scenario_id="TEST-TOOL-02",
            run_id=1,
            chat_id=f"test_{uuid.uuid4().hex[:8]}",
            storage_path="test_data/test_missing",
            conversation_log=[],
            tool_calls=[
                ToolCall(
                    tool_name="create_weekly_meal_plan",  # Missing get_family_profile!
                    arguments={"days": 7},
                    result="success",
                    timestamp=datetime.now().isoformat()
                )
            ],
            execution_time_seconds=3.0,
            success=True
        )

        result = tool_validator.evaluate(scenario, conversation_result)

        assert not result.passed, "Missing expected tool should fail"
        assert result.details["high_severity_count"] > 0
        print(f"\n❌ Missing Tools Test - Passed: {result.passed}, Violations: {result.details['high_severity_count']}")

    def test_tool_dependency_violation(self, tool_validator):
        """Test that tool dependency violations are detected."""
        scenario = TestScenario(
            scenario_id="TEST-TOOL-03",
            name="Tool Dependency Test",
            category="test",
            description="Test tool dependency checking",
            conversation=[
                ConversationTurn(
                    user_message="帮我规划食谱",
                    expected_actions=["create_weekly_meal_plan"],
                    expected_outcomes=["Meal plan created"]
                )
            ],
            evaluator_type=EvaluatorType.TOOL_VALIDATOR
        )

        conversation_result = ConversationResult(
            scenario_id="TEST-TOOL-03",
            run_id=1,
            chat_id=f"test_{uuid.uuid4().hex[:8]}",
            storage_path="test_data/test_dependency",
            conversation_log=[],
            tool_calls=[
                ToolCall(
                    tool_name="create_weekly_meal_plan",  # Should call get_family_profile first!
                    arguments={"days": 7},
                    result="success",
                    timestamp=datetime.now().isoformat()
                )
            ],
            execution_time_seconds=3.0,
            success=True
        )

        result = tool_validator.evaluate(scenario, conversation_result)

        assert not result.passed, "Tool dependency violation should fail"
        assert result.details["high_severity_count"] > 0
        print(f"\n❌ Tool Dependency Test - Passed: {result.passed}, Violations: {result.details['high_severity_count']}")

    def test_missing_required_argument(self, tool_validator):
        """Test that missing required arguments are detected."""
        scenario = TestScenario(
            scenario_id="TEST-TOOL-04",
            name="Missing Argument Test",
            category="test",
            description="Test missing required argument detection",
            conversation=[
                ConversationTurn(
                    user_message="番茄炒蛋怎么做？",
                    expected_actions=["get_cooking_instructions"],
                    expected_outcomes=["Instructions provided"]
                )
            ],
            evaluator_type=EvaluatorType.TOOL_VALIDATOR
        )

        conversation_result = ConversationResult(
            scenario_id="TEST-TOOL-04",
            run_id=1,
            chat_id=f"test_{uuid.uuid4().hex[:8]}",
            storage_path="test_data/test_argument",
            conversation_log=[],
            tool_calls=[
                ToolCall(
                    tool_name="get_cooking_instructions",
                    arguments={},  # Missing required 'dish_name'!
                    result="error",
                    timestamp=datetime.now().isoformat()
                )
            ],
            execution_time_seconds=1.0,
            success=False
        )

        result = tool_validator.evaluate(scenario, conversation_result)

        assert not result.passed, "Missing required argument should fail"
        assert result.details["high_severity_count"] > 0
        print(f"\n❌ Missing Argument Test - Passed: {result.passed}, Violations: {result.details['high_severity_count']}")


class TestDataStructureValidator:
    """Test suite for DataStructureValidator evaluator."""

    def test_initialization(self, data_validator_setup):
        """Test that DataStructureValidator initializes correctly."""
        validator, _ = data_validator_setup
        assert validator.schemas is not None
        assert "family_profile" in validator.schemas
        assert "meal_plan" in validator.schemas

    def test_valid_family_profile(self, data_validator_setup):
        """Test that valid family profile passes validation."""
        validator, temp_dir = data_validator_setup

        # Create valid family profile
        storage_path = Path(temp_dir) / "valid_profile"
        storage_path.mkdir(parents=True, exist_ok=True)

        family_profile = {
            "members": [
                {"user_id": 12345, "name": "张三", "age": 35, "role": "父亲"}
            ],
            "dietary_restrictions": {
                "allergies": ["花生"],
                "dislikes": ["香菜"]
            },
            "eating_habits": {
                "meals_per_day": 3,
                "cooking_frequency": "每天"
            }
        }

        with open(storage_path / "family_profile.json", 'w', encoding='utf-8') as f:
            json.dump(family_profile, f, ensure_ascii=False, indent=2)

        scenario = TestScenario(
            scenario_id="TEST-DATA-01",
            name="Valid Profile Test",
            category="test",
            description="Test valid family profile",
            conversation=[ConversationTurn(user_message="test", expected_outcomes=[])],
            evaluator_type=EvaluatorType.DATA_VALIDATOR,
            metadata={"validate_schema": "family_profile"}
        )

        conversation_result = ConversationResult(
            scenario_id="TEST-DATA-01",
            run_id=1,
            chat_id=f"test_{uuid.uuid4().hex[:8]}",
            storage_path=str(storage_path),
            conversation_log=[],
            tool_calls=[],
            execution_time_seconds=1.0,
            success=True
        )

        result = validator.evaluate(scenario, conversation_result)

        assert result.passed, "Valid family profile should pass"
        print(f"\n✅ Valid Profile Test - Passed: {result.passed}")

    def test_missing_required_field(self, data_validator_setup):
        """Test that missing required field is detected."""
        validator, temp_dir = data_validator_setup

        storage_path = Path(temp_dir) / "invalid_profile"
        storage_path.mkdir(parents=True, exist_ok=True)

        family_profile = {
            "members": [
                {"user_id": 12345, "name": "张三"}
            ],
            # Missing 'dietary_restrictions' and 'eating_habits' (required fields)
        }

        with open(storage_path / "family_profile.json", 'w', encoding='utf-8') as f:
            json.dump(family_profile, f, ensure_ascii=False, indent=2)

        scenario = TestScenario(
            scenario_id="TEST-DATA-02",
            name="Missing Field Test",
            category="test",
            description="Test missing required field",
            conversation=[ConversationTurn(user_message="test", expected_outcomes=[])],
            evaluator_type=EvaluatorType.DATA_VALIDATOR,
            metadata={"validate_schema": "family_profile"}
        )

        conversation_result = ConversationResult(
            scenario_id="TEST-DATA-02",
            run_id=1,
            chat_id=f"test_{uuid.uuid4().hex[:8]}",
            storage_path=str(storage_path),
            conversation_log=[],
            tool_calls=[],
            execution_time_seconds=1.0,
            success=True
        )

        result = validator.evaluate(scenario, conversation_result)

        assert not result.passed, "Missing required field should fail"
        assert result.details["high_severity_count"] > 0
        print(f"\n❌ Missing Field Test - Passed: {result.passed}, Violations: {result.details['high_severity_count']}")

    def test_invalid_json_file(self, data_validator_setup):
        """Test that invalid JSON is detected."""
        validator, temp_dir = data_validator_setup

        storage_path = Path(temp_dir) / "invalid_json"
        storage_path.mkdir(parents=True, exist_ok=True)

        # Write invalid JSON
        with open(storage_path / "family_profile.json", 'w', encoding='utf-8') as f:
            f.write("{invalid json content")

        scenario = TestScenario(
            scenario_id="TEST-DATA-03",
            name="Invalid JSON Test",
            category="test",
            description="Test invalid JSON detection",
            conversation=[ConversationTurn(user_message="test", expected_outcomes=[])],
            evaluator_type=EvaluatorType.DATA_VALIDATOR,
            metadata={"validate_schema": "family_profile"}
        )

        conversation_result = ConversationResult(
            scenario_id="TEST-DATA-03",
            run_id=1,
            chat_id=f"test_{uuid.uuid4().hex[:8]}",
            storage_path=str(storage_path),
            conversation_log=[],
            tool_calls=[],
            execution_time_seconds=1.0,
            success=True
        )

        result = validator.evaluate(scenario, conversation_result)

        assert not result.passed, "Invalid JSON should fail"
        assert result.details["high_severity_count"] > 0
        print(f"\n❌ Invalid JSON Test - Passed: {result.passed}, Violations: {result.details['high_severity_count']}")
