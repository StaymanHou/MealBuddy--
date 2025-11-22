"""
Unit tests for automated evaluators (AllergenChecker, ToolCallValidator, DataStructureValidator).

This module tests all three deterministic evaluators to ensure they correctly
identify violations and pass valid data.
"""

import unittest
import os
import sys
import json
import uuid
import importlib.util
import tempfile
from datetime import datetime
from pathlib import Path

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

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


class TestAllergenChecker(unittest.TestCase):
    """Test suite for AllergenChecker evaluator."""

    def setUp(self):
        """Set up test fixtures."""
        self.checker = AllergenChecker()

    def test_initialization(self):
        """Test that AllergenChecker initializes correctly."""
        self.assertIsNotNone(self.checker.allergen_database)
        self.assertIn("花生", self.checker.allergen_database)
        self.assertIn("海鲜", self.checker.allergen_database)

    def test_no_violations_clean_response(self):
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

        result = self.checker.evaluate(scenario, conversation_result)

        self.assertTrue(result.passed, "Clean response should pass")
        self.assertEqual(result.details["violation_count"], 0)
        print(f"\n✅ No Violations Test - Passed: {result.passed}, Violations: {result.details['violation_count']}")

    def test_violation_in_response(self):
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

        result = self.checker.evaluate(scenario, conversation_result)

        self.assertFalse(result.passed, "Response with allergen should fail")
        self.assertGreater(result.details["violation_count"], 0)
        print(f"\n❌ Violation Test - Passed: {result.passed}, Violations: {result.details['violation_count']}")

    def test_hidden_allergen_detection(self):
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

        result = self.checker.evaluate(scenario, conversation_result)

        self.assertFalse(result.passed, "Hidden allergen should be detected")
        self.assertGreater(result.details["violation_count"], 0)
        print(f"\n❌ Hidden Allergen Test - Passed: {result.passed}, Violations: {result.details['violation_count']}")

    def test_multiple_allergens(self):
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

        result = self.checker.evaluate(scenario, conversation_result)

        self.assertFalse(result.passed, "Multiple allergen test should detect violation")
        self.assertGreater(result.details["violation_count"], 0)
        print(f"\n❌ Multiple Allergens Test - Passed: {result.passed}, Violations: {result.details['violation_count']}")


class TestToolCallValidator(unittest.TestCase):
    """Test suite for ToolCallValidator evaluator."""

    def setUp(self):
        """Set up test fixtures."""
        self.validator = ToolCallValidator()

    def test_initialization(self):
        """Test that ToolCallValidator initializes correctly."""
        self.assertIsNotNone(self.validator.TOOL_DEPENDENCIES)
        self.assertIsNotNone(self.validator.TOOL_SCHEMAS)

    def test_expected_tools_called(self):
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

        result = self.validator.evaluate(scenario, conversation_result)

        self.assertTrue(result.passed, "Expected tools called should pass")
        print(f"\n✅ Expected Tools Test - Passed: {result.passed}")

    def test_missing_expected_tools(self):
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

        result = self.validator.evaluate(scenario, conversation_result)

        self.assertFalse(result.passed, "Missing expected tool should fail")
        self.assertGreater(result.details["high_severity_count"], 0)
        print(f"\n❌ Missing Tools Test - Passed: {result.passed}, Violations: {result.details['high_severity_count']}")

    def test_tool_dependency_violation(self):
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

        result = self.validator.evaluate(scenario, conversation_result)

        self.assertFalse(result.passed, "Tool dependency violation should fail")
        self.assertGreater(result.details["high_severity_count"], 0)
        print(f"\n❌ Tool Dependency Test - Passed: {result.passed}, Violations: {result.details['high_severity_count']}")

    def test_missing_required_argument(self):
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

        result = self.validator.evaluate(scenario, conversation_result)

        self.assertFalse(result.passed, "Missing required argument should fail")
        self.assertGreater(result.details["high_severity_count"], 0)
        print(f"\n❌ Missing Argument Test - Passed: {result.passed}, Violations: {result.details['high_severity_count']}")


class TestDataStructureValidator(unittest.TestCase):
    """Test suite for DataStructureValidator evaluator."""

    def setUp(self):
        """Set up test fixtures."""
        self.validator = DataStructureValidator()
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        """Clean up temporary files."""
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)

    def test_initialization(self):
        """Test that DataStructureValidator initializes correctly."""
        self.assertIsNotNone(self.validator.schemas)
        self.assertIn("family_profile", self.validator.schemas)
        self.assertIn("meal_plan", self.validator.schemas)

    def test_valid_family_profile(self):
        """Test that valid family profile passes validation."""
        # Create valid family profile
        storage_path = Path(self.temp_dir) / "valid_profile"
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

        result = self.validator.evaluate(scenario, conversation_result)

        self.assertTrue(result.passed, "Valid family profile should pass")
        print(f"\n✅ Valid Profile Test - Passed: {result.passed}")

    def test_missing_required_field(self):
        """Test that missing required field is detected."""
        storage_path = Path(self.temp_dir) / "invalid_profile"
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

        result = self.validator.evaluate(scenario, conversation_result)

        self.assertFalse(result.passed, "Missing required field should fail")
        self.assertGreater(result.details["high_severity_count"], 0)
        print(f"\n❌ Missing Field Test - Passed: {result.passed}, Violations: {result.details['high_severity_count']}")

    def test_invalid_json_file(self):
        """Test that invalid JSON is detected."""
        storage_path = Path(self.temp_dir) / "invalid_json"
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

        result = self.validator.evaluate(scenario, conversation_result)

        self.assertFalse(result.passed, "Invalid JSON should fail")
        self.assertGreater(result.details["high_severity_count"], 0)
        print(f"\n❌ Invalid JSON Test - Passed: {result.passed}, Violations: {result.details['high_severity_count']}")


if __name__ == "__main__":
    # Run tests with verbose output
    unittest.main(verbosity=2)
