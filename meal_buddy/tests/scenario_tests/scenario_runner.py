"""
Scenario runner for executing test scenarios with statistical aggregation.

This module provides the ScenarioRunner class that executes test scenarios
multiple times and aggregates results for statistical confidence.
"""

import logging
import time
import uuid
import os
import sys
import importlib.util
from typing import List, Optional, TYPE_CHECKING
from datetime import datetime

# Load models dynamically to avoid circular imports
_current_dir = os.path.dirname(os.path.abspath(__file__))

def _load_module(module_name, file_name):
    """Load a module from file path."""
    module_path = os.path.join(_current_dir, file_name)
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

# Load required modules
_models = _load_module("integration_models", "models.py")
_test_harness_module = _load_module("integration_test_harness", "test_harness.py")
_evaluators_base = _load_module("integration_evaluators_base", os.path.join("evaluators", "base.py"))

TestScenario = _models.TestScenario
RunResult = _models.RunResult
StatisticalResult = _models.StatisticalResult
ConversationResult = _models.ConversationResult
EvaluationResult = _models.EvaluationResult
EvaluatorType = _models.EvaluatorType
TestHarness = _test_harness_module.TestHarness
Evaluator = _evaluators_base.Evaluator

logger = logging.getLogger(__name__)


class ScenarioRunner:
    """
    Executes test scenarios multiple times and aggregates results.

    The runner ensures isolation between runs and provides
    statistical confidence through multiple executions.
    """

    def __init__(
        self,
        test_harness: Optional[TestHarness] = None,
        evaluator_registry: Optional[dict] = None
    ):
        """
        Initialize the scenario runner.

        Args:
            test_harness: TestHarness instance for executing conversations
            evaluator_registry: Dictionary mapping EvaluatorType to Evaluator instances
        """
        self.test_harness = test_harness or TestHarness()
        self.evaluator_registry = evaluator_registry or {}
        logger.info("ScenarioRunner initialized")

    def register_evaluator(self, evaluator_type: EvaluatorType, evaluator: Evaluator):
        """
        Register an evaluator for a specific type.

        Args:
            evaluator_type: Type of evaluator
            evaluator: Evaluator instance
        """
        self.evaluator_registry[evaluator_type] = evaluator
        logger.debug(f"Registered evaluator: {evaluator_type.value}")

    def run_scenario(
        self,
        scenario: TestScenario,
        num_runs: int = 5
    ) -> StatisticalResult:
        """
        Run a scenario multiple times and aggregate results.

        Args:
            scenario: Test scenario to run
            num_runs: Number of times to execute the scenario

        Returns:
            StatisticalResult with aggregated metrics
        """
        logger.info(f"Running scenario '{scenario.name}' ({scenario.scenario_id}) {num_runs} times")
        start_time = time.time()

        individual_results: List[RunResult] = []

        for run_id in range(1, num_runs + 1):
            try:
                run_result = self._execute_single_run(scenario, run_id)
                individual_results.append(run_result)

                status = "✅ PASSED" if run_result.passed else "❌ FAILED"
                score_info = f" (score: {run_result.score:.1f})" if run_result.score else ""
                logger.info(
                    f"  Run {run_id}/{num_runs}: {status}{score_info} "
                    f"({run_result.total_time_seconds:.1f}s)"
                )

            except Exception as e:
                logger.error(f"  Run {run_id}/{num_runs}: ERROR - {e}")
                # Create a failed run result
                individual_results.append(self._create_failed_run_result(scenario, run_id, str(e)))

        # Aggregate results
        statistical_result = self._aggregate_results(scenario, individual_results)

        elapsed = time.time() - start_time
        logger.info(
            f"Scenario '{scenario.name}' completed: "
            f"pass_rate={statistical_result.pass_rate:.1%}, "
            f"avg_time={statistical_result.avg_execution_time:.1f}s, "
            f"total_time={elapsed:.1f}s"
        )

        return statistical_result

    def _execute_single_run(
        self,
        scenario: TestScenario,
        run_id: int
    ) -> RunResult:
        """
        Execute a single run of a scenario.

        Args:
            scenario: Test scenario
            run_id: Run identifier (1-indexed)

        Returns:
            RunResult with conversation and evaluation results
        """
        logger.debug(f"Executing run {run_id} for scenario {scenario.scenario_id}")

        # Generate unique chat_id for this run
        chat_id = f"test_{scenario.scenario_id}_run{run_id:02d}_{uuid.uuid4().hex[:8]}"

        # Execute conversation
        conversation_result = self.test_harness.execute_conversation(
            scenario=scenario,
            chat_id=chat_id,
            run_id=run_id
        )

        # Evaluate result
        evaluation_result = self._evaluate_conversation(scenario, conversation_result)

        # Create combined result
        run_result = RunResult(
            scenario_id=scenario.scenario_id,
            run_id=run_id,
            conversation_result=conversation_result,
            evaluation_result=evaluation_result
        )

        return run_result

    def _evaluate_conversation(
        self,
        scenario: TestScenario,
        conversation_result: ConversationResult
    ) -> EvaluationResult:
        """
        Evaluate a conversation result using the appropriate evaluator.

        Args:
            scenario: Original test scenario
            conversation_result: Result of conversation execution

        Returns:
            EvaluationResult from the evaluator
        """
        evaluator_type = scenario.evaluator_type
        evaluator = self.evaluator_registry.get(evaluator_type)

        if evaluator is None:
            logger.warning(
                f"No evaluator registered for {evaluator_type.value}, "
                f"using default pass/fail based on conversation success"
            )
            return EvaluationResult(
                scenario_id=scenario.scenario_id,
                run_id=conversation_result.run_id,
                evaluator_type=evaluator_type,
                passed=conversation_result.success,
                reasoning="No evaluator available, using conversation success status"
            )

        # Execute evaluation
        start_time = time.time()
        try:
            eval_result = evaluator.evaluate(scenario, conversation_result)
            eval_result.evaluation_time_seconds = time.time() - start_time
            return eval_result

        except Exception as e:
            logger.error(f"Evaluation failed: {e}")
            return EvaluationResult(
                scenario_id=scenario.scenario_id,
                run_id=conversation_result.run_id,
                evaluator_type=evaluator_type,
                passed=False,
                reasoning=f"Evaluation error: {str(e)}",
                evaluation_time_seconds=time.time() - start_time
            )

    def _aggregate_results(
        self,
        scenario: TestScenario,
        individual_results: List[RunResult]
    ) -> StatisticalResult:
        """
        Aggregate individual run results into statistical summary.

        Args:
            scenario: Original test scenario
            individual_results: List of individual run results

        Returns:
            StatisticalResult with aggregated metrics
        """
        statistical_result = StatisticalResult(
            scenario_id=scenario.scenario_id,
            scenario_name=scenario.name,
            category=scenario.category,
            num_runs=len(individual_results),
            individual_results=individual_results
        )

        # __post_init__ of StatisticalResult calculates all metrics
        return statistical_result

    def _create_failed_run_result(
        self,
        scenario: TestScenario,
        run_id: int,
        error_message: str
    ) -> RunResult:
        """
        Create a failed run result when execution raises an exception.

        Args:
            scenario: Test scenario
            run_id: Run identifier
            error_message: Error message

        Returns:
            RunResult marked as failed
        """
        conversation_result = ConversationResult(
            scenario_id=scenario.scenario_id,
            run_id=run_id,
            chat_id=f"test_{scenario.scenario_id}_run{run_id:02d}_failed",
            storage_path="",
            conversation_log=[],
            tool_calls=[],
            execution_time_seconds=0.0,
            success=False,
            error_message=error_message
        )

        evaluation_result = EvaluationResult(
            scenario_id=scenario.scenario_id,
            run_id=run_id,
            evaluator_type=scenario.evaluator_type,
            passed=False,
            reasoning=f"Execution failed: {error_message}"
        )

        return RunResult(
            scenario_id=scenario.scenario_id,
            run_id=run_id,
            conversation_result=conversation_result,
            evaluation_result=evaluation_result
        )

    def run_multiple_scenarios(
        self,
        scenarios: List[TestScenario],
        num_runs: int = 5
    ) -> List[StatisticalResult]:
        """
        Run multiple scenarios sequentially.

        Args:
            scenarios: List of scenarios to run
            num_runs: Number of times to execute each scenario

        Returns:
            List of StatisticalResult for each scenario
        """
        logger.info(f"Running {len(scenarios)} scenarios with {num_runs} runs each")
        results = []

        for i, scenario in enumerate(scenarios, 1):
            logger.info(f"[{i}/{len(scenarios)}] Starting scenario: {scenario.name}")
            result = self.run_scenario(scenario, num_runs)
            results.append(result)

        logger.info(f"Completed all {len(scenarios)} scenarios")
        return results
