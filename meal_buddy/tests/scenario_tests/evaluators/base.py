"""
Base evaluator interface for test scenarios.

This module defines the abstract base class that all evaluators must implement.
"""

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..models import TestScenario, ConversationResult, EvaluationResult


class Evaluator(ABC):
    """
    Abstract base class for all evaluators.

    Evaluators assess whether a conversation result meets the
    expected outcomes defined in a test scenario.
    """

    @abstractmethod
    def evaluate(
        self,
        scenario: "TestScenario",
        conversation_result: "ConversationResult"
    ) -> "EvaluationResult":
        """
        Evaluate a conversation result against scenario expectations.

        Args:
            scenario: Original test scenario with expected outcomes
            conversation_result: Result of executing the conversation

        Returns:
            EvaluationResult with pass/fail, score, and reasoning
        """
        pass
