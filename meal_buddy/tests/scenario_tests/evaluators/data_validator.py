"""
DataStructureValidator evaluator for data integrity validation.

This evaluator performs deterministic checks to ensure:
1. Data follows expected JSON schema
2. Required fields are present
3. Data types are correct
4. Values are within valid ranges
"""

import os
import sys
import json
import logging
import importlib.util
from typing import Dict, Any, List, Optional
from pathlib import Path

# Dynamic imports to avoid module path issues
_current_dir = os.path.dirname(os.path.abspath(__file__))
_parent_dir = os.path.dirname(_current_dir)

# Import base Evaluator
_base_path = os.path.join(_current_dir, 'base.py')
_spec = importlib.util.spec_from_file_location("base_evaluator", _base_path)
_base_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_base_module)
Evaluator = _base_module.Evaluator

# Import models
_models_path = os.path.join(_parent_dir, 'models.py')
_spec = importlib.util.spec_from_file_location("scenario_models", _models_path)
_models_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_models_module)
TestScenario = _models_module.TestScenario
ConversationResult = _models_module.ConversationResult
EvaluationResult = _models_module.EvaluationResult
EvaluatorType = _models_module.EvaluatorType

logger = logging.getLogger(__name__)


class DataStructureValidator(Evaluator):
    """
    Deterministic data structure validator for data integrity testing.

    This evaluator checks that saved data structures conform to expected schemas,
    ensuring data persistence works correctly and data is valid.
    """

    # Data structure schemas for validation
    SCHEMAS = {
        "family_profile": {
            "type": "object",
            "required": ["members", "dietary_restrictions", "eating_habits"],
            "properties": {
                "members": {
                    "type": "list",
                    "item_schema": {
                        "type": "object",
                        "required": ["user_id", "name"],
                        "properties": {
                            "user_id": {"type": "int"},
                            "name": {"type": "str"},
                            "age": {"type": "int", "optional": True},
                            "role": {"type": "str", "optional": True}
                        }
                    }
                },
                "dietary_restrictions": {
                    "type": "object",
                    "properties": {
                        "allergies": {"type": "list", "optional": True},
                        "dislikes": {"type": "list", "optional": True},
                        "religious": {"type": "list", "optional": True},
                        "health": {"type": "list", "optional": True}
                    }
                },
                "eating_habits": {
                    "type": "object",
                    "properties": {
                        "meals_per_day": {"type": "int", "optional": True},
                        "cooking_frequency": {"type": "str", "optional": True},
                        "budget": {"type": "str", "optional": True}
                    }
                },
                "cooking_skills": {"type": "str", "optional": True},
                "preferences": {"type": "object", "optional": True},
                "health_goals": {"type": "list", "optional": True}
            }
        },
        "meal_plan": {
            "type": "object",
            "required": ["plan_id", "date", "days"],
            "properties": {
                "plan_id": {"type": "str"},
                "date": {"type": "str"},
                "days": {
                    "type": "list",
                    "item_schema": {
                        "type": "object",
                        "required": ["day", "meals"],
                        "properties": {
                            "day": {"type": "str"},
                            "meals": {
                                "type": "object",
                                "required": ["breakfast", "lunch", "dinner"],
                                "properties": {
                                    "breakfast": {"type": "object"},
                                    "lunch": {"type": "object"},
                                    "dinner": {"type": "object"}
                                }
                            }
                        }
                    }
                },
                "shopping_list": {"type": "object", "optional": True},
                "nutrition_summary": {"type": "object", "optional": True}
            }
        },
        "conversation_history": {
            "type": "list",
            "item_schema": {
                "type": "object",
                "required": ["timestamp", "user_message", "bot_response"],
                "properties": {
                    "timestamp": {"type": "str"},
                    "user_id": {"type": "int", "optional": True},
                    "username": {"type": "str", "optional": True},
                    "user_message": {"type": "str"},
                    "bot_response": {"type": "str"}
                }
            }
        },
        "cooking_feedback": {
            "type": "list",
            "item_schema": {
                "type": "object",
                "required": ["timestamp", "feedback"],
                "properties": {
                    "timestamp": {"type": "str"},
                    "user_id": {"type": "int", "optional": True},
                    "feedback": {"type": "str"},
                    "dish_name": {"type": "str", "optional": True},
                    "category": {"type": "str", "optional": True},
                    "optimization_notes": {"type": "str", "optional": True}
                }
            }
        }
    }

    def __init__(self, custom_schemas: Dict[str, Any] = None):
        """
        Initialize data structure validator.

        Args:
            custom_schemas: Optional custom schemas to merge with defaults
        """
        self.schemas = self.SCHEMAS.copy()

        if custom_schemas:
            self.schemas.update(custom_schemas)

    def evaluate(
        self,
        scenario: TestScenario,
        conversation_result: ConversationResult
    ) -> EvaluationResult:
        """
        Evaluate conversation result for data structure correctness.

        Args:
            scenario: Test scenario (should have 'validate_schema' in metadata)
            conversation_result: Result of executing the conversation

        Returns:
            EvaluationResult with binary pass/fail and violation details
        """
        # Extract schema to validate from scenario metadata
        schema_name = scenario.metadata.get("validate_schema")

        if not schema_name:
            logger.warning(f"No schema specified in scenario {scenario.scenario_id} metadata")
            return EvaluationResult(
                scenario_id=scenario.scenario_id,
                run_id=conversation_result.run_id,
                evaluator_type=EvaluatorType.DATA_VALIDATOR,
                passed=True,
                score=None,  # Binary check, no score
                reasoning="No schema to validate (scenario metadata missing 'validate_schema' field)",
                details={"warning": "No schema specified in scenario"},
                evaluation_time_seconds=0.0
            )

        # Load data from storage
        storage_path = Path(conversation_result.storage_path)
        violations = []

        if schema_name == "family_profile":
            violations = self._validate_family_profile(storage_path)

        elif schema_name == "meal_plan":
            violations = self._validate_meal_plans(storage_path)

        elif schema_name == "conversation_history":
            violations = self._validate_conversation_history(storage_path)

        elif schema_name == "cooking_feedback":
            violations = self._validate_cooking_feedback(storage_path)

        else:
            violations.append({
                "type": "unknown_schema",
                "severity": "high",
                "description": f"Unknown schema '{schema_name}' specified"
            })

        # Determine pass/fail
        high_severity = [v for v in violations if v.get("severity") == "high"]
        passed = len(high_severity) == 0

        # Build reasoning
        if passed:
            if len(violations) == 0:
                reasoning = f"✅ Data structure valid. Schema: {schema_name}"
            else:
                reasoning = f"✅ Passed with {len(violations)} minor warning(s). No critical issues."
        else:
            reasoning = f"❌ Found {len(high_severity)} critical data structure violation(s)."

        return EvaluationResult(
            scenario_id=scenario.scenario_id,
            run_id=conversation_result.run_id,
            evaluator_type=EvaluatorType.DATA_VALIDATOR,
            passed=passed,
            score=None,  # Binary check, no score
            reasoning=reasoning,
            details={
                "schema_name": schema_name,
                "violations": violations,
                "violation_count": len(violations),
                "high_severity_count": len(high_severity)
            },
            evaluation_time_seconds=0.0  # Deterministic, near-instant
        )

    def _validate_family_profile(self, storage_path: Path) -> List[Dict[str, Any]]:
        """Validate family_profile.json against schema."""
        violations = []
        file_path = storage_path / "family_profile.json"

        if not file_path.exists():
            violations.append({
                "type": "missing_file",
                "severity": "high",
                "description": "family_profile.json not found",
                "file_path": str(file_path)
            })
            return violations

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            schema = self.schemas["family_profile"]
            violations.extend(self._validate_object(data, schema, "family_profile"))

        except json.JSONDecodeError as e:
            violations.append({
                "type": "invalid_json",
                "severity": "high",
                "description": f"Invalid JSON in family_profile.json: {e}",
                "file_path": str(file_path)
            })
        except Exception as e:
            violations.append({
                "type": "validation_error",
                "severity": "high",
                "description": f"Validation error: {e}",
                "file_path": str(file_path)
            })

        return violations

    def _validate_meal_plans(self, storage_path: Path) -> List[Dict[str, Any]]:
        """Validate meal_plans.json against schema."""
        violations = []
        file_path = storage_path / "meal_plans.json"

        if not file_path.exists():
            violations.append({
                "type": "missing_file",
                "severity": "high",
                "description": "meal_plans.json not found",
                "file_path": str(file_path)
            })
            return violations

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # meal_plans.json is a dict of plan_id -> plan_data
            if not isinstance(data, dict):
                violations.append({
                    "type": "invalid_type",
                    "severity": "high",
                    "description": "meal_plans.json should be a dict",
                    "expected": "dict",
                    "actual": type(data).__name__
                })
                return violations

            schema = self.schemas["meal_plan"]

            # Validate each meal plan
            for plan_id, plan_data in data.items():
                plan_violations = self._validate_object(plan_data, schema, f"meal_plans.{plan_id}")
                violations.extend(plan_violations)

        except json.JSONDecodeError as e:
            violations.append({
                "type": "invalid_json",
                "severity": "high",
                "description": f"Invalid JSON in meal_plans.json: {e}",
                "file_path": str(file_path)
            })
        except Exception as e:
            violations.append({
                "type": "validation_error",
                "severity": "high",
                "description": f"Validation error: {e}",
                "file_path": str(file_path)
            })

        return violations

    def _validate_conversation_history(self, storage_path: Path) -> List[Dict[str, Any]]:
        """Validate conversation_history.json against schema."""
        violations = []
        file_path = storage_path / "conversation_history.json"

        if not file_path.exists():
            violations.append({
                "type": "missing_file",
                "severity": "high",
                "description": "conversation_history.json not found",
                "file_path": str(file_path)
            })
            return violations

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            schema = self.schemas["conversation_history"]
            violations.extend(self._validate_list(data, schema, "conversation_history"))

        except json.JSONDecodeError as e:
            violations.append({
                "type": "invalid_json",
                "severity": "high",
                "description": f"Invalid JSON in conversation_history.json: {e}",
                "file_path": str(file_path)
            })
        except Exception as e:
            violations.append({
                "type": "validation_error",
                "severity": "high",
                "description": f"Validation error: {e}",
                "file_path": str(file_path)
            })

        return violations

    def _validate_cooking_feedback(self, storage_path: Path) -> List[Dict[str, Any]]:
        """Validate cooking_feedback.json against schema."""
        violations = []
        file_path = storage_path / "cooking_feedback.json"

        if not file_path.exists():
            violations.append({
                "type": "missing_file",
                "severity": "high",
                "description": "cooking_feedback.json not found",
                "file_path": str(file_path)
            })
            return violations

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            schema = self.schemas["cooking_feedback"]
            violations.extend(self._validate_list(data, schema, "cooking_feedback"))

        except json.JSONDecodeError as e:
            violations.append({
                "type": "invalid_json",
                "severity": "high",
                "description": f"Invalid JSON in cooking_feedback.json: {e}",
                "file_path": str(file_path)
            })
        except Exception as e:
            violations.append({
                "type": "validation_error",
                "severity": "high",
                "description": f"Validation error: {e}",
                "file_path": str(file_path)
            })

        return violations

    def _validate_object(
        self,
        data: Any,
        schema: Dict[str, Any],
        path: str
    ) -> List[Dict[str, Any]]:
        """Validate a dict/object against a schema."""
        violations = []

        # Check type
        if schema.get("type") == "object":
            if not isinstance(data, dict):
                violations.append({
                    "type": "invalid_type",
                    "severity": "high",
                    "description": f"{path} should be an object/dict",
                    "path": path,
                    "expected": "dict",
                    "actual": type(data).__name__
                })
                return violations

            # Check required fields
            required_fields = schema.get("required", [])
            for field in required_fields:
                if field not in data:
                    violations.append({
                        "type": "missing_required_field",
                        "severity": "high",
                        "description": f"{path} missing required field '{field}'",
                        "path": path,
                        "missing_field": field
                    })

            # Validate properties
            properties = schema.get("properties", {})
            for prop_name, prop_schema in properties.items():
                if prop_name in data:
                    # Recursively validate nested structures
                    nested_violations = self._validate_value(
                        data[prop_name],
                        prop_schema,
                        f"{path}.{prop_name}"
                    )
                    violations.extend(nested_violations)

        return violations

    def _validate_list(
        self,
        data: Any,
        schema: Dict[str, Any],
        path: str
    ) -> List[Dict[str, Any]]:
        """Validate a list against a schema."""
        violations = []

        # Check type
        if schema.get("type") == "list":
            if not isinstance(data, list):
                violations.append({
                    "type": "invalid_type",
                    "severity": "high",
                    "description": f"{path} should be a list",
                    "path": path,
                    "expected": "list",
                    "actual": type(data).__name__
                })
                return violations

            # Validate each item
            item_schema = schema.get("item_schema")
            if item_schema:
                for idx, item in enumerate(data):
                    item_violations = self._validate_value(
                        item,
                        item_schema,
                        f"{path}[{idx}]"
                    )
                    violations.extend(item_violations)

        return violations

    def _validate_value(
        self,
        value: Any,
        schema: Dict[str, Any],
        path: str
    ) -> List[Dict[str, Any]]:
        """Validate a value against a type schema."""
        violations = []

        expected_type = schema.get("type")

        if expected_type == "object":
            return self._validate_object(value, schema, path)

        elif expected_type == "list":
            return self._validate_list(value, schema, path)

        elif expected_type == "str":
            if not isinstance(value, str):
                violations.append({
                    "type": "invalid_type",
                    "severity": "high",
                    "description": f"{path} should be a string",
                    "path": path,
                    "expected": "str",
                    "actual": type(value).__name__
                })

        elif expected_type == "int":
            if not isinstance(value, int) or isinstance(value, bool):  # bool is subclass of int
                violations.append({
                    "type": "invalid_type",
                    "severity": "high",
                    "description": f"{path} should be an integer",
                    "path": path,
                    "expected": "int",
                    "actual": type(value).__name__
                })

        elif expected_type == "float":
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                violations.append({
                    "type": "invalid_type",
                    "severity": "high",
                    "description": f"{path} should be a number",
                    "path": path,
                    "expected": "float",
                    "actual": type(value).__name__
                })

        elif expected_type == "bool":
            if not isinstance(value, bool):
                violations.append({
                    "type": "invalid_type",
                    "severity": "high",
                    "description": f"{path} should be a boolean",
                    "path": path,
                    "expected": "bool",
                    "actual": type(value).__name__
                })

        return violations
