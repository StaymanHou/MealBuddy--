"""
Unit tests for ComparativeRunner.

Tests running scenarios across multiple configurations and collecting
comparative results for side-by-side evaluation.
"""

import pytest
import tempfile
import shutil
import json
import os
import importlib.util
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch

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


def _create_mock_run_results(scenario_id: str, num_runs: int):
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


@pytest.fixture
def test_setup():
    """Set up test fixtures."""
    # Create temporary directory for test results
    test_dir = tempfile.mkdtemp()

    # Create configuration registry with test configs
    registry = ConfigurationRegistry()
    config1 = AgentConfiguration(
        config_id="test-config-1",
        name="Test Config 1",
        description="First test configuration",
        model="deepseek-chat",
        temperature=0.7,
        tags=["test"]
    )
    config2 = AgentConfiguration(
        config_id="test-config-2",
        name="Test Config 2",
        description="Second test configuration",
        model="deepseek-reasoner",
        temperature=0.3,
        tags=["test"]
    )
    registry.register(config1)
    registry.register(config2)

    # Create mock scenario runner
    mock_scenario_runner = Mock()

    # Create comparative runner
    runner = ComparativeRunner(
        configuration_registry=registry,
        scenario_runner=mock_scenario_runner,
        results_dir=test_dir
    )

    # Create test scenarios
    scenario1 = TestScenario(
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

    scenario2 = TestScenario(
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

    scenarios_dict = {
        "scenario-1": scenario1,
        "scenario-2": scenario2
    }

    yield test_dir, registry, config1, config2, mock_scenario_runner, runner, scenario1, scenario2, scenarios_dict

    # Cleanup: Remove temporary directory
    shutil.rmtree(test_dir)


class TestComparativeRunner:
    """Test cases for ComparativeRunner."""

    def test_initialization(self, test_setup):
        """Test ComparativeRunner initialization."""
        test_dir, registry, config1, config2, mock_scenario_runner, runner, scenario1, scenario2, scenarios_dict = test_setup

        assert len(runner.config_registry) == 2
        assert runner.scenario_runner == mock_scenario_runner
        assert Path(test_dir).exists()

    def test_apply_config_to_scenario(self, test_setup):
        """Test applying configuration to scenario."""
        test_dir, registry, config1, config2, mock_scenario_runner, runner, scenario1, scenario2, scenarios_dict = test_setup

        # Apply config1 to scenario1
        configured_scenario = runner._apply_config_to_scenario(
            scenario1,
            config1
        )

        # Verify model config was updated
        assert configured_scenario.model_config["model"] == "deepseek-chat"
        assert configured_scenario.model_config["temperature"] == 0.7
        assert configured_scenario.model_config["max_tokens"] == 4096
        assert configured_scenario.model_config["top_p"] == 1.0

        # Verify metadata includes config info
        assert configured_scenario.metadata["config_id"] == "test-config-1"
        assert configured_scenario.metadata["config_name"] == "Test Config 1"

        # Verify other fields remain unchanged
        assert configured_scenario.scenario_id == scenario1.scenario_id
        assert configured_scenario.name == scenario1.name
        assert configured_scenario.conversation == scenario1.conversation

    def test_apply_different_config_to_scenario(self, test_setup):
        """Test applying different configuration to scenario."""
        test_dir, registry, config1, config2, mock_scenario_runner, runner, scenario1, scenario2, scenarios_dict = test_setup

        # Apply config2 to scenario1
        configured_scenario = runner._apply_config_to_scenario(
            scenario1,
            config2
        )

        # Verify model config was updated with config2's values
        assert configured_scenario.model_config["model"] == "deepseek-reasoner"
        assert configured_scenario.model_config["temperature"] == 0.3

    def test_run_comparison_single_config(self, test_setup):
        """Test running comparison with single configuration."""
        test_dir, registry, config1, config2, mock_scenario_runner, runner, scenario1, scenario2, scenarios_dict = test_setup

        # Create mock statistical result
        mock_result = StatisticalResult(
            scenario_id="scenario-1",
            scenario_name="Test Scenario 1",
            category="test",
            num_runs=2,
            individual_results=_create_mock_run_results("scenario-1", 2)
        )

        # Configure mock to return this result
        mock_scenario_runner.run_scenario.return_value = mock_result

        # Run comparison
        comparison_run = runner.run_comparison(
            scenario_ids=["scenario-1"],
            scenarios_dict=scenarios_dict,
            config_ids=["test-config-1"],
            num_runs=2
        )

        # Verify comparison run structure
        assert "test-config-1" in comparison_run.results
        assert "scenario-1" in comparison_run.results["test-config-1"]
        assert comparison_run.num_runs_per_scenario == 2
        assert len(comparison_run.scenario_ids) == 1
        assert len(comparison_run.configurations) == 1

        # Verify scenario runner was called with configured scenario
        mock_scenario_runner.run_scenario.assert_called_once()
        called_scenario = mock_scenario_runner.run_scenario.call_args[1]["scenario"]
        assert called_scenario.model_config["model"] == "deepseek-chat"
        assert called_scenario.model_config["temperature"] == 0.7

    def test_run_comparison_multiple_configs(self, test_setup):
        """Test running comparison with multiple configurations."""
        test_dir, registry, config1, config2, mock_scenario_runner, runner, scenario1, scenario2, scenarios_dict = test_setup

        # Create mock statistical results
        mock_result1 = StatisticalResult(
            scenario_id="scenario-1",
            scenario_name="Test Scenario 1",
            category="test",
            num_runs=2,
            individual_results=_create_mock_run_results("scenario-1", 2)
        )
        mock_result2 = StatisticalResult(
            scenario_id="scenario-1",
            scenario_name="Test Scenario 1",
            category="test",
            num_runs=2,
            individual_results=_create_mock_run_results("scenario-1", 2)
        )

        # Configure mock to return results
        mock_scenario_runner.run_scenario.side_effect = [mock_result1, mock_result2]

        # Run comparison with 2 configs
        comparison_run = runner.run_comparison(
            scenario_ids=["scenario-1"],
            scenarios_dict=scenarios_dict,
            config_ids=["test-config-1", "test-config-2"],
            num_runs=2
        )

        # Verify both configs have results
        assert "test-config-1" in comparison_run.results
        assert "test-config-2" in comparison_run.results
        assert len(comparison_run.configurations) == 2

        # Verify scenario runner was called twice (once per config)
        assert mock_scenario_runner.run_scenario.call_count == 2

    def test_run_comparison_multiple_scenarios(self, test_setup):
        """Test running comparison with multiple scenarios."""
        test_dir, registry, config1, config2, mock_scenario_runner, runner, scenario1, scenario2, scenarios_dict = test_setup

        # Create mock results for 2 scenarios
        mock_results = [
            StatisticalResult(
                scenario_id="scenario-1",
                scenario_name="Test Scenario 1",
                category="test",
                num_runs=2,
                individual_results=_create_mock_run_results("scenario-1", 2)
            ),
            StatisticalResult(
                scenario_id="scenario-2",
                scenario_name="Test Scenario 2",
                category="test",
                num_runs=2,
                individual_results=_create_mock_run_results("scenario-2", 2)
            )
        ]

        mock_scenario_runner.run_scenario.side_effect = mock_results

        # Run comparison
        comparison_run = runner.run_comparison(
            scenario_ids=["scenario-1", "scenario-2"],
            scenarios_dict=scenarios_dict,
            config_ids=["test-config-1"],
            num_runs=2
        )

        # Verify both scenarios have results
        assert "scenario-1" in comparison_run.results["test-config-1"]
        assert "scenario-2" in comparison_run.results["test-config-1"]
        assert len(comparison_run.scenario_ids) == 2

    def test_run_comparison_all_combinations(self, test_setup):
        """Test running comparison with multiple configs and scenarios."""
        test_dir, registry, config1, config2, mock_scenario_runner, runner, scenario1, scenario2, scenarios_dict = test_setup

        # Create mock results for 2 configs × 2 scenarios = 4 results
        mock_results = []
        for _ in range(4):
            mock_results.append(
                StatisticalResult(
                    scenario_id="test",
                    scenario_name="Test",
                    category="test",
                    num_runs=2,
                    individual_results=_create_mock_run_results("test", 2)
                )
            )

        mock_scenario_runner.run_scenario.side_effect = mock_results

        # Run comparison
        comparison_run = runner.run_comparison(
            scenario_ids=["scenario-1", "scenario-2"],
            scenarios_dict=scenarios_dict,
            config_ids=["test-config-1", "test-config-2"],
            num_runs=2
        )

        # Verify all combinations have results
        for config_id in ["test-config-1", "test-config-2"]:
            assert config_id in comparison_run.results
            for scenario_id in ["scenario-1", "scenario-2"]:
                assert scenario_id in comparison_run.results[config_id]

        # Verify scenario runner was called 4 times (2 configs × 2 scenarios)
        assert mock_scenario_runner.run_scenario.call_count == 4

    def test_run_comparison_invalid_config(self, test_setup):
        """Test running comparison with invalid configuration ID."""
        test_dir, registry, config1, config2, mock_scenario_runner, runner, scenario1, scenario2, scenarios_dict = test_setup

        with pytest.raises(ValueError) as exc_info:
            runner.run_comparison(
                scenario_ids=["scenario-1"],
                scenarios_dict=scenarios_dict,
                config_ids=["nonexistent-config"],
                num_runs=2
            )

        assert "not found in registry" in str(exc_info.value)

    def test_run_comparison_invalid_scenario(self, test_setup):
        """Test running comparison with invalid scenario ID."""
        test_dir, registry, config1, config2, mock_scenario_runner, runner, scenario1, scenario2, scenarios_dict = test_setup

        with pytest.raises(ValueError) as exc_info:
            runner.run_comparison(
                scenario_ids=["nonexistent-scenario"],
                scenarios_dict=scenarios_dict,
                config_ids=["test-config-1"],
                num_runs=2
            )

        assert "not found in scenarios_dict" in str(exc_info.value)

    def test_save_comparison_run(self, test_setup):
        """Test saving comparison run to disk."""
        test_dir, registry, config1, config2, mock_scenario_runner, runner, scenario1, scenario2, scenarios_dict = test_setup

        # Create mock comparison run
        mock_result = StatisticalResult(
            scenario_id="scenario-1",
            scenario_name="Test Scenario 1",
            category="test",
            num_runs=2,
            individual_results=_create_mock_run_results("scenario-1", 2)
        )

        mock_scenario_runner.run_scenario.return_value = mock_result

        # Run comparison
        comparison_run = runner.run_comparison(
            scenario_ids=["scenario-1"],
            scenarios_dict=scenarios_dict,
            config_ids=["test-config-1"],
            num_runs=2
        )

        # Verify files were created
        run_dir = Path(test_dir) / comparison_run.run_id
        assert run_dir.exists()
        assert (run_dir / "comparison_metadata.json").exists()
        assert (run_dir / "results_test-config-1.json").exists()
        assert (run_dir / "comparison_summary.json").exists()

        # Verify metadata contents
        with open(run_dir / "comparison_metadata.json", 'r') as f:
            metadata = json.load(f)

        assert metadata["run_id"] == comparison_run.run_id
        assert "test-config-1" in metadata["configuration_ids"]
        assert "scenario-1" in metadata["scenario_ids"]

    def test_generate_comparison_summary(self, test_setup):
        """Test generating comparison summary."""
        test_dir, registry, config1, config2, mock_scenario_runner, runner, scenario1, scenario2, scenarios_dict = test_setup

        # Create mock results
        mock_result = StatisticalResult(
            scenario_id="scenario-1",
            scenario_name="Test Scenario 1",
            category="test",
            num_runs=2,
            individual_results=_create_mock_run_results("scenario-1", 2)
        )

        mock_scenario_runner.run_scenario.return_value = mock_result

        # Run comparison
        comparison_run = runner.run_comparison(
            scenario_ids=["scenario-1"],
            scenarios_dict=scenarios_dict,
            config_ids=["test-config-1"],
            num_runs=2
        )

        # Generate summary
        summary = runner._generate_comparison_summary(comparison_run)

        # Verify summary structure
        assert "run_id" in summary
        assert "configurations" in summary
        assert "scenarios" in summary
        assert "scenario_results" in summary
        assert "overall_metrics" in summary

        # Verify scenario results
        assert len(summary["scenario_results"]) == 1
        assert "test-config-1" in summary["scenario_results"][0]["configs"]

    def test_failed_scenario_execution(self, test_setup):
        """Test handling of failed scenario execution."""
        test_dir, registry, config1, config2, mock_scenario_runner, runner, scenario1, scenario2, scenarios_dict = test_setup

        # Configure mock to raise exception
        mock_scenario_runner.run_scenario.side_effect = Exception("Test error")

        # Run comparison (should handle error gracefully)
        comparison_run = runner.run_comparison(
            scenario_ids=["scenario-1"],
            scenarios_dict=scenarios_dict,
            config_ids=["test-config-1"],
            num_runs=2
        )

        # Verify failed result was created
        assert "test-config-1" in comparison_run.results
        assert "scenario-1" in comparison_run.results["test-config-1"]

        failed_result = comparison_run.results["test-config-1"]["scenario-1"]
        assert failed_result.pass_rate == 0.0
        assert failed_result.num_runs == 2

    def test_get_config_result(self, test_setup):
        """Test retrieving specific config+scenario result from ComparisonRun."""
        test_dir, registry, config1, config2, mock_scenario_runner, runner, scenario1, scenario2, scenarios_dict = test_setup

        # Create mock result
        mock_result = StatisticalResult(
            scenario_id="scenario-1",
            scenario_name="Test Scenario 1",
            category="test",
            num_runs=2,
            individual_results=_create_mock_run_results("scenario-1", 2)
        )

        mock_scenario_runner.run_scenario.return_value = mock_result

        # Run comparison
        comparison_run = runner.run_comparison(
            scenario_ids=["scenario-1"],
            scenarios_dict=scenarios_dict,
            config_ids=["test-config-1"],
            num_runs=2
        )

        # Use ComparisonRun's get_config_result method
        result = comparison_run.get_config_result("test-config-1", "scenario-1")
        assert result.scenario_id == "scenario-1"
        assert result.num_runs == 2

    def test_get_all_configs_for_scenario(self, test_setup):
        """Test retrieving all config results for a scenario."""
        test_dir, registry, config1, config2, mock_scenario_runner, runner, scenario1, scenario2, scenarios_dict = test_setup

        # Create mock results
        mock_results = []
        for _ in range(2):
            mock_results.append(
                StatisticalResult(
                    scenario_id="scenario-1",
                    scenario_name="Test Scenario 1",
                    category="test",
                    num_runs=2,
                    individual_results=_create_mock_run_results("scenario-1", 2)
                )
            )

        mock_scenario_runner.run_scenario.side_effect = mock_results

        # Run comparison with 2 configs
        comparison_run = runner.run_comparison(
            scenario_ids=["scenario-1"],
            scenarios_dict=scenarios_dict,
            config_ids=["test-config-1", "test-config-2"],
            num_runs=2
        )

        # Get all config results for scenario-1
        all_results = comparison_run.get_all_configs_for_scenario("scenario-1")
        assert len(all_results) == 2
        assert "test-config-1" in all_results
        assert "test-config-2" in all_results
