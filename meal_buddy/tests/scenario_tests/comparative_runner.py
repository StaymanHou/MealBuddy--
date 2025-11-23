"""
Comparative scenario runner for executing scenarios across multiple configurations.

This module enables side-by-side comparison of different agent configurations
(models, temperatures, prompts, etc.) by running the same scenarios across all
configurations and collecting comparative results.
"""

import logging
import time
import json
import uuid
from typing import List, Dict, Optional
from datetime import datetime
from pathlib import Path
import os
import importlib.util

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
_models = _load_module("comparative_models", "models.py")
_scenario_runner_module = _load_module("comparative_scenario_runner", "scenario_runner.py")
_config_registry_module = _load_module("comparative_config_registry", "configuration_registry.py")

AgentConfiguration = _models.AgentConfiguration
ComparisonRun = _models.ComparisonRun
TestScenario = _models.TestScenario
StatisticalResult = _models.StatisticalResult
ScenarioRunner = _scenario_runner_module.ScenarioRunner
ConfigurationRegistry = _config_registry_module.ConfigurationRegistry

logger = logging.getLogger(__name__)


class ComparativeRunner:
    """
    Runs scenarios across multiple agent configurations for comparison.

    This runner enables systematic comparison of different agent setups
    (models, temperatures, prompts, tools, etc.) by executing the same
    scenarios across all configurations and collecting comparative results.
    """

    def __init__(
        self,
        configuration_registry: ConfigurationRegistry,
        scenario_runner: ScenarioRunner,
        results_dir: Optional[str] = None
    ):
        """
        Initialize the comparative runner.

        Args:
            configuration_registry: Registry of agent configurations
            scenario_runner: ScenarioRunner for executing scenarios
            results_dir: Directory to save comparison results
        """
        self.config_registry = configuration_registry
        self.scenario_runner = scenario_runner
        self.results_dir = results_dir or "test_data/comparisons"

        # Create results directory
        Path(self.results_dir).mkdir(parents=True, exist_ok=True)

        logger.info(f"ComparativeRunner initialized with {len(self.config_registry)} configurations")

    def run_comparison(
        self,
        scenario_ids: List[str],
        scenarios_dict: Dict[str, TestScenario],
        config_ids: List[str],
        num_runs: int = 5,
        comparison_name: Optional[str] = None
    ) -> ComparisonRun:
        """
        Run scenarios across multiple configurations for comparison.

        Args:
            scenario_ids: List of scenario IDs to run
            scenarios_dict: Dictionary mapping scenario_id -> TestScenario
            config_ids: List of configuration IDs to compare
            num_runs: Number of runs per scenario (for statistical confidence)
            comparison_name: Optional name for this comparison run

        Returns:
            ComparisonRun with results for all config/scenario combinations
        """
        # Generate unique run ID
        run_id = f"comparison_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
        comparison_name = comparison_name or f"Comparison: {', '.join(config_ids[:3])}"

        logger.info(
            f"Starting comparison run: {run_id}\n"
            f"  Configurations: {config_ids}\n"
            f"  Scenarios: {len(scenario_ids)}\n"
            f"  Runs per scenario: {num_runs}"
        )

        start_time = time.time()

        # Validate configurations
        configurations = {}
        for config_id in config_ids:
            try:
                config = self.config_registry.get(config_id)
                configurations[config_id] = config
                logger.debug(f"  Loaded config: {config_id} ({config.name})")
            except KeyError as e:
                logger.error(f"Configuration not found: {config_id}")
                raise ValueError(f"Configuration '{config_id}' not found in registry") from e

        # Validate scenarios
        for scenario_id in scenario_ids:
            if scenario_id not in scenarios_dict:
                raise ValueError(f"Scenario '{scenario_id}' not found in scenarios_dict")

        # Run scenarios for each configuration
        results: Dict[str, Dict[str, StatisticalResult]] = {}

        for config_idx, config_id in enumerate(config_ids, 1):
            logger.info(f"\n[{config_idx}/{len(config_ids)}] Running configuration: {config_id}")
            config = configurations[config_id]

            # Run all scenarios with this configuration
            config_results = self._run_scenarios_with_config(
                scenario_ids=scenario_ids,
                scenarios_dict=scenarios_dict,
                config=config,
                num_runs=num_runs
            )

            results[config_id] = config_results

            # Log summary
            pass_rates = [r.pass_rate for r in config_results.values()]
            avg_pass_rate = sum(pass_rates) / len(pass_rates) if pass_rates else 0.0
            logger.info(
                f"  Config '{config_id}' completed: "
                f"avg_pass_rate={avg_pass_rate:.1%}, "
                f"scenarios={len(config_results)}"
            )

        # Calculate total execution time
        total_time = time.time() - start_time

        # Create ComparisonRun object
        comparison_run = ComparisonRun(
            run_id=run_id,
            timestamp=datetime.now().isoformat(),
            configurations=configurations,
            scenario_ids=scenario_ids,
            results=results,
            num_runs_per_scenario=num_runs,
            total_execution_time=total_time
        )

        # Save comparison run
        self._save_comparison_run(comparison_run)

        logger.info(
            f"\nComparison run completed: {run_id}\n"
            f"  Total time: {total_time:.1f}s\n"
            f"  Total scenarios: {len(scenario_ids)}\n"
            f"  Total configurations: {len(config_ids)}\n"
            f"  Total runs: {len(scenario_ids) * len(config_ids) * num_runs}"
        )

        return comparison_run

    def _run_scenarios_with_config(
        self,
        scenario_ids: List[str],
        scenarios_dict: Dict[str, TestScenario],
        config: AgentConfiguration,
        num_runs: int
    ) -> Dict[str, StatisticalResult]:
        """
        Run multiple scenarios with a specific configuration.

        Args:
            scenario_ids: List of scenario IDs to run
            scenarios_dict: Dictionary mapping scenario_id -> TestScenario
            config: AgentConfiguration to use
            num_runs: Number of runs per scenario

        Returns:
            Dictionary mapping scenario_id -> StatisticalResult
        """
        results = {}

        for scenario_idx, scenario_id in enumerate(scenario_ids, 1):
            logger.info(
                f"    [{scenario_idx}/{len(scenario_ids)}] Scenario: {scenario_id}"
            )

            # Get base scenario and apply configuration
            base_scenario = scenarios_dict[scenario_id]
            configured_scenario = self._apply_config_to_scenario(base_scenario, config)

            # Run scenario
            try:
                statistical_result = self.scenario_runner.run_scenario(
                    scenario=configured_scenario,
                    num_runs=num_runs
                )
                results[scenario_id] = statistical_result

                logger.info(
                    f"      Result: pass_rate={statistical_result.pass_rate:.1%}, "
                    f"avg_time={statistical_result.avg_execution_time:.1f}s"
                )

            except Exception as e:
                logger.error(f"      Error running scenario {scenario_id}: {e}")
                # Create a failed result
                results[scenario_id] = self._create_failed_statistical_result(
                    base_scenario, config, num_runs, str(e)
                )

        return results

    def _apply_config_to_scenario(
        self,
        base_scenario: TestScenario,
        config: AgentConfiguration
    ) -> TestScenario:
        """
        Apply agent configuration to a test scenario.

        Creates a modified copy of the scenario with the configuration's
        model parameters (model, temperature, max_tokens, top_p).

        Args:
            base_scenario: Original test scenario
            config: AgentConfiguration to apply

        Returns:
            New TestScenario with configuration applied
        """
        # Create a copy of the scenario with updated model_config
        configured_scenario = TestScenario(
            scenario_id=base_scenario.scenario_id,
            name=base_scenario.name,
            category=base_scenario.category,
            description=base_scenario.description,
            conversation=base_scenario.conversation,
            evaluator_type=base_scenario.evaluator_type,
            model_config=config.to_model_config(),  # Use config's model parameters
            metadata={
                **base_scenario.metadata,
                "config_id": config.config_id,
                "config_name": config.name
            },
            evaluation_criteria=base_scenario.evaluation_criteria
        )

        return configured_scenario

    def _create_failed_statistical_result(
        self,
        scenario: TestScenario,
        config: AgentConfiguration,
        num_runs: int,
        error_message: str
    ) -> StatisticalResult:
        """
        Create a failed StatisticalResult when scenario execution fails.

        Args:
            scenario: Test scenario
            config: AgentConfiguration that was used
            num_runs: Number of runs attempted
            error_message: Error message

        Returns:
            StatisticalResult marked as failed
        """
        # Use already loaded models
        RunResult = _models.RunResult
        ConversationResult = _models.ConversationResult
        EvaluationResult = _models.EvaluationResult

        # Create failed run results
        failed_runs = []
        for run_id in range(1, num_runs + 1):
            conv_result = ConversationResult(
                scenario_id=scenario.scenario_id,
                run_id=run_id,
                chat_id=f"failed_{scenario.scenario_id}_{run_id}",
                storage_path="",
                conversation_log=[],
                tool_calls=[],
                execution_time_seconds=0.0,
                success=False,
                error_message=error_message
            )

            eval_result = EvaluationResult(
                scenario_id=scenario.scenario_id,
                run_id=run_id,
                evaluator_type=scenario.evaluator_type,
                passed=False,
                reasoning=f"Execution failed: {error_message}"
            )

            run_result = RunResult(
                scenario_id=scenario.scenario_id,
                run_id=run_id,
                conversation_result=conv_result,
                evaluation_result=eval_result
            )

            failed_runs.append(run_result)

        # Create statistical result
        statistical_result = StatisticalResult(
            scenario_id=scenario.scenario_id,
            scenario_name=scenario.name,
            category=scenario.category,
            num_runs=num_runs,
            individual_results=failed_runs
        )

        return statistical_result

    def _save_comparison_run(self, comparison_run: ComparisonRun):
        """
        Save ComparisonRun to disk for later analysis.

        Saves:
        - Full comparison results (config_id -> scenario_id -> StatisticalResult)
        - Configuration details
        - Execution metadata

        Args:
            comparison_run: ComparisonRun to save
        """
        # Create run directory
        run_dir = Path(self.results_dir) / comparison_run.run_id
        run_dir.mkdir(parents=True, exist_ok=True)

        # Save comparison metadata
        metadata_file = run_dir / "comparison_metadata.json"
        metadata = {
            "run_id": comparison_run.run_id,
            "timestamp": comparison_run.timestamp,
            "num_runs_per_scenario": comparison_run.num_runs_per_scenario,
            "total_execution_time": comparison_run.total_execution_time,
            "scenario_ids": comparison_run.scenario_ids,
            "configuration_ids": list(comparison_run.configurations.keys()),
            "configurations": {
                config_id: {
                    "config_id": config.config_id,
                    "name": config.name,
                    "description": config.description,
                    "model": config.model,
                    "temperature": config.temperature,
                    "tags": config.tags
                }
                for config_id, config in comparison_run.configurations.items()
            }
        }

        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)

        # Save detailed results for each configuration
        for config_id, scenario_results in comparison_run.results.items():
            config_file = run_dir / f"results_{config_id}.json"

            results_data = {
                "config_id": config_id,
                "scenarios": {
                    scenario_id: result.to_dict()
                    for scenario_id, result in scenario_results.items()
                }
            }

            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(results_data, f, ensure_ascii=False, indent=2)

        # Save summary comparison table
        summary_file = run_dir / "comparison_summary.json"
        summary = self._generate_comparison_summary(comparison_run)

        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)

        logger.info(f"Saved comparison run to: {run_dir}")

    def _generate_comparison_summary(self, comparison_run: ComparisonRun) -> Dict:
        """
        Generate a summary table comparing all configurations across scenarios.

        Args:
            comparison_run: ComparisonRun with results

        Returns:
            Dictionary with comparison summary
        """
        summary = {
            "run_id": comparison_run.run_id,
            "timestamp": comparison_run.timestamp,
            "configurations": list(comparison_run.configurations.keys()),
            "scenarios": comparison_run.scenario_ids,
            "scenario_results": []
        }

        # For each scenario, compare all configs
        for scenario_id in comparison_run.scenario_ids:
            scenario_comparison = {
                "scenario_id": scenario_id,
                "configs": {}
            }

            for config_id in comparison_run.configurations.keys():
                result = comparison_run.results[config_id].get(scenario_id)
                if result:
                    scenario_comparison["configs"][config_id] = {
                        "pass_rate": result.pass_rate,
                        "avg_score": result.avg_score,
                        "avg_execution_time": result.avg_execution_time
                    }

            summary["scenario_results"].append(scenario_comparison)

        # Calculate overall metrics per config
        config_overall = {}
        for config_id in comparison_run.configurations.keys():
            results = list(comparison_run.results[config_id].values())
            if results:
                config_overall[config_id] = {
                    "avg_pass_rate": sum(r.pass_rate for r in results) / len(results),
                    "avg_execution_time": sum(r.avg_execution_time for r in results) / len(results),
                    "scenarios_run": len(results)
                }

        summary["overall_metrics"] = config_overall

        return summary

    def load_comparison_run(self, run_id: str) -> ComparisonRun:
        """
        Load a previously saved ComparisonRun from disk.

        Args:
            run_id: Comparison run ID

        Returns:
            ComparisonRun object

        Raises:
            FileNotFoundError: If run directory doesn't exist
        """
        run_dir = Path(self.results_dir) / run_id
        if not run_dir.exists():
            raise FileNotFoundError(f"Comparison run not found: {run_id}")

        # Load metadata
        metadata_file = run_dir / "comparison_metadata.json"
        with open(metadata_file, 'r', encoding='utf-8') as f:
            metadata = json.load(f)

        # Load configurations
        configurations = {}
        for config_id, config_data in metadata["configurations"].items():
            # Reconstruct AgentConfiguration
            config = AgentConfiguration(
                config_id=config_data["config_id"],
                name=config_data["name"],
                description=config_data["description"],
                model=config_data["model"],
                temperature=config_data["temperature"],
                tags=config_data["tags"]
            )
            configurations[config_id] = config

        # Load results (simplified - would need full StatisticalResult reconstruction)
        # For now, just return metadata
        comparison_run = ComparisonRun(
            run_id=metadata["run_id"],
            timestamp=metadata["timestamp"],
            configurations=configurations,
            scenario_ids=metadata["scenario_ids"],
            results={},  # Would need full reconstruction
            num_runs_per_scenario=metadata["num_runs_per_scenario"],
            total_execution_time=metadata["total_execution_time"]
        )

        logger.info(f"Loaded comparison run: {run_id}")
        return comparison_run
