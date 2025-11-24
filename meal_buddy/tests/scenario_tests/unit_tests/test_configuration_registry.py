"""
Unit tests for ConfigurationRegistry.

Tests configuration management, loading from files, and filtering.
"""

import pytest
import tempfile
import os
from pathlib import Path

from ..models import AgentConfiguration
from ..configuration_registry import ConfigurationRegistry


@pytest.fixture
def registry_setup():
    """Set up test fixtures."""
    registry = ConfigurationRegistry()

    # Create sample configurations
    config1 = AgentConfiguration(
        config_id="test-config-1",
        name="Test Config 1",
        description="First test configuration",
        model="deepseek-chat",
        temperature=0.7,
        tags=["test", "baseline"]
    )

    config2 = AgentConfiguration(
        config_id="test-config-2",
        name="Test Config 2",
        description="Second test configuration",
        model="deepseek-reasoner",
        temperature=0.3,
        tags=["test", "experimental"]
    )

    return registry, config1, config2


def test_register_config(registry_setup):
    """Test registering a configuration."""
    registry, config1, _ = registry_setup
    registry.register(config1)

    assert len(registry) == 1
    assert "test-config-1" in registry

    retrieved = registry.get("test-config-1")
    assert retrieved.name == "Test Config 1"
    assert retrieved.model == "deepseek-chat"
    assert retrieved.temperature == 0.7


def test_register_multiple_configs(registry_setup):
    """Test registering multiple configurations."""
    registry, config1, config2 = registry_setup
    registry.register(config1)
    registry.register(config2)

    assert len(registry) == 2
    assert "test-config-1" in registry
    assert "test-config-2" in registry


def test_get_nonexistent_config(registry_setup):
    """Test getting a config that doesn't exist raises KeyError."""
    registry, _, _ = registry_setup
    with pytest.raises(KeyError):
        registry.get("nonexistent-config")


def test_list_all_configs(registry_setup):
    """Test listing all configurations."""
    registry, config1, config2 = registry_setup
    registry.register(config1)
    registry.register(config2)

    configs = registry.list_configs()
    assert len(configs) == 2

    config_ids = [c.config_id for c in configs]
    assert "test-config-1" in config_ids
    assert "test-config-2" in config_ids


def test_list_configs_by_tags(registry_setup):
    """Test filtering configurations by tags."""
    registry, config1, config2 = registry_setup
    registry.register(config1)
    registry.register(config2)

    # Filter by "baseline" tag
    baseline_configs = registry.list_configs(tags=["baseline"])
    assert len(baseline_configs) == 1
    assert baseline_configs[0].config_id == "test-config-1"

    # Filter by "experimental" tag
    experimental_configs = registry.list_configs(tags=["experimental"])
    assert len(experimental_configs) == 1
    assert experimental_configs[0].config_id == "test-config-2"

    # Filter by "test" tag (both should match)
    test_configs = registry.list_configs(tags=["test"])
    assert len(test_configs) == 2


def test_get_config_ids(registry_setup):
    """Test getting list of all config IDs."""
    registry, config1, config2 = registry_setup
    registry.register(config1)
    registry.register(config2)

    config_ids = registry.get_config_ids()
    assert len(config_ids) == 2
    assert "test-config-1" in config_ids
    assert "test-config-2" in config_ids


def test_overwrite_existing_config(registry_setup):
    """Test that registering same config_id overwrites existing."""
    registry, config1, _ = registry_setup
    registry.register(config1)

    # Register a config with same ID but different values
    new_config = AgentConfiguration(
        config_id="test-config-1",  # Same ID
        name="Updated Config",  # Different name
        description="Updated configuration",
        model="gpt-4",
        temperature=0.5,
        tags=["updated"]
    )

    registry.register(new_config)

    # Should only have one config
    assert len(registry) == 1

    # Should have updated values
    retrieved = registry.get("test-config-1")
    assert retrieved.name == "Updated Config"
    assert retrieved.model == "gpt-4"


