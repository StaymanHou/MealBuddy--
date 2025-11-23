"""
Unit tests for ConfigurationRegistry.

Tests configuration management, loading from files, and filtering.
"""

import unittest
import tempfile
import os
from pathlib import Path

from ..models import AgentConfiguration
from ..configuration_registry import ConfigurationRegistry


class TestConfigurationRegistry(unittest.TestCase):
    """Test cases for ConfigurationRegistry."""

    def setUp(self):
        """Set up test fixtures."""
        self.registry = ConfigurationRegistry()

        # Create sample configurations
        self.config1 = AgentConfiguration(
            config_id="test-config-1",
            name="Test Config 1",
            description="First test configuration",
            model="deepseek-chat",
            temperature=0.7,
            tags=["test", "baseline"]
        )

        self.config2 = AgentConfiguration(
            config_id="test-config-2",
            name="Test Config 2",
            description="Second test configuration",
            model="deepseek-reasoner",
            temperature=0.3,
            tags=["test", "experimental"]
        )

    def test_register_config(self):
        """Test registering a configuration."""
        self.registry.register(self.config1)

        self.assertEqual(len(self.registry), 1)
        self.assertIn("test-config-1", self.registry)

        retrieved = self.registry.get("test-config-1")
        self.assertEqual(retrieved.name, "Test Config 1")
        self.assertEqual(retrieved.model, "deepseek-chat")
        self.assertEqual(retrieved.temperature, 0.7)

    def test_register_multiple_configs(self):
        """Test registering multiple configurations."""
        self.registry.register(self.config1)
        self.registry.register(self.config2)

        self.assertEqual(len(self.registry), 2)
        self.assertIn("test-config-1", self.registry)
        self.assertIn("test-config-2", self.registry)

    def test_get_nonexistent_config(self):
        """Test getting a config that doesn't exist raises KeyError."""
        with self.assertRaises(KeyError):
            self.registry.get("nonexistent-config")

    def test_list_all_configs(self):
        """Test listing all configurations."""
        self.registry.register(self.config1)
        self.registry.register(self.config2)

        configs = self.registry.list_configs()
        self.assertEqual(len(configs), 2)

        config_ids = [c.config_id for c in configs]
        self.assertIn("test-config-1", config_ids)
        self.assertIn("test-config-2", config_ids)

    def test_list_configs_by_tags(self):
        """Test filtering configurations by tags."""
        self.registry.register(self.config1)
        self.registry.register(self.config2)

        # Filter by "baseline" tag
        baseline_configs = self.registry.list_configs(tags=["baseline"])
        self.assertEqual(len(baseline_configs), 1)
        self.assertEqual(baseline_configs[0].config_id, "test-config-1")

        # Filter by "experimental" tag
        experimental_configs = self.registry.list_configs(tags=["experimental"])
        self.assertEqual(len(experimental_configs), 1)
        self.assertEqual(experimental_configs[0].config_id, "test-config-2")

        # Filter by "test" tag (both should match)
        test_configs = self.registry.list_configs(tags=["test"])
        self.assertEqual(len(test_configs), 2)

    def test_get_config_ids(self):
        """Test getting list of all config IDs."""
        self.registry.register(self.config1)
        self.registry.register(self.config2)

        config_ids = self.registry.get_config_ids()
        self.assertEqual(len(config_ids), 2)
        self.assertIn("test-config-1", config_ids)
        self.assertIn("test-config-2", config_ids)

    def test_overwrite_existing_config(self):
        """Test that registering same config_id overwrites existing."""
        self.registry.register(self.config1)

        # Register a config with same ID but different values
        new_config = AgentConfiguration(
            config_id="test-config-1",  # Same ID
            name="Updated Config",  # Different name
            description="Updated configuration",
            model="gpt-4",
            temperature=0.5,
            tags=["updated"]
        )

        self.registry.register(new_config)

        # Should only have one config
        self.assertEqual(len(self.registry), 1)

        # Should have updated values
        retrieved = self.registry.get("test-config-1")
        self.assertEqual(retrieved.name, "Updated Config")
        self.assertEqual(retrieved.model, "gpt-4")

    def test_to_model_config(self):
        """Test converting AgentConfiguration to model_config dict."""
        model_config = self.config1.to_model_config()

        self.assertEqual(model_config["model"], "deepseek-chat")
        self.assertEqual(model_config["temperature"], 0.7)
        self.assertEqual(model_config["max_tokens"], 4096)
        self.assertEqual(model_config["top_p"], 1.0)

    def test_load_from_yaml_file(self):
        """Test loading configurations from YAML file."""
        # Create temporary YAML file
        yaml_content = """
configs:
  - config_id: yaml-config-1
    name: YAML Config 1
    description: First config from YAML
    model: deepseek-chat
    temperature: 0.7
    max_tokens: 4096
    top_p: 1.0
    system_prompt_version: v1
    cost_per_1k_tokens: 0.0014
    tags:
      - yaml
      - test

  - config_id: yaml-config-2
    name: YAML Config 2
    description: Second config from YAML
    model: deepseek-reasoner
    temperature: 0.3
    tags:
      - yaml
      - experimental
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            yaml_file = f.name

        try:
            # Load from file
            registry = ConfigurationRegistry(yaml_file)

            self.assertEqual(len(registry), 2)
            self.assertIn("yaml-config-1", registry)
            self.assertIn("yaml-config-2", registry)

            # Verify first config
            config1 = registry.get("yaml-config-1")
            self.assertEqual(config1.name, "YAML Config 1")
            self.assertEqual(config1.model, "deepseek-chat")
            self.assertEqual(config1.temperature, 0.7)
            self.assertIn("yaml", config1.tags)

            # Verify second config
            config2 = registry.get("yaml-config-2")
            self.assertEqual(config2.name, "YAML Config 2")
            self.assertEqual(config2.model, "deepseek-reasoner")
            self.assertEqual(config2.temperature, 0.3)
            self.assertIn("experimental", config2.tags)

        finally:
            # Cleanup
            os.unlink(yaml_file)

    def test_save_to_yaml_file(self):
        """Test saving configurations to YAML file."""
        self.registry.register(self.config1)
        self.registry.register(self.config2)

        # Save to temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml_file = f.name

        try:
            self.registry.save_to_file(yaml_file)

            # Load back and verify
            new_registry = ConfigurationRegistry(yaml_file)
            self.assertEqual(len(new_registry), 2)

            config1 = new_registry.get("test-config-1")
            self.assertEqual(config1.name, "Test Config 1")
            self.assertEqual(config1.model, "deepseek-chat")

            config2 = new_registry.get("test-config-2")
            self.assertEqual(config2.name, "Test Config 2")
            self.assertEqual(config2.model, "deepseek-reasoner")

        finally:
            os.unlink(yaml_file)

    def test_load_from_nonexistent_file(self):
        """Test loading from nonexistent file raises error."""
        with self.assertRaises(FileNotFoundError):
            ConfigurationRegistry("nonexistent_file.yaml")

    def test_load_from_invalid_format(self):
        """Test loading from file with invalid format raises error."""
        # Create file with invalid structure
        invalid_content = """
