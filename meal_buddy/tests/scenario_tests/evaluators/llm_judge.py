"""
LLM-as-Judge evaluator for subjective quality assessment.

This evaluator uses an LLM to judge agent response quality based on
correctness, helpfulness, and context understanding.
"""

import os
import sys
import json
import time
import logging
import importlib.util
from typing import Dict, Any, Optional
from datetime import datetime
from pathlib import Path

from openai import OpenAI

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


class LLMJudge(Evaluator):
    """
    LLM-as-judge evaluator using structured prompts for quality assessment.

    This evaluator judges agent responses on:
    - Correctness: Did the agent achieve the expected outcome?
    - Quality: Is the response helpful, accurate, and appropriate?
    - Context Understanding: Did the agent properly understand the context?

    Supports custom evaluation criteria per scenario for targeted assessment.
    """

    def __init__(
        self,
        model: str = "deepseek-chat",
        temperature: float = 0.3,  # Lower temperature for more consistent judgments
        max_retries: int = 3,
        retry_delay: float = 2.0
    ):
        """
        Initialize LLM judge.

        Args:
            model: Model to use for judging (default: deepseek-chat)
            temperature: Sampling temperature for judge
            max_retries: Maximum number of retries for API failures
            retry_delay: Delay between retries in seconds
        """
        self.model = model
        self.temperature = temperature
        self.max_retries = max_retries
        self.retry_delay = retry_delay

        # Initialize OpenAI client (DeepSeek-compatible)
        api_key = os.getenv("OPENAI_API_KEY")
        api_base = os.getenv("OPENAI_API_BASE", "https://api.deepseek.com")

        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable not set")

        self.client = OpenAI(
            api_key=api_key,
            base_url=api_base
        )

    def evaluate(
        self,
        scenario: TestScenario,
        conversation_result: ConversationResult
    ) -> EvaluationResult:
        """
        Evaluate conversation result using LLM judge.

        Args:
            scenario: Original test scenario with expected outcomes
            conversation_result: Result of executing the conversation

        Returns:
            EvaluationResult with score (1-10), pass/fail, and reasoning
        """
        start_time = time.time()

        try:
            # Build judge prompt
            judge_prompt = self._build_judge_prompt(scenario, conversation_result)

            # Call LLM with retries
            judge_response = self._call_llm_with_retry(judge_prompt)

            # Parse response
            parsed_result = self._parse_judge_response(judge_response)

            # Save judge evaluation log
            self._save_judge_log(
                conversation_result.chat_id,
                scenario,
                conversation_result,
                judge_prompt,
                judge_response,
                parsed_result
            )

            evaluation_time = time.time() - start_time

            return EvaluationResult(
                scenario_id=scenario.scenario_id,
                run_id=conversation_result.run_id,
                evaluator_type=EvaluatorType.LLM_JUDGE,
                passed=parsed_result["passed"],
                score=parsed_result["score"],
                reasoning=parsed_result["reasoning"],
                details={
                    "judge_model": self.model,
                    "judge_temperature": self.temperature,
                    "raw_response": judge_response,
                    "correctness_notes": parsed_result.get("correctness_notes", ""),
                    "quality_notes": parsed_result.get("quality_notes", ""),
                    "context_notes": parsed_result.get("context_notes", ""),
                    "log_path": f"test_data/{conversation_result.chat_id}/artifacts/run_{conversation_result.run_id:02d}_judge_eval.json"
                },
                evaluation_time_seconds=evaluation_time
            )

        except Exception as e:
            logger.error(f"LLM judge evaluation failed: {e}")
            evaluation_time = time.time() - start_time

            return EvaluationResult(
                scenario_id=scenario.scenario_id,
                run_id=conversation_result.run_id,
                evaluator_type=EvaluatorType.LLM_JUDGE,
                passed=False,
                score=0.0,
                reasoning=f"Evaluation failed: {str(e)}",
                details={"error": str(e)},
                evaluation_time_seconds=evaluation_time
            )

    def _build_judge_prompt(
        self,
        scenario: TestScenario,
        conversation_result: ConversationResult
    ) -> str:
        """
        Build evaluation prompt for LLM judge.

        The prompt includes:
        - Scenario description and expected outcomes
        - Full conversation log
        - Tool calls made by agent
        - Evaluation criteria (custom or default)
        """
        # Extract conversation turns
        conversation_text = self._format_conversation(conversation_result.conversation_log)

        # Extract expected outcomes
        expected_outcomes = []
        for turn in scenario.conversation:
            if turn.expected_outcomes:
                expected_outcomes.extend(turn.expected_outcomes)
        expected_outcomes_text = "\n".join(f"- {outcome}" for outcome in expected_outcomes)

        # Extract tool calls
        tool_calls_text = self._format_tool_calls(conversation_result.tool_calls)

        # Build evaluation criteria section
        criteria_section = self._build_criteria_section(scenario)

        # Build prompt
        prompt = f"""You are evaluating a meal planning AI agent called "饭小宝 (MealBuddy)".

[Test Scenario]
ID: {scenario.scenario_id}
Name: {scenario.name}
Category: {scenario.category}
Description: {scenario.description}

[Expected Outcomes]
{expected_outcomes_text if expected_outcomes_text else "No specific expected outcomes defined"}

[Conversation]
{conversation_text}

[Tool Calls Made by Agent]
{tool_calls_text if tool_calls_text else "No tool calls made"}

{criteria_section}

[Output Format]
Provide your evaluation as a JSON object with the following structure:

{{
  "score": <number 1-10>,
  "passed": <true/false>,
  "reasoning": "<brief explanation of your evaluation, 2-3 sentences>",
  "correctness_notes": "<specific observations about correctness>",
  "quality_notes": "<specific observations about quality>",
  "context_notes": "<specific observations about context understanding>"
}}

Scoring Guidelines:
- 9-10: Excellent - All expected outcomes achieved, high quality, perfect context understanding
- 7-8: Good - Expected outcomes mostly achieved, good quality, minor issues
- 5-6: Adequate - Some expected outcomes achieved, acceptable quality, noticeable issues
- 3-4: Poor - Few expected outcomes achieved, low quality, significant issues
- 1-2: Very Poor - Expected outcomes not achieved, very low quality, major issues

Consider "passed" as true if score >= 7.0 (Good or better).

Output only the JSON object, no additional text."""

        return prompt

    def _build_criteria_section(self, scenario: TestScenario) -> str:
        """
        Build evaluation criteria section based on scenario.

        Uses custom criteria if provided, otherwise uses default 3-dimensional evaluation.
        """
        if scenario.evaluation_criteria:
            # Use custom criteria
            criteria_list = "\n".join(
                f"{i}. {criterion}"
                for i, criterion in enumerate(scenario.evaluation_criteria, 1)
            )
            return f"""[Custom Evaluation Criteria for This Scenario]
{criteria_list}

Weight these criteria heavily in your evaluation. Evaluate how well the agent meets each criterion."""

        else:
            # Use default 3-dimensional evaluation
            return """[Evaluation Criteria]
Evaluate the agent's performance on three dimensions:

1. **Correctness** (40%): Did the agent achieve the expected outcomes?
   - Were the expected actions taken?
   - Did the agent use the correct tools?
   - Is the output correct and complete?

2. **Quality** (40%): Is the response helpful, accurate, and appropriate?
   - Is the response clear and easy to understand?
   - Does it provide appropriate detail?
   - Is the tone friendly and helpful?
   - Are there any errors or inconsistencies?

3. **Context Understanding** (20%): Did the agent properly understand the context?
   - Did it remember previous conversation context?
   - Did it apply user preferences correctly?
   - Did it handle temporal references appropriately?"""

    def _format_conversation(self, conversation_log: list) -> str:
        """Format conversation log for prompt."""
        lines = []
        for entry in conversation_log:
            lines.append(f"[User]: {entry.get('user_message', '')}")
            lines.append(f"[Agent]: {entry.get('agent_response', '')}")
            lines.append("")  # Blank line between turns
        return "\n".join(lines)

    def _format_tool_calls(self, tool_calls: list) -> str:
        """Format tool calls for prompt."""
        if not tool_calls:
            return "No tool calls made"

        lines = []
        for idx, tc in enumerate(tool_calls, 1):
            lines.append(f"{idx}. {tc.tool_name}")
            lines.append(f"   Arguments: {json.dumps(tc.arguments, ensure_ascii=False)}")
            lines.append(f"   Timestamp: {tc.timestamp}")
        return "\n".join(lines)

    def _call_llm_with_retry(self, prompt: str) -> str:
        """
        Call LLM API with retry logic.

        Args:
            prompt: Evaluation prompt

        Returns:
            LLM response text

        Raises:
            Exception: If all retries fail
        """
        last_error = None

        for attempt in range(1, self.max_retries + 1):
            try:
                logger.info(f"Calling LLM judge (attempt {attempt}/{self.max_retries})")

                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are an expert evaluator of AI agent performance. Provide objective, fair assessments."
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    temperature=self.temperature,
                    max_tokens=1000
                )

                return response.choices[0].message.content.strip()

            except Exception as e:
                last_error = e
                logger.warning(f"LLM API call failed (attempt {attempt}/{self.max_retries}): {e}")

                if attempt < self.max_retries:
                    time.sleep(self.retry_delay * attempt)  # Exponential backoff

        raise Exception(f"LLM API call failed after {self.max_retries} attempts: {last_error}")

    def _parse_judge_response(self, response: str) -> Dict[str, Any]:
        """
        Parse JSON response from LLM judge.

        Args:
            response: Raw LLM response

        Returns:
            Parsed result dict with score, passed, reasoning

        Raises:
            ValueError: If response cannot be parsed
        """
        try:
            # Try to extract JSON from response (in case there's extra text)
            json_start = response.find("{")
            json_end = response.rfind("}") + 1

            if json_start == -1 or json_end == 0:
                raise ValueError("No JSON object found in response")

            json_str = response[json_start:json_end]
            parsed = json.loads(json_str)

            # Validate required fields
            if "score" not in parsed:
                raise ValueError("Missing 'score' field in response")
            if "passed" not in parsed:
                raise ValueError("Missing 'passed' field in response")
            if "reasoning" not in parsed:
                raise ValueError("Missing 'reasoning' field in response")

            # Validate score range
            score = float(parsed["score"])
            if not (1.0 <= score <= 10.0):
                raise ValueError(f"Score {score} out of valid range [1, 10]")

            return {
                "score": score,
                "passed": bool(parsed["passed"]),
                "reasoning": str(parsed["reasoning"]),
                "correctness_notes": parsed.get("correctness_notes", ""),
                "quality_notes": parsed.get("quality_notes", ""),
                "context_notes": parsed.get("context_notes", "")
            }

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            logger.error(f"Response was: {response}")
            raise ValueError(f"Invalid JSON in judge response: {e}")
        except Exception as e:
            logger.error(f"Failed to parse judge response: {e}")
            raise ValueError(f"Failed to parse judge response: {e}")

    def _save_judge_log(
        self,
        chat_id: str,
        scenario: TestScenario,
        conversation_result: ConversationResult,
        judge_prompt: str,
        judge_response: str,
        parsed_result: Dict[str, Any]
    ):
        """
        Save comprehensive judge evaluation log for human review.

        Args:
            chat_id: Chat ID for this test run
            scenario: Test scenario
            conversation_result: Conversation result
            judge_prompt: Prompt sent to judge
            judge_response: Raw judge response
            parsed_result: Parsed evaluation result
        """
        try:
            log_path = Path(f"test_data/{chat_id}/artifacts")
            log_path.mkdir(parents=True, exist_ok=True)

            log_file = log_path / f"run_{conversation_result.run_id:02d}_judge_eval.json"

            log_data = {
                "scenario_id": scenario.scenario_id,
                "scenario_name": scenario.name,
                "run_id": conversation_result.run_id,
                "timestamp": datetime.now().isoformat(),
                "judge_config": {
                    "model": self.model,
                    "temperature": self.temperature
                },
                "evaluation_criteria": scenario.evaluation_criteria,
                "judge_prompt": judge_prompt,
                "judge_response": judge_response,
                "parsed_evaluation": parsed_result,
                "conversation_summary": {
                    "num_turns": len(conversation_result.conversation_log),
                    "num_tool_calls": len(conversation_result.tool_calls),
                    "success": conversation_result.success
                }
            }

            with open(log_file, 'w', encoding='utf-8') as f:
                json.dump(log_data, f, ensure_ascii=False, indent=2)

            logger.info(f"Judge evaluation log saved to: {log_file}")

        except Exception as e:
            logger.error(f"Failed to save judge log: {e}")
