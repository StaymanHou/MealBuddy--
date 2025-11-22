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
        Save test artifacts for debugging.

        Args:
            storage_path: Path to storage directory
            scenario: Test scenario
            conversation_log: Conversation log
            run_id: Run number
        """
        artifacts_dir = Path(storage_path) / "artifacts"
        artifacts_dir.mkdir(parents=True, exist_ok=True)

        # Save conversation log
        log_file = artifacts_dir / f"run_{run_id:02d}_conversation.json"
        try:
            with open(log_file, 'w', encoding='utf-8') as f:
                json.dump({
                    "scenario_id": scenario.scenario_id,
                    "scenario_name": scenario.name,
                    "run_id": run_id,
                    "conversation_log": conversation_log
                }, f, ensure_ascii=False, indent=2)
            logger.debug(f"Saved conversation log to: {log_file}")
        except Exception as e:
            logger.warning(f"Failed to save artifacts: {e}")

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