invalid_key:
  - config_id: test
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(invalid_content)
            yaml_file = f.name

        try:
            with self.assertRaises(ValueError):
                ConfigurationRegistry(yaml_file)
        finally:
            os.unlink(yaml_file)

    def test_create_default_configs(self):
        """Test creating default configuration registry."""
        registry = ConfigurationRegistry.create_default_configs()

        # Should have at least production baseline and reasoner
        self.assertGreaterEqual(len(registry), 4)
        self.assertIn("prod-baseline", registry)
        self.assertIn("reasoner", registry)
        self.assertIn("low-temp", registry)
        self.assertIn("high-temp", registry)

        # Verify production baseline
        baseline = registry.get("prod-baseline")
        self.assertEqual(baseline.model, "deepseek-chat")
        self.assertEqual(baseline.temperature, 0.7)
        self.assertIn("production", baseline.tags)

        # Verify reasoner
        reasoner = registry.get("reasoner")
        self.assertEqual(reasoner.model, "deepseek-reasoner")
        self.assertIn("reasoner", reasoner.tags)

    def test_load_actual_config_file(self):
        """Test loading the actual agent_configs.yaml file."""
        # Get path to actual config file
        config_file = Path(__file__).parent.parent / "configs" / "agent_configs.yaml"

        if not config_file.exists():
            self.skipTest("agent_configs.yaml not found")

        registry = ConfigurationRegistry(str(config_file))

        # Should have configurations
        self.assertGreater(len(registry), 0)
        self.assertIn("prod-baseline", registry)

        # Verify structure
        baseline = registry.get("prod-baseline")
        # Note: Can't use isinstance() due to dynamic import in ConfigurationRegistry
        # Instead, verify it has the expected attributes
        self.assertTrue(hasattr(baseline, 'config_id'))
        self.assertTrue(hasattr(baseline, 'model'))
        self.assertEqual(baseline.config_id, "prod-baseline")
        self.assertEqual(baseline.model, "deepseek-chat")

    def test_repr(self):
        """Test string representation."""
        self.registry.register(self.config1)
        self.registry.register(self.config2)

        repr_str = repr(self.registry)
        self.assertIn("ConfigurationRegistry", repr_str)
        self.assertIn("configs=2", repr_str)


if __name__ == '__main__':
    unittest.main()
