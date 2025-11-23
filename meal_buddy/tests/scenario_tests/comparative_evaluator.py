"""
Comparative Evaluator for blind human evaluation of configuration comparisons.

This module provides interactive CLI tools for humans to evaluate and compare
different agent configurations WITHOUT seeing configuration details (blind evaluation).
Supports Binary, Rating, and Detailed evaluation modes.
"""

import json
import random
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime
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
_models = _load_module("evaluator_models", "models.py")
_comparative_runner_module = _load_module("evaluator_comparative_runner", "comparative_runner.py")

ComparisonRun = _models.ComparisonRun
ComparisonJudgment = _models.ComparisonJudgment
StatisticalResult = _models.StatisticalResult
ComparativeRunner = _comparative_runner_module.ComparativeRunner

logger = logging.getLogger(__name__)


class BlindEvaluationSession:
    """
    Manages blind evaluation session with randomized A/B assignment.

    This ensures evaluators don't know which configuration is which,
    reducing bias in human judgment.
    """

    def __init__(
        self,
        session_id: str,
        comparison_run_id: str,
        config_pair: Tuple[str, str],
        scenario_ids: List[str],
        seed: Optional[int] = None
    ):
        """
        Initialize blind evaluation session.

        Args:
            session_id: Unique session identifier
            comparison_run_id: ID of the ComparisonRun being evaluated
            config_pair: Tuple of (config_1_id, config_2_id) to compare
            scenario_ids: List of scenario IDs to evaluate
            seed: Random seed for reproducibility (default: None)
        """
        self.session_id = session_id
        self.comparison_run_id = comparison_run_id
        self.config_pair = config_pair
        self.scenario_ids = scenario_ids
        self.seed = seed if seed is not None else random.randint(0, 999999)

        # Randomize A/B assignment for each scenario
        random.seed(self.seed)
        self.scenario_mapping: Dict[str, Tuple[str, str]] = {}

        for scenario_id in scenario_ids:
            # Randomly assign which config is A and which is B
            if random.random() < 0.5:
                self.scenario_mapping[scenario_id] = (config_pair[0], config_pair[1])
            else:
                self.scenario_mapping[scenario_id] = (config_pair[1], config_pair[0])

        logger.info(
            f"Created blind evaluation session: {session_id}\n"
            f"  Comparing: {config_pair[0]} vs {config_pair[1]}\n"
            f"  Scenarios: {len(scenario_ids)}\n"
            f"  Random seed: {self.seed}"
        )

    def get_config_for_label(self, scenario_id: str, label: str) -> str:
        """
        Get actual config_id for anonymized label (A or B).

        Args:
            scenario_id: Scenario being evaluated
            label: "A" or "B"

        Returns:
            Actual config_id
        """
        config_a, config_b = self.scenario_mapping[scenario_id]
        return config_a if label == "A" else config_b

    def get_label_for_config(self, scenario_id: str, config_id: str) -> str:
        """
        Get anonymized label (A or B) for actual config_id.

        Args:
            scenario_id: Scenario being evaluated
            config_id: Actual config ID

        Returns:
            "A" or "B"
        """
        config_a, config_b = self.scenario_mapping[scenario_id]
        return "A" if config_id == config_a else "B"

    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization."""
        return {
            "session_id": self.session_id,
            "comparison_run_id": self.comparison_run_id,
            "config_pair": self.config_pair,
            "scenario_ids": self.scenario_ids,
            "seed": self.seed,
            "scenario_mapping": self.scenario_mapping
        }

    @staticmethod
    def from_dict(data: Dict) -> 'BlindEvaluationSession':
        """Load from dictionary."""
        session = BlindEvaluationSession.__new__(BlindEvaluationSession)
        session.session_id = data["session_id"]
        session.comparison_run_id = data["comparison_run_id"]
        session.config_pair = tuple(data["config_pair"])
        session.scenario_ids = data["scenario_ids"]
        session.seed = data["seed"]
        session.scenario_mapping = data["scenario_mapping"]
        return session


class ComparativeEvaluator:
    """
    Interactive CLI for blind human evaluation of configuration comparisons.

    Presents results from two configurations side-by-side WITHOUT revealing
    which configuration is which, to avoid bias in human judgment.
    """

    def __init__(
        self,
        comparison_runner: ComparativeRunner,
        evaluations_dir: Optional[str] = None,
        judge_id: str = "human_001"
    ):
        """
        Initialize the comparative evaluator.

        Args:
            comparison_runner: ComparativeRunner for loading comparison results
            evaluations_dir: Directory to save evaluation sessions and judgments
            judge_id: Identifier for the human judge
        """
        self.comparison_runner = comparison_runner
        self.evaluations_dir = evaluations_dir or "test_data/evaluations"
        self.judge_id = judge_id

        # Create evaluations directory
        Path(self.evaluations_dir).mkdir(parents=True, exist_ok=True)

        logger.info(f"ComparativeEvaluator initialized (judge: {judge_id})")

    def start_evaluation(
        self,
        comparison_run_id: str,
        config_pair: Tuple[str, str],
        mode: str = "binary",
        seed: Optional[int] = None
    ) -> str:
        """
        Start a new blind evaluation session.

        Args:
            comparison_run_id: ID of ComparisonRun to evaluate
            config_pair: Tuple of (config_1_id, config_2_id) to compare
            mode: Evaluation mode ("binary", "rating", or "detailed")
            seed: Random seed for reproducibility

        Returns:
            Session ID for this evaluation

        Raises:
            FileNotFoundError: If comparison run not found
            ValueError: If invalid mode or config_pair
        """
        # Load comparison run
        comparison_run = self.comparison_runner.load_comparison_run(comparison_run_id)

        # Validate config pair
        if config_pair[0] not in comparison_run.configurations:
            raise ValueError(f"Config '{config_pair[0]}' not in comparison run")
        if config_pair[1] not in comparison_run.configurations:
            raise ValueError(f"Config '{config_pair[1]}' not in comparison run")

        # Validate mode
        if mode not in ["binary", "rating", "detailed"]:
            raise ValueError(f"Invalid mode: {mode}. Must be binary, rating, or detailed")

        # Create blind evaluation session
        session_id = f"eval_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        blind_session = BlindEvaluationSession(
            session_id=session_id,
            comparison_run_id=comparison_run_id,
            config_pair=config_pair,
            scenario_ids=comparison_run.scenario_ids,
            seed=seed
        )

        # Save session
        self._save_blind_session(blind_session)

        # Create evaluation state
        eval_state = {
            "session_id": session_id,
            "comparison_run_id": comparison_run_id,
            "config_pair": list(config_pair),
            "mode": mode,
            "scenarios_evaluated": [],
            "judgments": [],
            "started_at": datetime.now().isoformat(),
            "completed": False
        }
        self._save_evaluation_state(eval_state)

        logger.info(
            f"Started evaluation session: {session_id}\n"
            f"  Mode: {mode}\n"
            f"  Scenarios: {len(comparison_run.scenario_ids)}\n"
            f"  Config pair: {config_pair} (anonymized as A/B)"
        )

        return session_id

    def evaluate_scenario(
        self,
        session_id: str,
        scenario_id: str,
        winner: str,
        confidence: str,
        reasoning: str,
        score_a: Optional[float] = None,
        score_b: Optional[float] = None,
        dimensions: Optional[Dict[str, str]] = None
    ) -> ComparisonJudgment:
        """
        Record human judgment for a scenario (called programmatically or by CLI).

        Args:
            session_id: Evaluation session ID
            scenario_id: Scenario being evaluated
            winner: "A", "B", or "Tie"
            confidence: "high", "medium", or "low"
            reasoning: Explanation for the judgment
            score_a: Optional score for configuration A (1-10)
            score_b: Optional score for configuration B (1-10)
            dimensions: Optional dimensional evaluations

        Returns:
            ComparisonJudgment object

        Raises:
            ValueError: If invalid inputs
        """
        # Load blind session
        blind_session = self._load_blind_session(session_id)

        # Validate inputs
        if winner not in ["A", "B", "Tie"]:
            raise ValueError(f"Invalid winner: {winner}. Must be A, B, or Tie")
        if confidence not in ["high", "medium", "low"]:
            raise ValueError(f"Invalid confidence: {confidence}. Must be high, medium, or low")
        if scenario_id not in blind_session.scenario_ids:
            raise ValueError(f"Scenario {scenario_id} not in evaluation session")

        # Get actual config IDs from blind session
        config_a_id = blind_session.get_config_for_label(scenario_id, "A")
        config_b_id = blind_session.get_config_for_label(scenario_id, "B")

        # Create judgment
        judgment = ComparisonJudgment(
            scenario_id=scenario_id,
            config_a_id=config_a_id,
            config_b_id=config_b_id,
            winner=winner,
            confidence=confidence,
            reasoning=reasoning,
            score_a=score_a,
            score_b=score_b,
            judge_id=self.judge_id,
            dimensions=dimensions or {}
        )

        # Save judgment
        self._save_judgment(session_id, judgment)

        # Update evaluation state
        eval_state = self._load_evaluation_state(session_id)
        if scenario_id not in eval_state["scenarios_evaluated"]:
            eval_state["scenarios_evaluated"].append(scenario_id)
        eval_state["judgments"].append(judgment.to_dict())

        # Check if evaluation is complete
        if len(eval_state["scenarios_evaluated"]) == len(blind_session.scenario_ids):
            eval_state["completed"] = True
            eval_state["completed_at"] = datetime.now().isoformat()

        self._save_evaluation_state(eval_state)

        logger.info(
            f"Recorded judgment for {scenario_id}: {winner} ({confidence} confidence)\n"
            f"  Progress: {len(eval_state['scenarios_evaluated'])}/{len(blind_session.scenario_ids)}"
        )

        return judgment

    def get_evaluation_progress(self, session_id: str) -> Dict:
        """
        Get progress information for an evaluation session.

        Args:
            session_id: Evaluation session ID

        Returns:
            Dictionary with progress information
        """
        eval_state = self._load_evaluation_state(session_id)
        blind_session = self._load_blind_session(session_id)

        return {
            "session_id": session_id,
            "mode": eval_state["mode"],
            "total_scenarios": len(blind_session.scenario_ids),
            "evaluated_scenarios": len(eval_state["scenarios_evaluated"]),
            "remaining_scenarios": len(blind_session.scenario_ids) - len(eval_state["scenarios_evaluated"]),
            "completed": eval_state["completed"],
            "progress_percent": (len(eval_state["scenarios_evaluated"]) / len(blind_session.scenario_ids)) * 100
        }

    def get_remaining_scenarios(self, session_id: str) -> List[str]:
        """
        Get list of scenarios that haven't been evaluated yet.

        Args:
            session_id: Evaluation session ID

        Returns:
            List of scenario IDs
        """
        eval_state = self._load_evaluation_state(session_id)
        blind_session = self._load_blind_session(session_id)

        evaluated = set(eval_state["scenarios_evaluated"])
        remaining = [s for s in blind_session.scenario_ids if s not in evaluated]

        return remaining

    def get_judgments(self, session_id: str) -> List[ComparisonJudgment]:
        """
        Get all judgments for an evaluation session.

        Args:
            session_id: Evaluation session ID

        Returns:
            List of ComparisonJudgment objects
        """
        session_dir = Path(self.evaluations_dir) / session_id
        judgments_file = session_dir / "judgments.json"

        if not judgments_file.exists():
            return []

        with open(judgments_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        judgments = []
        for j_dict in data.get("judgments", []):
            judgment = ComparisonJudgment(
                scenario_id=j_dict["scenario_id"],
                config_a_id=j_dict["config_a_id"],
                config_b_id=j_dict["config_b_id"],
                winner=j_dict["winner"],
                confidence=j_dict["confidence"],
                reasoning=j_dict["reasoning"],
                score_a=j_dict.get("score_a"),
                score_b=j_dict.get("score_b"),
                judge_id=j_dict["judge_id"],
                timestamp=j_dict["timestamp"],
                dimensions=j_dict.get("dimensions", {})
            )
            judgments.append(judgment)

        return judgments

    def _save_blind_session(self, blind_session: BlindEvaluationSession):
        """Save blind evaluation session to disk."""
        session_dir = Path(self.evaluations_dir) / blind_session.session_id
        session_dir.mkdir(parents=True, exist_ok=True)

        session_file = session_dir / "blind_session.json"
        with open(session_file, 'w', encoding='utf-8') as f:
            json.dump(blind_session.to_dict(), f, ensure_ascii=False, indent=2)

    def _load_blind_session(self, session_id: str) -> BlindEvaluationSession:
        """Load blind evaluation session from disk."""
        session_file = Path(self.evaluations_dir) / session_id / "blind_session.json"

        if not session_file.exists():
            raise FileNotFoundError(f"Evaluation session not found: {session_id}")

        with open(session_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        return BlindEvaluationSession.from_dict(data)

    def _save_evaluation_state(self, eval_state: Dict):
        """Save evaluation state to disk."""
        session_dir = Path(self.evaluations_dir) / eval_state["session_id"]
        session_dir.mkdir(parents=True, exist_ok=True)

        state_file = session_dir / "evaluation_state.json"
        with open(state_file, 'w', encoding='utf-8') as f:
            json.dump(eval_state, f, ensure_ascii=False, indent=2)

    def _load_evaluation_state(self, session_id: str) -> Dict:
        """Load evaluation state from disk."""
        state_file = Path(self.evaluations_dir) / session_id / "evaluation_state.json"

        if not state_file.exists():
            raise FileNotFoundError(f"Evaluation state not found: {session_id}")

        with open(state_file, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _save_judgment(self, session_id: str, judgment: ComparisonJudgment):
        """Save individual judgment incrementally."""
        session_dir = Path(self.evaluations_dir) / session_id
        judgments_file = session_dir / "judgments.json"

        # Load existing judgments
        if judgments_file.exists():
            with open(judgments_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
        else:
            data = {"judgments": []}

        # Append new judgment
        data["judgments"].append(judgment.to_dict())

        # Save back
        with open(judgments_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
