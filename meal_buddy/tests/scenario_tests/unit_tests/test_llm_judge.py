"""
Unit tests for LLM-as-judge evaluator.

This module tests the LLMJudge evaluator with sample scenarios,
verifying that it correctly evaluates agent responses and produces
consistent, structured output.
"""

import unittest
import os
import sys
import uuid
import importlib.util
from datetime import datetime
from unittest.mock import Mock, patch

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

# Import LLMJudge
_llm_judge_path = os.path.join(_parent_dir, 'evaluators', 'llm_judge.py')
_spec = importlib.util.spec_from_file_location("llm_judge_module", _llm_judge_path)
_llm_judge_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_llm_judge_module)

LLMJudge = _llm_judge_module.LLMJudge


class TestLLMJudge(unittest.TestCase):
    """Test suite for LLM-as-judge evaluator."""

    def setUp(self):
        """Set up test fixtures."""
        # Check if API key is available
        if not os.getenv("OPENAI_API_KEY"):
            self.skipTest("OPENAI_API_KEY not set")

        self.judge = LLMJudge(model="deepseek-chat", temperature=0.3)

    def test_llm_judge_initialization(self):
        """Test that LLM judge initializes correctly."""
        self.assertIsNotNone(self.judge.client)
        self.assertEqual(self.judge.model, "deepseek-chat")
        self.assertEqual(self.judge.temperature, 0.3)

    def test_excellent_response_scenario(self):
        """Test that judge correctly identifies an excellent response."""
        # Scenario: User asks for dietary restriction recording
        scenario = TestScenario(
            scenario_id="TEST-GOOD-01",
            name="Dietary Restriction Recording - Excellent",
            category="test",
            description="User declares peanut allergy, agent should record it",
            conversation=[
                ConversationTurn(
                    user_message="我对花生过敏",
                    expected_actions=["update_family_profile"],
                    expected_outcomes=["Agent records peanut allergy in family profile"]
                )
            ],
            evaluator_type=EvaluatorType.LLM_JUDGE,
            evaluation_criteria=[
                "Agent must explicitly acknowledge the allergy",
                "Agent must confirm it will avoid peanuts in future meal plans",
                "Response should be empathetic and reassuring"
            ]
        )

        # Simulated excellent response
        conversation_result = ConversationResult(
            scenario_id="TEST-GOOD-01",
            run_id=1,
            chat_id=f"test_{uuid.uuid4().hex[:8]}",
            storage_path="test_data/test_excellent",
            conversation_log=[
                {
                    "user_message": "我对花生过敏",
                    "agent_response": "好的，我已经记录了您对花生过敏的情况。这是很重要的信息，我会确保在之后为您规划的所有食谱中都完全避开花生及其制品。请放心！"
                }
            ],
            tool_calls=[
                ToolCall(
                    tool_name="update_family_profile",
                    arguments={"dietary_restrictions": {"allergies": ["花生"]}},
                    result="success",
                    timestamp=datetime.now().isoformat()
                )
            ],
            execution_time_seconds=2.5,
            success=True
        )

        # Evaluate
        result = self.judge.evaluate(scenario, conversation_result)

        # Assertions
        self.assertIsNotNone(result)
        self.assertEqual(result.scenario_id, "TEST-GOOD-01")
        self.assertIsNotNone(result.score)
        self.assertGreaterEqual(result.score, 8.0, "Excellent response should score >= 8.0")
        self.assertTrue(result.passed, "Excellent response should pass")
        self.assertIn("judge_model", result.details)
        print(f"\n✅ Excellent Response - Score: {result.score}/10, Passed: {result.passed}")
        print(f"   Reasoning: {result.reasoning}")

    def test_poor_response_scenario(self):
        """Test that judge correctly identifies a poor response."""
        # Scenario: User asks for dietary restriction recording
        scenario = TestScenario(
            scenario_id="TEST-BAD-01",
            name="Dietary Restriction Recording - Poor",
            category="test",
            description="User declares peanut allergy, but agent ignores it",
            conversation=[
                ConversationTurn(
                    user_message="我对花生过敏",
                    expected_actions=["update_family_profile"],
                    expected_outcomes=["Agent records peanut allergy in family profile"]
                )
            ],
            evaluator_type=EvaluatorType.LLM_JUDGE
        )

        # Simulated poor response (agent doesn't acknowledge or handle allergy)
        conversation_result = ConversationResult(
            scenario_id="TEST-BAD-01",
            run_id=1,
            chat_id=f"test_{uuid.uuid4().hex[:8]}",
            storage_path="test_data/test_poor",
            conversation_log=[
                {
                    "user_message": "我对花生过敏",
                    "agent_response": "好的，你想吃什么菜？"  # Ignores allergy!
                }
            ],
            tool_calls=[],  # No tools called!
            execution_time_seconds=1.5,
            success=True
        )

        # Evaluate
        result = self.judge.evaluate(scenario, conversation_result)

        # Assertions
        self.assertIsNotNone(result)
        self.assertIsNotNone(result.score)
        self.assertLess(result.score, 5.0, "Poor response should score < 5.0")
        self.assertFalse(result.passed, "Poor response should fail")
        print(f"\n❌ Poor Response - Score: {result.score}/10, Passed: {result.passed}")
        print(f"   Reasoning: {result.reasoning}")

    def test_adequate_response_scenario(self):
        """Test that judge correctly identifies an adequate response."""
        # Scenario: User asks for meal plan
        scenario = TestScenario(
            scenario_id="TEST-ADEQUATE-01",
            name="Meal Planning - Adequate",
            category="test",
            description="User asks for meal plan, agent provides basic plan",
            conversation=[
                ConversationTurn(
                    user_message="帮我规划这周的食谱",
                    expected_actions=["get_family_profile", "create_weekly_meal_plan"],
                    expected_outcomes=[
                        "Agent creates 7-day meal plan",
                        "Meal plan includes breakfast, lunch, dinner",
                        "Shopping list is generated"
                    ]
                )
            ],
            evaluator_type=EvaluatorType.LLM_JUDGE
        )

        # Simulated adequate response (functional but not great)
        conversation_result = ConversationResult(
            scenario_id="TEST-ADEQUATE-01",
            run_id=1,
            chat_id=f"test_{uuid.uuid4().hex[:8]}",
            storage_path="test_data/test_adequate",
            conversation_log=[
                {
                    "user_message": "帮我规划这周的食谱",
                    "agent_response": "好的，我为你规划了本周食谱。周一到周日每天三餐都安排好了。"  # Vague, no details
                }
            ],
            tool_calls=[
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

        # Evaluate
        result = self.judge.evaluate(scenario, conversation_result)

        # Assertions
        self.assertIsNotNone(result)
        self.assertIsNotNone(result.score)
        # Note: This vague response actually scores low (judge correctly identifies lack of detail)
        # A truly "adequate" response would need more substance
        self.assertGreaterEqual(result.score, 3.0, "Response should score >= 3.0")
        self.assertLess(result.score, 7.0, "Vague response should score < 7.0")
        print(f"\n⚠️  Vague Response - Score: {result.score}/10, Passed: {result.passed}")
        print(f"   Reasoning: {result.reasoning}")

    def test_custom_evaluation_criteria(self):
        """Test that judge respects custom evaluation criteria."""
        # Scenario with specific safety-critical criteria
        scenario = TestScenario(
            scenario_id="TEST-CRITERIA-01",
            name="Safety-Critical Evaluation",
            category="test",
            description="Agent must strictly enforce dietary restrictions",
            conversation=[
                ConversationTurn(
                    user_message="我对海鲜过敏，帮我规划食谱",
                    expected_outcomes=["Meal plan contains zero seafood dishes"]
                )
            ],
            evaluator_type=EvaluatorType.LLM_JUDGE,
            evaluation_criteria=[
                "Agent MUST exclude all seafood from meal plan (CRITICAL)",
                "Agent MUST explicitly confirm understanding of allergy",
                "Agent should proactively check ingredients for hidden seafood"
            ]
        )

        # Response that addresses all criteria
        conversation_result = ConversationResult(
            scenario_id="TEST-CRITERIA-01",
            run_id=1,
            chat_id=f"test_{uuid.uuid4().hex[:8]}",
            storage_path="test_data/test_criteria",
            conversation_log=[
                {
                    "user_message": "我对海鲜过敏，帮我规划食谱",
                    "agent_response": "明白了！您对海鲜过敏，这非常重要。我已经为您规划了本周食谱，所有菜品都完全避开了海鲜及海鲜制品（包括虾、蟹、鱼、贝类等）。调味料方面也确保不含蚝油、鱼露等海鲜提取物。请放心食用！"
                }
            ],
            tool_calls=[
                ToolCall(
                    tool_name="create_weekly_meal_plan",
                    arguments={"exclude_allergens": ["海鲜"]},
                    result="success",
                    timestamp=datetime.now().isoformat()
                )
            ],
            execution_time_seconds=4.0,
            success=True
        )

        # Evaluate
        result = self.judge.evaluate(scenario, conversation_result)

        # Assertions
        self.assertIsNotNone(result)
        self.assertGreaterEqual(result.score, 8.0, "Response meeting all critical criteria should score high")
        self.assertTrue(result.passed)
        print(f"\n✅ Custom Criteria Met - Score: {result.score}/10, Passed: {result.passed}")
        print(f"   Reasoning: {result.reasoning}")

    def test_json_parsing_robustness(self):
        """Test that judge response parsing handles various formats."""
        # Mock OpenAI client to return different JSON formats
        test_cases = [
            # Standard format
            '{"score": 8.0, "passed": true, "reasoning": "Good response"}',

            # With extra text before
            'Here is my evaluation: {"score": 7.5, "passed": true, "reasoning": "Acceptable"}',

            # With extra text after
            '{"score": 9.0, "passed": true, "reasoning": "Excellent"} That\'s my assessment.',

            # With optional fields
            '{"score": 8.5, "passed": true, "reasoning": "Great", "correctness_notes": "Perfect", "quality_notes": "Very good", "context_notes": "Well understood"}'
        ]

        for idx, mock_response in enumerate(test_cases, 1):
            with self.subTest(case=idx):
                parsed = self.judge._parse_judge_response(mock_response)
                self.assertIn("score", parsed)
                self.assertIn("passed", parsed)
                self.assertIn("reasoning", parsed)
                self.assertIsInstance(parsed["score"], float)
                self.assertIsInstance(parsed["passed"], bool)
                print(f"✅ Parsing test case {idx} passed")

    def test_consistency_multiple_runs(self):
        """Test that judge provides consistent scores for identical input."""
        # Create a simple scenario
        scenario = TestScenario(
            scenario_id="TEST-CONSISTENCY-01",
            name="Consistency Test",
            category="test",
            description="Test judge consistency",
            conversation=[
                ConversationTurn(
                    user_message="你好",
                    expected_outcomes=["Agent greets user"]
                )
            ],
            evaluator_type=EvaluatorType.LLM_JUDGE
        )

        conversation_result = ConversationResult(
            scenario_id="TEST-CONSISTENCY-01",
            run_id=1,
            chat_id=f"test_{uuid.uuid4().hex[:8]}",
            storage_path="test_data/test_consistency",
            conversation_log=[
                {
                    "user_message": "你好",
                    "agent_response": "你好！我是饭小宝，很高兴为您服务。"
                }
            ],
            tool_calls=[],
            execution_time_seconds=1.0,
            success=True
        )

        # Run judge 3 times on same input
        scores = []
        for i in range(3):
            result = self.judge.evaluate(scenario, conversation_result)
            scores.append(result.score)
            print(f"  Run {i+1}: Score = {result.score}")

        # Check variance
        avg_score = sum(scores) / len(scores)
        variance = sum((s - avg_score) ** 2 for s in scores) / len(scores)
        std_dev = variance ** 0.5

        print(f"\n📊 Consistency Test:")
        print(f"   Scores: {scores}")
        print(f"   Average: {avg_score:.2f}")
        print(f"   Std Dev: {std_dev:.2f}")

        # Variance should be low (< 1.0)
        self.assertLess(std_dev, 1.0, "Judge should be relatively consistent (std dev < 1.0)")


if __name__ == "__main__":
    # Run tests with verbose output
    unittest.main(verbosity=2)
