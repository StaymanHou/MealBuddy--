"""
Unit tests for ComparativeRunner.

Tests running scenarios across multiple configurations and collecting
comparative results for side-by-side evaluation.
"""

import unittest
import tempfile
import shutil
import json
import os
import sys
import importlib.util
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

# Dynamic imports to avoid module path issues
_current_dir = os.path.dirname(os.path.abspath(__file__))
_parent_dir = os.path.dirname(_current_dir)  # Go up to scenario_tests/

def _load_module(module_name, filename):
    """Load a module from file path."""
    module_path = os.path.join(_parent_dir, filename)
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

# Import required modules
_models = _load_module("test_models", "models.py")
_config_registry_module = _load_module("test_config_registry", "configuration_registry.py")
_comparative_runner_module = _load_module("test_comparative_runner", "comparative_runner.py")

# Extract classes
AgentConfiguration = _models.AgentConfiguration
TestScenario = _models.TestScenario
ConversationTurn = _models.ConversationTurn
EvaluatorType = _models.EvaluatorType
StatisticalResult = _models.StatisticalResult
RunResult = _models.RunResult
ConversationResult = _models.ConversationResult
EvaluationResult = _models.EvaluationResult
ConfigurationRegistry = _config_registry_module.ConfigurationRegistry
ComparativeRunner = _comparative_runner_module.ComparativeRunner

# Mock ScenarioRunner (we don't need to import the real one for unit tests)
class MockScenarioRunner:
    """Mock scenario runner for testing."""
    pass


