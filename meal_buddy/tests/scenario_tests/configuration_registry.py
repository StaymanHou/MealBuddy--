"""
Configuration Registry for managing agent configurations.

This module provides centralized management of agent configurations,
enabling comparison of different models, temperatures, prompts, and
other parameters that affect agent behavior.
"""

import json
import yaml
from pathlib import Path
from typing import Dict, List, Optional
import logging
import os
import importlib.util

# Load models dynamically to avoid module path issues
_current_dir = os.path.dirname(os.path.abspath(__file__))

def _load_module(module_name, file_name):
    """Load a module from file path."""
    module_path = os.path.join(_current_dir, file_name)
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

# Load models
_models = _load_module("config_registry_models", "models.py")
AgentConfiguration = _models.AgentConfiguration


class ConfigurationRegistry:
    """
    Registry for managing and retrieving agent configurations.

    Supports loading configurations from YAML files and provides
    methods for filtering and retrieving specific configurations.
    """

    def __init__(self, config_file: Optional[str] = None):
        """
        Initialize the configuration registry.

        Args:
            config_file: Path to YAML or JSON configuration file
        """
        self.configs: Dict[str, AgentConfiguration] = {}
        self.logger = logging.getLogger(__name__)

        if config_file:
            self.load_from_file(config_file)

    def register(self, config: AgentConfiguration):
        """
        Register a configuration.

        Args:
            config: AgentConfiguration to register

        Raises:
            ValueError: If config_id already exists
        """
        if config.config_id in self.configs:
            self.logger.warning(f"Overwriting existing config: {config.config_id}")

        self.configs[config.config_id] = config
        self.logger.info(f"Registered config: {config.config_id} - {config.name}")

    def get(self, config_id: str) -> AgentConfiguration:
        """
        Retrieve a configuration by ID.

        Args:
            config_id: Configuration ID

        Returns:
            AgentConfiguration

        Raises:
            KeyError: If config_id not found
        """
        if config_id not in self.configs:
            raise KeyError(f"Configuration not found: {config_id}")

        return self.configs[config_id]

    def list_configs(self, tags: Optional[List[str]] = None) -> List[AgentConfiguration]:
        """
        List all configurations, optionally filtered by tags.

        Args:
            tags: Optional list of tags to filter by (any match)

        Returns:
            List of AgentConfiguration objects
        """
        if tags:
            return [
                c for c in self.configs.values()
                if any(t in c.tags for t in tags)
            ]
        return list(self.configs.values())

    def get_config_ids(self) -> List[str]:
        """Get list of all registered configuration IDs."""
        return list(self.configs.keys())

    def load_from_file(self, config_file: str):
        """
        Load configurations from a YAML or JSON file.

        Args:
            config_file: Path to configuration file

        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file format is invalid
        """
        file_path = Path(config_file)

        if not file_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_file}")

        # Determine file type and load
        with open(file_path, 'r', encoding='utf-8') as f:
            if file_path.suffix in ['.yaml', '.yml']:
                data = yaml.safe_load(f)
            elif file_path.suffix == '.json':
                data = json.load(f)
            else:
                raise ValueError(f"Unsupported file format: {file_path.suffix}")

        # Parse configurations
        if 'configs' not in data:
            raise ValueError("Configuration file must have 'configs' key")

        for config_dict in data['configs']:
            config = AgentConfiguration(**config_dict)
            self.register(config)

        self.logger.info(f"Loaded {len(data['configs'])} configurations from {config_file}")

    def save_to_file(self, config_file: str):
        """
        Save all configurations to a YAML file.

        Args:
            config_file: Path to save configurations
        """
        file_path = Path(config_file)
        file_path.parent.mkdir(parents=True, exist_ok=True)

        # Convert configs to dictionaries
        configs_list = []
        for config in self.configs.values():
            config_dict = {
                'config_id': config.config_id,
                'name': config.name,
                'description': config.description,
                'model': config.model,
                'temperature': config.temperature,
                'max_tokens': config.max_tokens,
                'top_p': config.top_p,
                'system_prompt_version': config.system_prompt_version,
            }

            if config.agent_role_description:
                config_dict['agent_role_description'] = config.agent_role_description
            if config.tool_config:
                config_dict['tool_config'] = config.tool_config
            if config.cost_per_1k_tokens:
                config_dict['cost_per_1k_tokens'] = config.cost_per_1k_tokens
            if config.expected_latency_ms:
                config_dict['expected_latency_ms'] = config.expected_latency_ms
            if config.tags:
                config_dict['tags'] = config.tags

            configs_list.append(config_dict)

        # Save to file
        data = {'configs': configs_list}
        with open(file_path, 'w', encoding='utf-8') as f:
            yaml.dump(data, f, default_flow_style=False, allow_unicode=True)

        self.logger.info(f"Saved {len(configs_list)} configurations to {config_file}")

    @staticmethod
    def create_default_configs() -> 'ConfigurationRegistry':
        """
        Create registry with default comparison configurations.

        Returns:
            ConfigurationRegistry with default configs
        """
        registry = ConfigurationRegistry()

        # Production baseline
        registry.register(AgentConfiguration(
            config_id="prod-baseline",
            name="Production Baseline",
            description="Current production configuration (deepseek-chat, temp=0.7)",
            model="deepseek-chat",
            temperature=0.7,
            max_tokens=4096,
            top_p=1.0,
            system_prompt_version="v1",
            cost_per_1k_tokens=0.0014,
            tags=["production", "baseline"]
        ))

        # Low temperature for consistency
        registry.register(AgentConfiguration(
            config_id="low-temp",
            name="Low Temperature (0.3)",
            description="More deterministic responses for consistency testing",
            model="deepseek-chat",
            temperature=0.3,
            max_tokens=4096,
            top_p=1.0,
            system_prompt_version="v1",
            cost_per_1k_tokens=0.0014,
            tags=["experimental", "low-variance"]
        ))

        # High temperature for creativity
        registry.register(AgentConfiguration(
            config_id="high-temp",
            name="High Temperature (1.0)",
            description="More creative and diverse responses",
            model="deepseek-chat",
            temperature=1.0,
            max_tokens=4096,
            top_p=1.0,
            system_prompt_version="v1",
            cost_per_1k_tokens=0.0014,
            tags=["experimental", "high-variance"]
        ))

        # Reasoner model
        registry.register(AgentConfiguration(
            config_id="reasoner",
            name="DeepSeek Reasoner",
            description="Extended reasoning model for complex scenarios",
            model="deepseek-reasoner",
            temperature=0.7,
            max_tokens=4096,
            top_p=1.0,
            system_prompt_version="v1",
            cost_per_1k_tokens=0.0028,
            expected_latency_ms=12000,
            tags=["experimental", "reasoner"]
        ))

        return registry

    def __len__(self) -> int:
        """Return number of registered configurations."""
        return len(self.configs)

    def __contains__(self, config_id: str) -> bool:
        """Check if config_id exists in registry."""
        return config_id in self.configs

    def __repr__(self) -> str:
        """String representation of registry."""
        return f"ConfigurationRegistry(configs={len(self.configs)})"