def test_to_model_config(registry_setup):
    """Test converting AgentConfiguration to model_config dict."""
    _, config1, _ = registry_setup
    model_config = config1.to_model_config()

    assert model_config["model"] == "deepseek-chat"
    assert model_config["temperature"] == 0.7
    assert model_config["max_tokens"] == 4096
    assert model_config["top_p"] == 1.0


def test_load_from_yaml_file():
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

        assert len(registry) == 2
        assert "yaml-config-1" in registry
        assert "yaml-config-2" in registry

        # Verify first config
        config1 = registry.get("yaml-config-1")
        assert config1.name == "YAML Config 1"
        assert config1.model == "deepseek-chat"
        assert config1.temperature == 0.7
        assert "yaml" in config1.tags

        # Verify second config
        config2 = registry.get("yaml-config-2")
        assert config2.name == "YAML Config 2"
        assert config2.model == "deepseek-reasoner"
        assert config2.temperature == 0.3
        assert "experimental" in config2.tags

    finally:
        # Cleanup
        os.unlink(yaml_file)


def test_save_to_yaml_file(registry_setup):
    """Test saving configurations to YAML file."""
    registry, config1, config2 = registry_setup
    registry.register(config1)
    registry.register(config2)

    # Save to temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml_file = f.name

    try:
        registry.save_to_file(yaml_file)

        # Load back and verify
        new_registry = ConfigurationRegistry(yaml_file)
        assert len(new_registry) == 2

        config1 = new_registry.get("test-config-1")
        assert config1.name == "Test Config 1"
        assert config1.model == "deepseek-chat"

        config2 = new_registry.get("test-config-2")
        assert config2.name == "Test Config 2"
        assert config2.model == "deepseek-reasoner"

    finally:
        os.unlink(yaml_file)


def test_load_from_nonexistent_file():
    """Test loading from nonexistent file raises error."""
    with pytest.raises(FileNotFoundError):
        ConfigurationRegistry("nonexistent_file.yaml")


def test_load_from_invalid_format():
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
        with pytest.raises(ValueError):
            ConfigurationRegistry(yaml_file)
    finally:
        os.unlink(yaml_file)


def test_create_default_configs():
    """Test creating default configuration registry."""
    registry = ConfigurationRegistry.create_default_configs()

    # Should have at least production baseline and reasoner
    assert len(registry) >= 4
    assert "prod-baseline" in registry
    assert "reasoner" in registry
    assert "low-temp" in registry
    assert "high-temp" in registry

    # Verify production baseline
    baseline = registry.get("prod-baseline")
    assert baseline.model == "deepseek-chat"
    assert baseline.temperature == 0.7
    assert "production" in baseline.tags

    # Verify reasoner
    reasoner = registry.get("reasoner")
    assert reasoner.model == "deepseek-reasoner"
    assert "reasoner" in reasoner.tags


def test_load_actual_config_file():
    """Test loading the actual agent_configs.yaml file."""
    # Get path to actual config file
    config_file = Path(__file__).parent.parent / "configs" / "agent_configs.yaml"

    if not config_file.exists():
        pytest.skip("agent_configs.yaml not found")

    registry = ConfigurationRegistry(str(config_file))

    # Should have configurations
    assert len(registry) > 0
    assert "prod-baseline" in registry

    # Verify structure
    baseline = registry.get("prod-baseline")
    # Note: Can't use isinstance() due to dynamic import in ConfigurationRegistry
    # Instead, verify it has the expected attributes
    assert hasattr(baseline, 'config_id')
    assert hasattr(baseline, 'model')
    assert baseline.config_id == "prod-baseline"
    assert baseline.model == "deepseek-chat"


def test_repr(registry_setup):
    """Test string representation."""
    registry, config1, config2 = registry_setup
    registry.register(config1)
    registry.register(config2)

    repr_str = repr(registry)
    assert "ConfigurationRegistry" in repr_str
    assert "configs=2" in repr_str
