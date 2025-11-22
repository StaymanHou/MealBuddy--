"""
Human review helper for inspecting test scenario results.

This tool helps developers review conversation logs and judge evaluations
for failed or questionable test scenarios.
"""

import os
import json
import glob
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime


class LogReviewer:
    """Helper for reviewing test scenario logs."""

    def __init__(self, test_data_path: str = "test_data"):
        """
        Initialize log reviewer.

        Args:
            test_data_path: Base path for test data
        """
        self.test_data_path = Path(test_data_path)

    def find_scenario_runs(self, scenario_id: str) -> List[Path]:
        """
        Find all runs for a specific scenario.

        Args:
            scenario_id: Scenario ID to search for

        Returns:
            List of paths to run directories
        """
        pattern = f"test_{scenario_id}_run*"
        paths = list(self.test_data_path.glob(pattern))
        return sorted(paths)

    def list_all_scenarios(self) -> List[Dict[str, Any]]:
        """
        List all test scenarios found in test data.

        Returns:
            List of scenario summaries
        """
        scenarios = []
        for run_path in self.test_data_path.glob("test_*"):
            conv_logs = list((run_path / "artifacts").glob("*_conversation.json"))
            if conv_logs:
                try:
                    with open(conv_logs[0], 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        scenarios.append({
                            "scenario_id": data.get("scenario_id"),
                            "scenario_name": data.get("scenario_name"),
                            "run_path": str(run_path),
                            "timestamp": data.get("timestamp")
                        })
                except Exception as e:
                    print(f"Warning: Failed to read {conv_logs[0]}: {e}")
        return scenarios

    def review_scenario(self, scenario_id: str, run_id: Optional[int] = None):
        """
        Review a specific scenario, showing conversation and judge evaluation.

        Args:
            scenario_id: Scenario ID to review
            run_id: Specific run ID to review (None = all runs)
        """
        runs = self.find_scenario_runs(scenario_id)

        if not runs:
            print(f"❌ No runs found for scenario: {scenario_id}")
            return

        print(f"\n{'='*80}")
        print(f"📋 Reviewing Scenario: {scenario_id}")
        print(f"{'='*80}")
        print(f"Found {len(runs)} run(s)\n")

        for run_path in runs:
            # Extract run ID from path
            path_run_id = self._extract_run_id(run_path)

            # Skip if specific run requested and this isn't it
            if run_id is not None and path_run_id != run_id:
                continue

            self._review_single_run(run_path)

    def _extract_run_id(self, run_path: Path) -> int:
        """Extract run ID from path name."""
        # Pattern: test_SC-XX-XX_run01_uuid
        parts = run_path.name.split("_")
        for part in parts:
            if part.startswith("run"):
                try:
                    return int(part.replace("run", ""))
                except ValueError:
                    pass
        return 0

    def _review_single_run(self, run_path: Path):
        """
        Review a single test run.

        Args:
            run_path: Path to run directory
        """
        artifacts_dir = run_path / "artifacts"

        # Load conversation log
        conv_logs = list(artifacts_dir.glob("*_conversation.json"))
        if not conv_logs:
            print(f"⚠️  No conversation log found in {run_path}")
            return

        with open(conv_logs[0], 'r', encoding='utf-8') as f:
            conv_data = json.load(f)

        # Load judge evaluation (if exists)
        judge_logs = list(artifacts_dir.glob("*_judge_eval.json"))
        judge_data = None
        if judge_logs:
            with open(judge_logs[0], 'r', encoding='utf-8') as f:
                judge_data = json.load(f)

        # Display
        print(f"\n{'-'*80}")
        print(f"🔍 Run: {run_path.name}")
        print(f"{'-'*80}")

        # Scenario info
        print(f"\n📝 Scenario Information:")
        print(f"   ID: {conv_data.get('scenario_id')}")
        print(f"   Name: {conv_data.get('scenario_name')}")
        print(f"   Category: {conv_data.get('scenario_category')}")
        print(f"   Description: {conv_data.get('scenario_description')}")
        print(f"   Timestamp: {conv_data.get('timestamp')}")

        # Evaluation criteria
        if conv_data.get('evaluation_criteria'):
            print(f"\n🎯 Evaluation Criteria:")
            for idx, criterion in enumerate(conv_data['evaluation_criteria'], 1):
                print(f"   {idx}. {criterion}")

        # Conversation turns
        print(f"\n💬 Conversation:")
        for turn in conv_data.get('conversation_turns', []):
            print(f"\n   Turn {turn['turn_id']}:")
            print(f"   [User]: {turn['user_message']}")
            print(f"   [Agent]: {turn['agent_response']}")

            # Tool calls
            if turn.get('tool_calls'):
                print(f"   [Tools]: {', '.join(tc.get('tool', 'unknown') for tc in turn['tool_calls'])}")

            # Expected outcomes
            if turn.get('expected_outcomes'):
                print(f"   [Expected Outcomes]:")
                for outcome in turn['expected_outcomes']:
                    print(f"      - {outcome}")

            print(f"   [Time]: {turn.get('execution_time_seconds', 0):.2f}s")

        # Execution summary
        summary = conv_data.get('execution_summary', {})
        print(f"\n📊 Execution Summary:")
        print(f"   Total Turns: {summary.get('total_turns', 0)}")
        print(f"   Total Tool Calls: {summary.get('total_tool_calls', 0)}")
        print(f"   Total Time: {summary.get('total_execution_time', 0):.2f}s")

        # Final data state
        data_state = conv_data.get('final_data_state', {})
        if any(data_state.values()):
            print(f"\n💾 Final Data State:")
            for filename, content in data_state.items():
                if content:
                    print(f"   ✅ {filename}: Present")
                else:
                    print(f"   ❌ {filename}: Missing")

        # Judge evaluation
        if judge_data:
            print(f"\n⚖️  Judge Evaluation:")
            parsed_eval = judge_data.get('parsed_evaluation', {})
            score = parsed_eval.get('score', 0)
            passed = parsed_eval.get('passed', False)

            # Color code based on result
            status = "✅ PASSED" if passed else "❌ FAILED"
            print(f"   Status: {status}")
            print(f"   Score: {score}/10")
            print(f"   Reasoning: {parsed_eval.get('reasoning', 'N/A')}")

            if parsed_eval.get('correctness_notes'):
                print(f"   Correctness: {parsed_eval['correctness_notes']}")
            if parsed_eval.get('quality_notes'):
                print(f"   Quality: {parsed_eval['quality_notes']}")
            if parsed_eval.get('context_notes'):
                print(f"   Context: {parsed_eval['context_notes']}")

            # Judge config
            judge_config = judge_data.get('judge_config', {})
            print(f"\n   Judge Model: {judge_config.get('model', 'unknown')}")
            print(f"   Judge Temperature: {judge_config.get('temperature', 'unknown')}")
        else:
            print(f"\n⚠️  No judge evaluation found")

        print(f"\n📁 Artifacts Location: {artifacts_dir}")
        print(f"{'-'*80}\n")

    def compare_runs(self, scenario_id: str):
        """
        Compare all runs of a scenario side-by-side.

        Args:
            scenario_id: Scenario ID to compare
        """
        runs = self.find_scenario_runs(scenario_id)

        if len(runs) < 2:
            print(f"⚠️  Need at least 2 runs to compare (found {len(runs)})")
            return

        print(f"\n{'='*80}")
        print(f"📊 Comparing Runs for Scenario: {scenario_id}")
        print(f"{'='*80}\n")

        # Collect data from all runs
        run_data = []
        for run_path in runs:
            artifacts_dir = run_path / "artifacts"
            judge_logs = list(artifacts_dir.glob("*_judge_eval.json"))
            conv_logs = list(artifacts_dir.glob("*_conversation.json"))

            if judge_logs and conv_logs:
                with open(judge_logs[0], 'r') as f:
                    judge_data = json.load(f)
                with open(conv_logs[0], 'r') as f:
                    conv_data = json.load(f)

                run_data.append({
                    "run_path": run_path.name,
                    "score": judge_data['parsed_evaluation']['score'],
                    "passed": judge_data['parsed_evaluation']['passed'],
                    "reasoning": judge_data['parsed_evaluation']['reasoning'],
                    "execution_time": conv_data['execution_summary']['total_execution_time']
                })

        # Display comparison table
        print(f"{'Run':<30} {'Score':<10} {'Status':<10} {'Time':<10}")
        print(f"{'-'*70}")

        scores = []
        for data in run_data:
            status = "✅ PASS" if data['passed'] else "❌ FAIL"
            print(f"{data['run_path']:<30} {data['score']:<10.1f} {status:<10} {data['execution_time']:<10.2f}s")
            scores.append(data['score'])

        # Statistics
        if scores:
            avg_score = sum(scores) / len(scores)
            min_score = min(scores)
            max_score = max(scores)
            variance = sum((s - avg_score) ** 2 for s in scores) / len(scores)
            std_dev = variance ** 0.5

            print(f"\n📈 Statistics:")
            print(f"   Average Score: {avg_score:.2f}")
            print(f"   Score Range: {min_score:.1f} - {max_score:.1f}")
            print(f"   Std Deviation: {std_dev:.2f}")

            if std_dev > 1.5:
                print(f"   ⚠️  High variance detected - judge may be inconsistent!")


def main():
    """Main entry point for command-line usage."""
    reviewer = LogReviewer()

    if len(sys.argv) < 2:
        print("Usage:")
        print("  python review_logs.py list                    # List all scenarios")
        print("  python review_logs.py review <scenario_id>    # Review specific scenario")
        print("  python review_logs.py compare <scenario_id>   # Compare runs")
        return

    command = sys.argv[1]

    if command == "list":
        scenarios = reviewer.list_all_scenarios()
        print(f"\n📋 Found {len(scenarios)} test scenario(s):\n")
        for scenario in scenarios:
            print(f"  {scenario['scenario_id']}: {scenario['scenario_name']}")
            print(f"     Path: {scenario['run_path']}")
            print(f"     Time: {scenario['timestamp']}")
            print()

    elif command == "review" and len(sys.argv) >= 3:
        scenario_id = sys.argv[2]
        run_id = int(sys.argv[3]) if len(sys.argv) >= 4 else None
        reviewer.review_scenario(scenario_id, run_id)

    elif command == "compare" and len(sys.argv) >= 3:
        scenario_id = sys.argv[2]
        reviewer.compare_runs(scenario_id)

    else:
        print("❌ Invalid command or missing arguments")
        print("Use: python review_logs.py list|review|compare <scenario_id>")


if __name__ == "__main__":
    main()
