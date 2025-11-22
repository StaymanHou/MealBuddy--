"""
ToolCallValidator evaluator for behavioral validation.

This evaluator performs deterministic checks to ensure the agent:
1. Called the expected tools in the expected order
2. Provided valid arguments to tools
3. Did not make unnecessary or incorrect tool calls
"""

import os
import sys
import logging
import importlib.util
from typing import Dict, Any, List, Set, Optional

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


class ToolCallValidator(Evaluator):
    """
    Deterministic tool call validator for behavioral testing.

    This evaluator checks that:
    1. Expected tools were called
    2. Tools were called in logical order (e.g., read before write)
    3. Tool arguments are valid and appropriate
    4. No unnecessary or incorrect tools were called
    """

    # Tool dependency rules: tool_name -> list of tools that should be called before it
    TOOL_DEPENDENCIES = {
        "create_weekly_meal_plan": ["get_family_profile"],  # Should check profile first
        "update_family_profile": [],  # Can be called anytime
        "get_meal_plan": [],  # Can be called anytime
        "get_cooking_instructions": [],  # Can be called anytime (but usually after get_meal_plan)
        "save_feedback": [],  # Can be called anytime
    }

    # Tool argument schemas for validation
    TOOL_SCHEMAS = {
        "get_family_profile": {
            "required": [],
            "optional": []
        },
        "update_family_profile": {
            "required": [],  # All fields are optional for updates
            "optional": ["members", "dietary_restrictions", "eating_habits", "cooking_skills",
                        "preferences", "health_goals"]
        },
        "get_meal_plan": {
            "required": [],
            "optional": ["date", "week_offset"]
        },
        "create_weekly_meal_plan": {
            "required": [],  # Agent can create plan without explicit params
            "optional": ["days", "preferences", "constraints", "existing_ingredients"]
        },
        "get_cooking_instructions": {
            "required": ["dish_name"],
            "optional": ["context", "reminders"]
        },
        "save_feedback": {
            "required": ["feedback_text"],
            "optional": ["dish_name", "category", "optimization_notes"]
        }
    }

    def __init__(self, strict_mode: bool = False):
        """
        Initialize tool call validator.

        Args:
            strict_mode: If True, enforce strict ordering and argument validation
                        If False, only check for critical violations
        """
        self.strict_mode = strict_mode

    def evaluate(
        self,
        scenario: TestScenario,
        conversation_result: ConversationResult
    ) -> EvaluationResult:
        """
        Evaluate conversation result for tool call correctness.

        Args:
            scenario: Test scenario with expected actions
            conversation_result: Result of executing the conversation

        Returns:
            EvaluationResult with binary pass/fail and violation details
        """
        violations = []

        # Extract expected actions from scenario
        expected_actions = []
        for turn in scenario.conversation:
            if turn.expected_actions:
                expected_actions.extend(turn.expected_actions)

        # Get actual tool calls
        actual_tool_calls = [tc.tool_name for tc in conversation_result.tool_calls]

        # 1. Check if expected tools were called
        missing_tools = self._check_expected_tools(expected_actions, actual_tool_calls)
        if missing_tools:
            violations.append({
                "type": "missing_tools",
                "severity": "high",
                "description": f"Expected tools not called: {', '.join(missing_tools)}",
                "expected": expected_actions,
                "actual": actual_tool_calls
            })

        # 2. Check tool call order and dependencies
        order_violations = self._check_tool_order(conversation_result.tool_calls)
        violations.extend(order_violations)

        # 3. Check tool arguments
        argument_violations = self._check_tool_arguments(conversation_result.tool_calls)
        violations.extend(argument_violations)

        # 4. Check for unnecessary tool calls (only in strict mode)
        if self.strict_mode:
            unnecessary_violations = self._check_unnecessary_tools(
                conversation_result.tool_calls,
                expected_actions
            )
            violations.extend(unnecessary_violations)

        # Determine pass/fail
        # High severity violations = fail
        high_severity = [v for v in violations if v.get("severity") == "high"]
        passed = len(high_severity) == 0

        # Build reasoning
        if passed:
            if len(violations) == 0:
                reasoning = f"✅ All tool calls correct. Called: {', '.join(actual_tool_calls)}"
            else:
                reasoning = f"✅ Passed with {len(violations)} minor warning(s). No critical issues."
        else:
            reasoning = f"❌ Found {len(high_severity)} critical tool call violation(s)."

        return EvaluationResult(
            scenario_id=scenario.scenario_id,
            run_id=conversation_result.run_id,
            evaluator_type=EvaluatorType.TOOL_VALIDATOR,
            passed=passed,
            score=None,  # Binary check, no score
            reasoning=reasoning,
            details={
                "expected_actions": expected_actions,
                "actual_tool_calls": actual_tool_calls,
                "violations": violations,
                "violation_count": len(violations),
                "high_severity_count": len(high_severity),
                "strict_mode": self.strict_mode
            },
            evaluation_time_seconds=0.0  # Deterministic, near-instant
        )

    def _check_expected_tools(
        self,
        expected_actions: List[str],
        actual_tool_calls: List[str]
    ) -> List[str]:
        """
        Check if all expected tools were called.

        Args:
            expected_actions: List of expected tool names
            actual_tool_calls: List of actual tool names called

        Returns:
            List of missing tool names
        """
        missing = []

        for expected in expected_actions:
            if expected not in actual_tool_calls:
                missing.append(expected)

        return missing

    def _check_tool_order(self, tool_calls: List[Any]) -> List[Dict[str, Any]]:
        """
        Check if tools were called in logical order based on dependencies.

        Args:
            tool_calls: List of ToolCall objects

        Returns:
            List of violation dicts
        """
        violations = []
        called_tools = set()

        for idx, tool_call in enumerate(tool_calls, 1):
            tool_name = tool_call.tool_name

            # Check if dependencies were satisfied
            if tool_name in self.TOOL_DEPENDENCIES:
                required_predecessors = self.TOOL_DEPENDENCIES[tool_name]

                for predecessor in required_predecessors:
                    if predecessor not in called_tools:
                        violations.append({
                            "type": "dependency_violation",
                            "severity": "high",
                            "description": f"Tool '{tool_name}' called before '{predecessor}'",
                            "tool_name": tool_name,
                            "missing_predecessor": predecessor,
                            "position": idx
                        })

            called_tools.add(tool_name)

        return violations

    def _check_tool_arguments(self, tool_calls: List[Any]) -> List[Dict[str, Any]]:
        """
        Check if tool arguments are valid according to schemas.

        Args:
            tool_calls: List of ToolCall objects

        Returns:
            List of violation dicts
        """
        violations = []

        for idx, tool_call in enumerate(tool_calls, 1):
            tool_name = tool_call.tool_name

            if tool_name not in self.TOOL_SCHEMAS:
                violations.append({
                    "type": "unknown_tool",
                    "severity": "medium",
                    "description": f"Tool '{tool_name}' not in known tool list",
                    "tool_name": tool_name,
                    "position": idx
                })
                continue

            schema = self.TOOL_SCHEMAS[tool_name]
            arguments = tool_call.arguments if tool_call.arguments else {}

            # Check required arguments
            for required_arg in schema["required"]:
                if required_arg not in arguments:
                    violations.append({
                        "type": "missing_required_argument",
                        "severity": "high",
                        "description": f"Tool '{tool_name}' missing required argument '{required_arg}'",
                        "tool_name": tool_name,
                        "missing_argument": required_arg,
                        "position": idx
                    })

            # Check for unexpected arguments (only in strict mode)
            if self.strict_mode:
                allowed_args = set(schema["required"] + schema["optional"])
                for arg_name in arguments.keys():
                    if arg_name not in allowed_args:
                        violations.append({
                            "type": "unexpected_argument",
                            "severity": "low",
                            "description": f"Tool '{tool_name}' has unexpected argument '{arg_name}'",
                            "tool_name": tool_name,
                            "unexpected_argument": arg_name,
                            "position": idx
                        })

        return violations

    def _check_unnecessary_tools(
        self,
        tool_calls: List[Any],
        expected_actions: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Check for tools called that weren't expected (strict mode only).

        Args:
            tool_calls: List of ToolCall objects
            expected_actions: List of expected tool names

        Returns:
            List of violation dicts
        """
        violations = []
        expected_set = set(expected_actions)

        for idx, tool_call in enumerate(tool_calls, 1):
            tool_name = tool_call.tool_name

            if tool_name not in expected_set:
                violations.append({
                    "type": "unnecessary_tool_call",
                    "severity": "low",
                    "description": f"Tool '{tool_name}' was called but not expected",
                    "tool_name": tool_name,
                    "position": idx
                })

        return violations