class TestComparativeRunner(unittest.TestCase):
    """Test cases for ComparativeRunner."""

    def setUp(self):
        """Set up test fixtures."""
        # Create temporary directory for test results
        self.test_dir = tempfile.mkdtemp()

        # Create configuration registry with test configs
        self.registry = ConfigurationRegistry()
        self.config1 = AgentConfiguration(
            config_id="test-config-1",
            name="Test Config 1",
            description="First test configuration",
            model="deepseek-chat",
            temperature=0.7,
            tags=["test"]
        )
        self.config2 = AgentConfiguration(
            config_id="test-config-2",
            name="Test Config 2",
            description="Second test configuration",
            model="deepseek-reasoner",
            temperature=0.3,
            tags=["test"]
        )
        self.registry.register(self.config1)
        self.registry.register(self.config2)

        # Create mock scenario runner
        self.mock_scenario_runner = Mock()

        # Create comparative runner
        self.runner = ComparativeRunner(
            configuration_registry=self.registry,
            scenario_runner=self.mock_scenario_runner,
            results_dir=self.test_dir
        )

        # Create test scenarios
        self.scenario1 = TestScenario(
            scenario_id="scenario-1",
            name="Test Scenario 1",
            category="test",
            description="First test scenario",
            conversation=[
                ConversationTurn(
                    user_message="Test message",
                    expected_actions=["get_family_profile"]
                )
            ],
            evaluator_type=EvaluatorType.LLM_JUDGE,
            model_config={"model": "default", "temperature": 0.5}
        )

        self.scenario2 = TestScenario(
            scenario_id="scenario-2",
            name="Test Scenario 2",
            category="test",
            description="Second test scenario",
            conversation=[
                ConversationTurn(
                    user_message="Another test message",
                    expected_actions=["create_weekly_meal_plan"]
                )
            ],
            evaluator_type=EvaluatorType.LLM_JUDGE,
            model_config={"model": "default", "temperature": 0.5}
        )

        self.scenarios_dict = {
            "scenario-1": self.scenario1,
            "scenario-2": self.scenario2
        }

    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.test_dir)

    def test_initialization(self):
        """Test ComparativeRunner initialization."""
        self.assertEqual(len(self.runner.config_registry), 2)
        self.assertEqual(self.runner.scenario_runner, self.mock_scenario_runner)
        self.assertTrue(Path(self.test_dir).exists())

    def test_apply_config_to_scenario(self):
        """Test applying configuration to scenario."""
        # Apply config1 to scenario1
        configured_scenario = self.runner._apply_config_to_scenario(
            self.scenario1,
            self.config1
        )

        # Verify model config was updated
        self.assertEqual(configured_scenario.model_config["model"], "deepseek-chat")
        self.assertEqual(configured_scenario.model_config["temperature"], 0.7)
        self.assertEqual(configured_scenario.model_config["max_tokens"], 4096)
        self.assertEqual(configured_scenario.model_config["top_p"], 1.0)

        # Verify metadata includes config info
        self.assertEqual(configured_scenario.metadata["config_id"], "test-config-1")
        self.assertEqual(configured_scenario.metadata["config_name"], "Test Config 1")

        # Verify other fields remain unchanged
        self.assertEqual(configured_scenario.scenario_id, self.scenario1.scenario_id)
        self.assertEqual(configured_scenario.name, self.scenario1.name)
        self.assertEqual(configured_scenario.conversation, self.scenario1.conversation)

    def test_apply_different_config_to_scenario(self):
        """Test applying different configuration to scenario."""
        # Apply config2 to scenario1
        configured_scenario = self.runner._apply_config_to_scenario(
            self.scenario1,
            self.config2
        )

        # Verify model config was updated with config2's values
        self.assertEqual(configured_scenario.model_config["model"], "deepseek-reasoner")
        self.assertEqual(configured_scenario.model_config["temperature"], 0.3)

    def test_run_comparison_single_config(self):
        """Test running comparison with single configuration."""
        # Create mock statistical result
        mock_result = StatisticalResult(
            scenario_id="scenario-1",
            scenario_name="Test Scenario 1",
            category="test",
            num_runs=2,
            individual_results=self._create_mock_run_results("scenario-1", 2)
        )

        # Configure mock to return this result
        self.mock_scenario_runner.run_scenario.return_value = mock_result

        # Run comparison
        comparison_run = self.runner.run_comparison(
            scenario_ids=["scenario-1"],
            scenarios_dict=self.scenarios_dict,
            config_ids=["test-config-1"],
            num_runs=2
        )

        # Verify comparison run structure
        self.assertIn("test-config-1", comparison_run.results)
        self.assertIn("scenario-1", comparison_run.results["test-config-1"])
        self.assertEqual(comparison_run.num_runs_per_scenario, 2)
        self.assertEqual(len(comparison_run.scenario_ids), 1)
        self.assertEqual(len(comparison_run.configurations), 1)

        # Verify scenario runner was called with configured scenario
        self.mock_scenario_runner.run_scenario.assert_called_once()
        called_scenario = self.mock_scenario_runner.run_scenario.call_args[1]["scenario"]
        self.assertEqual(called_scenario.model_config["model"], "deepseek-chat")
        self.assertEqual(called_scenario.model_config["temperature"], 0.7)

    def test_run_comparison_multiple_configs(self):
        """Test running comparison with multiple configurations."""
        # Create mock statistical results
        mock_result1 = StatisticalResult(
            scenario_id="scenario-1",
            scenario_name="Test Scenario 1",
            category="test",
            num_runs=2,
            individual_results=self._create_mock_run_results("scenario-1", 2)
        )
        mock_result2 = StatisticalResult(
            scenario_id="scenario-1",
            scenario_name="Test Scenario 1",
            category="test",
            num_runs=2,
            individual_results=self._create_mock_run_results("scenario-1", 2)
        )

        # Configure mock to return results
        self.mock_scenario_runner.run_scenario.side_effect = [mock_result1, mock_result2]

        # Run comparison with 2 configs
        comparison_run = self.runner.run_comparison(
            scenario_ids=["scenario-1"],
            scenarios_dict=self.scenarios_dict,
            config_ids=["test-config-1", "test-config-2"],
            num_runs=2
        )

        # Verify both configs have results
        self.assertIn("test-config-1", comparison_run.results)
        self.assertIn("test-config-2", comparison_run.results)
        self.assertEqual(len(comparison_run.configurations), 2)

        # Verify scenario runner was called twice (once per config)
        self.assertEqual(self.mock_scenario_runner.run_scenario.call_count, 2)

    def test_run_comparison_multiple_scenarios(self):
        """Test running comparison with multiple scenarios."""
        # Create mock results for 2 scenarios
        mock_results = [
            StatisticalResult(
                scenario_id="scenario-1",
                scenario_name="Test Scenario 1",
                category="test",
                num_runs=2,
                individual_results=self._create_mock_run_results("scenario-1", 2)
            ),
            StatisticalResult(
                scenario_id="scenario-2",
                scenario_name="Test Scenario 2",
                category="test",
                num_runs=2,
                individual_results=self._create_mock_run_results("scenario-2", 2)
            )
        ]

        self.mock_scenario_runner.run_scenario.side_effect = mock_results

        # Run comparison
        comparison_run = self.runner.run_comparison(
            scenario_ids=["scenario-1", "scenario-2"],
            scenarios_dict=self.scenarios_dict,
            config_ids=["test-config-1"],
            num_runs=2
        )

        # Verify both scenarios have results
        self.assertIn("scenario-1", comparison_run.results["test-config-1"])
        self.assertIn("scenario-2", comparison_run.results["test-config-1"])
        self.assertEqual(len(comparison_run.scenario_ids), 2)

    def test_run_comparison_all_combinations(self):
        """Test running comparison with multiple configs and scenarios."""
        # Create mock results for 2 configs × 2 scenarios = 4 results
        mock_results = []
        for _ in range(4):
            mock_results.append(
                StatisticalResult(
                    scenario_id="test",
                    scenario_name="Test",
                    category="test",
                    num_runs=2,
                    individual_results=self._create_mock_run_results("test", 2)
                )
            )

        self.mock_scenario_runner.run_scenario.side_effect = mock_results

        # Run comparison
        comparison_run = self.runner.run_comparison(
            scenario_ids=["scenario-1", "scenario-2"],
            scenarios_dict=self.scenarios_dict,
            config_ids=["test-config-1", "test-config-2"],
            num_runs=2
        )

        # Verify all combinations have results
        for config_id in ["test-config-1", "test-config-2"]:
            self.assertIn(config_id, comparison_run.results)
            for scenario_id in ["scenario-1", "scenario-2"]:
                self.assertIn(scenario_id, comparison_run.results[config_id])

        # Verify scenario runner was called 4 times (2 configs × 2 scenarios)
        self.assertEqual(self.mock_scenario_runner.run_scenario.call_count, 4)

    def test_run_comparison_invalid_config(self):
        """Test running comparison with invalid configuration ID."""
        with self.assertRaises(ValueError) as context:
            self.runner.run_comparison(
                scenario_ids=["scenario-1"],
                scenarios_dict=self.scenarios_dict,
                config_ids=["nonexistent-config"],
                num_runs=2
            )

        self.assertIn("not found in registry", str(context.exception))

    def test_run_comparison_invalid_scenario(self):
        """Test running comparison with invalid scenario ID."""
        with self.assertRaises(ValueError) as context:
            self.runner.run_comparison(
                scenario_ids=["nonexistent-scenario"],
                scenarios_dict=self.scenarios_dict,
                config_ids=["test-config-1"],
                num_runs=2
            )

        self.assertIn("not found in scenarios_dict", str(context.exception))

    def test_save_comparison_run(self):
        """Test saving comparison run to disk."""
        # Create mock comparison run
        mock_result = StatisticalResult(
            scenario_id="scenario-1",
            scenario_name="Test Scenario 1",
            category="test",
            num_runs=2,
            individual_results=self._create_mock_run_results("scenario-1", 2)
        )

        self.mock_scenario_runner.run_scenario.return_value = mock_result

        # Run comparison
        comparison_run = self.runner.run_comparison(
            scenario_ids=["scenario-1"],
            scenarios_dict=self.scenarios_dict,
            config_ids=["test-config-1"],
            num_runs=2
        )

        # Verify files were created
        run_dir = Path(self.test_dir) / comparison_run.run_id
        self.assertTrue(run_dir.exists())
        self.assertTrue((run_dir / "comparison_metadata.json").exists())
        self.assertTrue((run_dir / "results_test-config-1.json").exists())
        self.assertTrue((run_dir / "comparison_summary.json").exists())

        # Verify metadata contents
        with open(run_dir / "comparison_metadata.json", 'r') as f:
            metadata = json.load(f)

        self.assertEqual(metadata["run_id"], comparison_run.run_id)
        self.assertIn("test-config-1", metadata["configuration_ids"])
        self.assertIn("scenario-1", metadata["scenario_ids"])

    def test_generate_comparison_summary(self):
        """Test generating comparison summary."""
        # Create mock results
        mock_result = StatisticalResult(
            scenario_id="scenario-1",
            scenario_name="Test Scenario 1",
            category="test",
            num_runs=2,
            individual_results=self._create_mock_run_results("scenario-1", 2)
        )

        self.mock_scenario_runner.run_scenario.return_value = mock_result

        # Run comparison
        comparison_run = self.runner.run_comparison(
            scenario_ids=["scenario-1"],
            scenarios_dict=self.scenarios_dict,
            config_ids=["test-config-1"],
            num_runs=2
        )

        # Generate summary
        summary = self.runner._generate_comparison_summary(comparison_run)

        # Verify summary structure
        self.assertIn("run_id", summary)
        self.assertIn("configurations", summary)
        self.assertIn("scenarios", summary)
        self.assertIn("scenario_results", summary)
        self.assertIn("overall_metrics", summary)

        # Verify scenario results
        self.assertEqual(len(summary["scenario_results"]), 1)
        self.assertIn("test-config-1", summary["scenario_results"][0]["configs"])

    def test_failed_scenario_execution(self):
        """Test handling of failed scenario execution."""
        # Configure mock to raise exception
        self.mock_scenario_runner.run_scenario.side_effect = Exception("Test error")

        # Run comparison (should handle error gracefully)
        comparison_run = self.runner.run_comparison(
            scenario_ids=["scenario-1"],
            scenarios_dict=self.scenarios_dict,
            config_ids=["test-config-1"],
            num_runs=2
        )

        # Verify failed result was created
        self.assertIn("test-config-1", comparison_run.results)
        self.assertIn("scenario-1", comparison_run.results["test-config-1"])

        failed_result = comparison_run.results["test-config-1"]["scenario-1"]
        self.assertEqual(failed_result.pass_rate, 0.0)
        self.assertEqual(failed_result.num_runs, 2)

    def test_get_config_result(self):
        """Test retrieving specific config+scenario result from ComparisonRun."""
        # Create mock result
        mock_result = StatisticalResult(
            scenario_id="scenario-1",
            scenario_name="Test Scenario 1",
            category="test",
            num_runs=2,
            individual_results=self._create_mock_run_results("scenario-1", 2)
        )

        self.mock_scenario_runner.run_scenario.return_value = mock_result

        # Run comparison
        comparison_run = self.runner.run_comparison(
            scenario_ids=["scenario-1"],
            scenarios_dict=self.scenarios_dict,
            config_ids=["test-config-1"],
            num_runs=2
        )

        # Use ComparisonRun's get_config_result method
        result = comparison_run.get_config_result("test-config-1", "scenario-1")
        self.assertEqual(result.scenario_id, "scenario-1")
        self.assertEqual(result.num_runs, 2)

    def test_get_all_configs_for_scenario(self):
        """Test retrieving all config results for a scenario."""
        # Create mock results
        mock_results = []
        for _ in range(2):
            mock_results.append(
                StatisticalResult(
                    scenario_id="scenario-1",
                    scenario_name="Test Scenario 1",
                    category="test",
                    num_runs=2,
                    individual_results=self._create_mock_run_results("scenario-1", 2)
                )
            )

        self.mock_scenario_runner.run_scenario.side_effect = mock_results

        # Run comparison with 2 configs
        comparison_run = self.runner.run_comparison(
            scenario_ids=["scenario-1"],
            scenarios_dict=self.scenarios_dict,
            config_ids=["test-config-1", "test-config-2"],
            num_runs=2
        )

        # Get all config results for scenario-1
        all_results = comparison_run.get_all_configs_for_scenario("scenario-1")
        self.assertEqual(len(all_results), 2)
        self.assertIn("test-config-1", all_results)
        self.assertIn("test-config-2", all_results)

    # Helper methods

    def _create_mock_run_results(self, scenario_id: str, num_runs: int):
        """Create mock run results for testing."""
        run_results = []
        for run_id in range(1, num_runs + 1):
            conv_result = ConversationResult(
                scenario_id=scenario_id,
                run_id=run_id,
                chat_id=f"test_{scenario_id}_{run_id}",
                storage_path="",
                conversation_log=[],
                tool_calls=[],
                execution_time_seconds=5.0,
                success=True
            )

            eval_result = EvaluationResult(
                scenario_id=scenario_id,
                run_id=run_id,
                evaluator_type=EvaluatorType.LLM_JUDGE,
                passed=True,
                score=8.5,
                reasoning="Good performance"
            )

            run_result = RunResult(
                scenario_id=scenario_id,
                run_id=run_id,
                conversation_result=conv_result,
                evaluation_result=eval_result
            )

            run_results.append(run_result)

        return run_results


if __name__ == '__main__':
    unittest.main()
