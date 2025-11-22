"""
Test harness for executing conversations with the MealBuddy agent.

This module provides the core infrastructure for running test scenarios,
capturing tool calls, and collecting artifacts for evaluation.
"""

import sys
import os
import logging
import time
import json
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path

# Add src directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from meal_buddy.storage.local_filesystem_service import LocalFileSystemService
from meal_buddy.storage.chat_data_manager import ChatDataManager

# Import models from same directory
import importlib.util
import inspect
_current_dir = os.path.dirname(os.path.abspath(__file__))
_models_path = os.path.join(_current_dir, 'models.py')
_spec = importlib.util.spec_from_file_location("integration_models", _models_path)
_models_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_models_module)

TestScenario = _models_module.TestScenario
ConversationResult = _models_module.ConversationResult
ConversationTurn = _models_module.ConversationTurn
ToolCall = _models_module.ToolCall

logger = logging.getLogger(__name__)


class TestHarness:
    """
    Test harness for executing agent conversations in isolation.

    The harness creates an isolated test environment for each conversation,
    using LocalFileSystemService for fast, isolated storage.
    """

    def __init__(
        self,
        base_test_data_path: Optional[str] = None
    ):
        """
        Initialize the test harness.

        Args:
            base_test_data_path: Base path for test data storage
        """
        self.base_test_data_path = base_test_data_path or "test_data/integration"
        logger.info(f"TestHarness initialized with base path: {self.base_test_data_path}")

    def execute_conversation(
        self,
        scenario: TestScenario,
        chat_id: str,
        run_id: int
    ) -> ConversationResult:
        """
        Execute a complete conversation scenario.

        Args:
            scenario: Test scenario to execute
            chat_id: Unique chat ID for this test run
            run_id: Run number

        Returns:
            ConversationResult with conversation log, tool calls, and metadata
        """
        logger.info(f"Executing conversation for scenario: {scenario.scenario_id}, run {run_id}")
        start_time = time.time()

        # Create isolated storage for this run
        storage_path = f"{self.base_test_data_path}/{chat_id}"
        storage_service = LocalFileSystemService(base_path=storage_path)

        # Initialize chat data manager with local storage
        data_manager = ChatDataManager(
            chat_id=chat_id,
            storage_service=storage_service
        )

        # Initialize chat (simulating first-time setup)
        data_manager.initialize_chat(
            chat_type='private',
            chat_title=f"Test: {scenario.name}",
            first_user_id='user_001',
            first_username='test_user',
            first_name='Test User'
        )

        # Track conversation state
        conversation_log: List[Dict[str, Any]] = []
        tool_calls: List[ToolCall] = []
        success = True
        error_message = None

        try:
            # Execute each conversation turn
            for turn_idx, turn in enumerate(scenario.conversation, 1):
                logger.debug(f"  Turn {turn_idx}/{len(scenario.conversation)}: {turn.user_message[:50]}...")

                # Execute turn and capture response
                turn_result = self._execute_turn(
                    turn=turn,
                    chat_id=chat_id,
                    data_manager=data_manager,
                    model_config=scenario.model_config,
                    turn_number=turn_idx
                )

                # Add to conversation log
                conversation_log.append({
                    "turn": turn_idx,
                    "user_message": turn.user_message,
                    "user_id": turn.user_id,
                    "username": turn.username,
                    "bot_response": turn_result["bot_response"],
                    "tool_calls": turn_result["tool_calls"],
                    "timestamp": turn.timestamp or datetime.now().isoformat(),
                    "execution_time_seconds": turn_result["execution_time"]
                })

                # Track tool calls
                tool_calls.extend(turn_result["tool_calls_objects"])

                # Check if turn succeeded
                if turn_result.get("error"):
                    success = False
                    error_message = turn_result["error"]
                    break

        except Exception as e:
            logger.error(f"Error executing conversation: {e}", exc_info=True)
            success = False
            error_message = str(e)

        # Calculate execution time
        execution_time = time.time() - start_time

        # Save artifacts for debugging
        self._save_artifacts(
            storage_path=storage_path,
            scenario=scenario,
            conversation_log=conversation_log,
            run_id=run_id
        )

        # Create result
        result = ConversationResult(
            scenario_id=scenario.scenario_id,
            run_id=run_id,
            chat_id=chat_id,
            storage_path=storage_path,
            conversation_log=conversation_log,
            tool_calls=tool_calls,
            execution_time_seconds=execution_time,
            success=success,
            error_message=error_message
        )

        logger.info(
            f"Conversation completed: success={success}, "
            f"turns={len(conversation_log)}, "
            f"tools_called={len(tool_calls)}, "
            f"time={execution_time:.2f}s"
        )

        return result

    def _execute_turn(
        self,
        turn: ConversationTurn,
        chat_id: str,
        data_manager: ChatDataManager,
        model_config: Dict[str, Any],
        turn_number: int
    ) -> Dict[str, Any]:
        """
        Execute a single conversation turn.

        Args:
            turn: ConversationTurn with user message
            chat_id: Chat ID
            data_manager: ChatDataManager for this test
            model_config: Model configuration
            turn_number: Turn number in conversation

        Returns:
            Dictionary with bot response, tool calls, and timing
        """
        start_time = time.time()

        try:
            # Import crew factory here to avoid circular imports
            from meal_buddy.crew_factory import create_mealbuddy_crew

            # Parse timestamp if provided
            if turn.timestamp:
                message_timestamp = datetime.fromisoformat(turn.timestamp)
            else:
                message_timestamp = datetime.now()

            # Create crew for this turn
            crew = create_mealbuddy_crew(
                chat_id=chat_id,
                user_id=turn.user_id,
                username=turn.username,
                user_message=turn.user_message,
                message_timestamp=message_timestamp
            )

            # Execute crew
            result = crew.kickoff()
            bot_response = result.raw if hasattr(result, 'raw') else str(result)

            # Extract tool calls from crew execution
            # Note: CrewAI doesn't directly expose tool calls, so we infer from the result
            tool_calls = self._extract_tool_calls_from_result(result)
            tool_calls_objects = [
                ToolCall(
                    tool_name=tc["tool"],
                    arguments=tc["args"],
                    result=tc["result"],
                    timestamp=datetime.now().isoformat()
                )
                for tc in tool_calls
            ]

            execution_time = time.time() - start_time

            return {
                "bot_response": bot_response,
                "tool_calls": tool_calls,
                "tool_calls_objects": tool_calls_objects,
                "execution_time": execution_time,
                "error": None
            }

        except Exception as e:
            logger.error(f"Error executing turn: {e}", exc_info=True)
            execution_time = time.time() - start_time
            return {
                "bot_response": f"Error: {str(e)}",
                "tool_calls": [],
                "tool_calls_objects": [],
                "execution_time": execution_time,
                "error": str(e)
            }

    def _extract_tool_calls_from_result(self, result: Any) -> List[Dict[str, Any]]:
        """
        Extract tool calls from crew execution result.

        Note: This is a simplified implementation. CrewAI's tool call tracking
        would need to be enhanced for production use.

        Args:
            result: Crew execution result

        Returns:
            List of tool call dictionaries
        """
        # For now, return empty list
        # In a full implementation, this would parse crew execution logs
        # or hook into tool execution to capture calls
        return []

    def _save_artifacts(
        self,
        storage_path: str,
        scenario: TestScenario,
        conversation_log: List[Dict[str, Any]],
        run_id: int
    ):
        """
        Save comprehensive test artifacts for debugging and human review.

        Saves:
        - Full conversation log with expected outcomes
        - Tool calls made by agent
        - Final data state (family profile, meal plans, etc.)
        - Model configuration
        - Timestamps and execution metrics

        Args:
            storage_path: Path to storage directory
            scenario: Test scenario
            conversation_log: Conversation log
            run_id: Run number
        """
        artifacts_dir = Path(storage_path) / "artifacts"
        artifacts_dir.mkdir(parents=True, exist_ok=True)

        # Save comprehensive conversation log
        log_file = artifacts_dir / f"run_{run_id:02d}_conversation.json"
        try:
            # Build comprehensive log data
            conversation_turns = []
            for idx, log_entry in enumerate(conversation_log, 1):
                # Get expected outcomes for this turn (if any)
                expected_actions = []
                expected_outcomes = []
                if idx <= len(scenario.conversation):
                    turn_def = scenario.conversation[idx - 1]
                    expected_actions = turn_def.expected_actions
                    expected_outcomes = turn_def.expected_outcomes

                conversation_turns.append({
                    "turn_id": idx,
                    "user_message": log_entry.get("user_message", ""),
                    "agent_response": log_entry.get("bot_response", ""),
                    "tool_calls": log_entry.get("tool_calls", []),
                    "expected_actions": expected_actions,
                    "expected_outcomes": expected_outcomes,
                    "execution_time_seconds": log_entry.get("execution_time_seconds", 0.0),
                    "timestamp": log_entry.get("timestamp", "")
                })

            # Capture final data state
            final_data_state = self._capture_data_state(storage_path)

            log_data = {
                "scenario_id": scenario.scenario_id,
                "scenario_name": scenario.name,
                "scenario_description": scenario.description,
                "scenario_category": scenario.category,
                "run_id": run_id,
                "timestamp": datetime.now().isoformat(),
                "model_config": scenario.model_config,
                "evaluation_criteria": scenario.evaluation_criteria,
                "conversation_turns": conversation_turns,
                "final_data_state": final_data_state,
                "execution_summary": {
                    "total_turns": len(conversation_log),
                    "total_tool_calls": sum(len(turn.get("tool_calls", [])) for turn in conversation_log),
                    "total_execution_time": sum(turn.get("execution_time_seconds", 0.0) for turn in conversation_log)
                }
            }

            with open(log_file, 'w', encoding='utf-8') as f:
                json.dump(log_data, f, ensure_ascii=False, indent=2)
            logger.debug(f"Saved comprehensive conversation log to: {log_file}")
        except Exception as e:
            logger.warning(f"Failed to save artifacts: {e}")

    def _capture_data_state(self, storage_path: str) -> Dict[str, Any]:
        """
        Capture the final state of all data files for this test.

        Args:
            storage_path: Path to storage directory

        Returns:
            Dictionary with contents of all data files
        """
        data_state = {}

        data_files = [
            "family_profile.json",
            "meal_plans.json",
            "conversation_history.json",
            "cooking_feedback.json"
        ]

        for filename in data_files:
            file_path = Path(storage_path) / filename
            if file_path.exists():
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        data_state[filename] = json.load(f)
                except Exception as e:
                    logger.warning(f"Failed to read {filename}: {e}")
                    data_state[filename] = None
            else:
                data_state[filename] = None

        return data_state

    def cleanup(self, storage_path: str):
        """
        Clean up test data for a specific storage path.

        Args:
            storage_path: Path to clean up
        """
        try:
            storage_service = LocalFileSystemService(base_path=storage_path)
            storage_service.cleanup()
            logger.debug(f"Cleaned up test data: {storage_path}")
        except Exception as e:
            logger.warning(f"Failed to cleanup {storage_path}: {e}")
