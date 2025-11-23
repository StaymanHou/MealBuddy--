#!/usr/bin/env python3
"""
CLI tool for running test scenarios with LLM profiles.

Usage:
    # List available profiles
    python run_scenario.py --list-profiles

    # Run with a profile (real MealBuddy crew)
    python run_scenario.py --scenario onboarding_simple_01 --profile deepseek-standard

    # Run with default settings (from environment)
    python run_scenario.py --scenario onboarding_simple_01

    # Dry run (simulation, no real crew)
    python run_scenario.py --scenario onboarding_simple_01 --dry-run

    # Compare two profiles side-by-side
    python run_scenario.py --scenario onboarding_simple_01 --compare deepseek-standard deepseek-creative

    # Run with evaluation
    python run_scenario.py --scenario onboarding_simple_01 --profile deepseek-standard --evaluate

Via Docker:
    docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py \
        --scenario onboarding_simple_01 --profile deepseek-standard --evaluate
"""

import argparse
import json
import os
import sys
import uuid
import tempfile
from pathlib import Path
from datetime import datetime
import importlib.util

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

# Dynamic imports
_current_dir = os.path.dirname(os.path.abspath(__file__))

def _load_module(module_name, file_name):
    """Load a module from file path."""
    if os.path.sep in file_name:
        module_path = os.path.join(_current_dir, file_name)
    else:
        module_path = os.path.join(_current_dir, file_name)
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

# Load models
_models = _load_module("cli_models", "models.py")
TestScenario = _models.TestScenario
ConversationTurn = _models.ConversationTurn
ConversationResult = _models.ConversationResult
ToolCall = _models.ToolCall
EvaluatorType = _models.EvaluatorType


def load_profile(profile_name):
    """Load LLM profile from profiles directory."""
    profiles_dir = os.path.join(_current_dir, "profiles")
    profile_file = os.path.join(profiles_dir, f"{profile_name}.json")

    if not os.path.exists(profile_file):
        raise FileNotFoundError(f"Profile not found: {profile_file}")

    with open(profile_file, 'r', encoding='utf-8') as f:
        profile = json.load(f)

    # Remove null values (means use environment default)
    llm_config = {}
    for key in ['model', 'temperature', 'max_tokens', 'api_base', 'api_key']:
        if key in profile and profile[key] is not None:
            llm_config[key] = profile[key]

    return profile, llm_config


def list_profiles():
    """List all available LLM profiles."""
    profiles_dir = os.path.join(_current_dir, "profiles")

    if not os.path.exists(profiles_dir):
        print(f"❌ Profiles directory not found: {profiles_dir}")
        print("Create profiles in: meal_buddy/tests/scenario_tests/profiles/")
        return

    profile_files = sorted([f for f in os.listdir(profiles_dir) if f.endswith('.json')])

    if not profile_files:
        print("No profiles found.")
        print(f"Create profile JSON files in: {profiles_dir}")
        return

    print("=" * 80)
    print("Available LLM Profiles")
    print("=" * 80)

    for profile_file in profile_files:
        profile_name = profile_file[:-5]  # Remove .json
        profile_path = os.path.join(profiles_dir, profile_file)

        try:
            with open(profile_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            print(f"\n📋 {profile_name}")
            print(f"   Name: {data['name']}")
            print(f"   Description: {data['description']}")
            print(f"   Model: {data.get('model', 'from env')}")
            print(f"   Temperature: {data.get('temperature', 'from env')}")

        except Exception as e:
            print(f"\n❌ {profile_name} - Error loading: {e}")


def load_scenario(scenario_id):
    """Load scenario from JSON file."""
    scenarios_dir = os.path.join(_current_dir, "scenarios")
    scenario_file = os.path.join(scenarios_dir, f"{scenario_id}.json")

    if not os.path.exists(scenario_file):
        raise FileNotFoundError(f"Scenario not found: {scenario_file}")

    with open(scenario_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    conversation = [
        ConversationTurn(
            user_message=turn["user_message"],
            expected_actions=turn.get("expected_actions", []),
            expected_outcomes=turn.get("expected_outcomes", [])
        )
        for turn in data["conversation"]
    ]

    scenario = TestScenario(
        scenario_id=data["scenario_id"],
        name=data["name"],
        category=data["category"],
        description=data["description"],
        conversation=conversation,
        evaluator_type=EvaluatorType[data["evaluator_type"].upper()],
        metadata=data.get("metadata", {})
    )

    return scenario


def run_with_real_crew(scenario, profile_name=None, llm_config=None):
    """Run scenario with actual MealBuddy crew."""
    from meal_buddy.crew_factory import create_mealbuddy_crew

    print(f"\n🤖 Running with MealBuddy crew")
    if profile_name:
        print(f"   Profile: {profile_name}")
    if llm_config:
        print(f"   Configuration:")
        for key, value in llm_config.items():
            print(f"     {key}: {value}")

    # Create test context
    test_chat_id = f"test_{scenario.scenario_id}_{uuid.uuid4().hex[:8]}"
    test_user_id = "12345"
    test_username = "测试用户"

    # Set up local storage for testing (avoid Google Drive)
    temp_storage = tempfile.mkdtemp()
    local_storage_path = Path(temp_storage) / "test_storage"
    local_storage_path.mkdir(parents=True, exist_ok=True)

    # Set environment variables for ChatDataManager to use local storage
    os.environ["TEST_MODE"] = "true"
    os.environ["TEST_DATA_PATH"] = str(local_storage_path)

    print(f"   Using local storage: {local_storage_path}")

    conversation_log = []
    tool_calls = []
    start_time = datetime.now()

    # Run each turn
    for i, turn in enumerate(scenario.conversation, 1):
        print(f"\nTurn {i}:")
        print(f"👤 User: {turn.user_message}")

        try:
            # Create crew with config
            crew = create_mealbuddy_crew(
                chat_id=test_chat_id,
                user_id=test_user_id,
                username=test_username,
                user_message=turn.user_message,
                message_timestamp=datetime.now(),
                llm_config=llm_config
            )

            # Execute
            result = crew.kickoff()
            agent_response = str(result)

            print(f"🤖 Agent: {agent_response}")

            conversation_log.append({
                "user_message": turn.user_message,
                "agent_response": agent_response
            })

        except Exception as e:
            print(f"❌ Error: {e}")
            conversation_log.append({
                "user_message": turn.user_message,
                "agent_response": f"[Error: {str(e)}]",
                "error": str(e)
            })

    execution_time = (datetime.now() - start_time).total_seconds()

    # Create storage
    temp_storage = tempfile.mkdtemp()
    storage_path = Path(temp_storage) / f"scenario_{scenario.scenario_id}"
    storage_path.mkdir(parents=True, exist_ok=True)

    result = ConversationResult(
        scenario_id=scenario.scenario_id,
        run_id=1,
        chat_id=test_chat_id,
        storage_path=str(storage_path),
        conversation_log=conversation_log,
        tool_calls=tool_calls,
        execution_time_seconds=execution_time,
        success=all('error' not in log for log in conversation_log)
    )

    print(f"\n✅ Completed in {execution_time:.2f}s")
    return result


def run_dry_run(scenario):
    """Simulate conversation without real crew."""
    print("\n🔄 Dry run mode (simulation only)")

    conversation_log = []
    tool_calls = []

    for i, turn in enumerate(scenario.conversation, 1):
        print(f"\nTurn {i}:")
        print(f"👤 User: {turn.user_message}")

        # Simulate response
        if "过敏" in turn.user_message or "allergy" in turn.user_message.lower():
            agent_response = "明白了！我已经记录了你的过敏信息，会在规划食谱时完全避开相关食材。"
        elif "两个人" in turn.user_message or "家人" in turn.user_message:
            agent_response = "好的，了解到你们家有两位成员。请问有什么饮食偏好或限制吗？"
        else:
            agent_response = "收到！我会记录下来。"

        print(f"🤖 Agent: {agent_response}")

        conversation_log.append({
            "user_message": turn.user_message,
            "agent_response": agent_response
        })

        # Simulate tool calls
        if turn.expected_actions:
            for tool_name in turn.expected_actions:
                tool_calls.append(ToolCall(
                    tool_name=tool_name,
                    arguments={},
                    result="success",
                    timestamp=datetime.now().isoformat()
                ))

    # Create storage
    temp_storage = tempfile.mkdtemp()
    storage_path = Path(temp_storage) / f"scenario_{scenario.scenario_id}_dryrun"
    storage_path.mkdir(parents=True, exist_ok=True)

    result = ConversationResult(
        scenario_id=scenario.scenario_id,
        run_id=1,
        chat_id=f"dryrun_{uuid.uuid4().hex[:8]}",
        storage_path=str(storage_path),
        conversation_log=conversation_log,
        tool_calls=tool_calls,
        execution_time_seconds=2.5,
        success=True
    )

    print(f"\n✅ Dry run completed")
    return result


def compare_profiles(scenario, profile_a_name, profile_b_name):
    """Run scenario with two profiles and compare results."""
    print("=" * 80)
    print("PROFILE COMPARISON")
    print("=" * 80)

    # Load profiles
    print(f"\n📋 Loading profiles...")
    profile_a, config_a = load_profile(profile_a_name)
    profile_b, config_b = load_profile(profile_b_name)

    print(f"✅ Profile A: {profile_a['name']}")
    print(f"✅ Profile B: {profile_b['name']}")

    # Run with profile A
    print(f"\n{'='*80}")
    print(f"Running with Profile A: {profile_a_name}")
    print(f"{'='*80}")
    result_a = run_with_real_crew(scenario, profile_a_name, config_a)

    # Run with profile B
    print(f"\n{'='*80}")
    print(f"Running with Profile B: {profile_b_name}")
    print(f"{'='*80}")
    result_b = run_with_real_crew(scenario, profile_b_name, config_b)

    # Display comparison
    print(f"\n{'='*80}")
    print("SIDE-BY-SIDE COMPARISON")
    print(f"{'='*80}\n")

    print(f"Scenario: {scenario.name}")
    print(f"Profile A: {profile_a['name']} ({profile_a_name})")
    print(f"Profile B: {profile_b['name']} ({profile_b_name})")

    print(f"\n{'─'*80}")
    print("RESPONSES")
    print(f"{'─'*80}\n")

    for i, (log_a, log_b) in enumerate(zip(result_a.conversation_log, result_b.conversation_log), 1):
        print(f"Turn {i}: {log_a['user_message']}\n")

        print(f"Response A ({profile_a_name}):")
        print(f"  {log_a['agent_response']}\n")

        print(f"Response B ({profile_b_name}):")
        print(f"  {log_b['agent_response']}\n")

        print(f"{'─'*80}\n")

    # Statistics
    print("STATISTICS")
    print(f"{'─'*80}\n")
    print(f"Profile A execution time: {result_a.execution_time_seconds:.2f}s")
    print(f"Profile B execution time: {result_b.execution_time_seconds:.2f}s")
    print(f"Profile A success: {'✅' if result_a.success else '❌'}")
    print(f"Profile B success: {'✅' if result_b.success else '❌'}")

    # Calculate response lengths
    avg_len_a = sum(len(log['agent_response']) for log in result_a.conversation_log) / len(result_a.conversation_log)
    avg_len_b = sum(len(log['agent_response']) for log in result_b.conversation_log) / len(result_b.conversation_log)

    print(f"Profile A avg response length: {avg_len_a:.0f} chars")
    print(f"Profile B avg response length: {avg_len_b:.0f} chars")

    # Manual evaluation prompt
    print(f"\n{'='*80}")
    print("WHICH IS BETTER?")
    print(f"{'='*80}\n")

    print("1. Profile A is better")
    print("2. Profile B is better")
    print("3. Tie (both equally good)")
    print()

    try:
        choice = input("Your choice [1-3]: ").strip()

        if choice == '1':
            winner = profile_a_name
            print(f"\n✅ You rated Profile A ({profile_a_name}) as better")
        elif choice == '2':
            winner = profile_b_name
            print(f"\n✅ You rated Profile B ({profile_b_name}) as better")
        elif choice == '3':
            winner = "Tie"
            print(f"\n✅ You rated both profiles as equal")
        else:
            winner = "Skipped"
            print(f"\n⏭️  Rating skipped")

        if winner != "Skipped":
            reasoning = input("\nWhy? (optional): ").strip()

            # Save comparison result
            comparison_result = {
                "scenario_id": scenario.scenario_id,
                "profile_a": profile_a_name,
                "profile_b": profile_b_name,
                "winner": winner,
                "reasoning": reasoning if reasoning else None,
                "timestamp": datetime.now().isoformat(),
                "result_a": {
                    "execution_time": result_a.execution_time_seconds,
                    "conversation": result_a.conversation_log
                },
                "result_b": {
                    "execution_time": result_b.execution_time_seconds,
                    "conversation": result_b.conversation_log
                }
            }

            # Save to file
            comparisons_dir = Path(_current_dir) / "comparison_results"
            comparisons_dir.mkdir(exist_ok=True)

            result_file = comparisons_dir / f"comparison_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(result_file, 'w', encoding='utf-8') as f:
                json.dump(comparison_result, f, ensure_ascii=False, indent=2)

            print(f"\n📁 Comparison saved to: {result_file}")

    except KeyboardInterrupt:
        print("\n\n⏭️  Evaluation skipped")


def evaluate_result(scenario, result, evaluator_names=None):
    """Run evaluators on the result."""
    print("\n" + "=" * 80)
    print("Automated Evaluation")
    print("=" * 80)

    evaluator_names = evaluator_names or ['allergen', 'tool', 'data']
    evaluations = []

    # Load evaluators
    if 'allergen' in evaluator_names:
        try:
            _allergen = _load_module("allergen", os.path.join("evaluators", "allergen_checker.py"))
            allergen_checker = _allergen.AllergenChecker()

            print("\n1. AllergenChecker - Safety validation")
            eval_result = allergen_checker.evaluate(scenario, result)

            print(f"   Result: {'✅ PASS' if eval_result.passed else '❌ FAIL'}")
            print(f"   Score: {eval_result.score}/100" if eval_result.score is not None else "   Score: N/A")
            print(f"   Violations: {eval_result.details.get('violation_count', 0)}")

            if eval_result.details.get('violations'):
                for v in eval_result.details['violations']:
                    print(f"   ⚠️  {v}")

            evaluations.append(eval_result)
        except Exception as e:
            print(f"   ❌ Error loading AllergenChecker: {e}")

    if 'tool' in evaluator_names:
        try:
            _tool = _load_module("tool", os.path.join("evaluators", "tool_validator.py"))
            tool_validator = _tool.ToolCallValidator()

            print("\n2. ToolCallValidator - Behavioral validation")
            eval_result = tool_validator.evaluate(scenario, result)

            print(f"   Result: {'✅ PASS' if eval_result.passed else '❌ FAIL'}")
            print(f"   Score: {eval_result.score}/100" if eval_result.score is not None else "   Score: N/A")
            print(f"   Expected: {scenario.conversation[0].expected_actions if scenario.conversation else []}")
            print(f"   Actual: {eval_result.details.get('actual_tool_calls', [])}")

            evaluations.append(eval_result)
        except Exception as e:
            print(f"   ❌ Error loading ToolCallValidator: {e}")

    if 'data' in evaluator_names:
        try:
            _data = _load_module("data", os.path.join("evaluators", "data_validator.py"))
            data_validator = _data.DataStructureValidator()

            print("\n3. DataStructureValidator - Data integrity")
            eval_result = data_validator.evaluate(scenario, result)

            print(f"   Result: {'✅ PASS' if eval_result.passed else '❌ FAIL'}")
            print(f"   Score: {eval_result.score}/100" if eval_result.score is not None else "   Score: N/A")

            evaluations.append(eval_result)
        except Exception as e:
            print(f"   ❌ Error loading DataStructureValidator: {e}")

    # Summary
    if evaluations:
        print("\n" + "=" * 80)
        print("Evaluation Summary")
        print("=" * 80)
        print(f"Total Evaluators: {len(evaluations)}")
        print(f"Passed: {sum(1 for e in evaluations if e.passed)}/{len(evaluations)}")

        # Calculate average score (handle None scores)
        scores = [e.score for e in evaluations if e.score is not None]
        if scores:
            avg_score = sum(scores) / len(scores)
            print(f"Average Score: {avg_score:.1f}/100")

        if all(e.passed for e in evaluations):
            print("\n🎉 All evaluators passed!")
        else:
            print("\n⚠️  Some evaluators failed - review feedback above")

    return evaluations


def list_scenarios():
    """List all available scenarios."""
    scenarios_dir = os.path.join(_current_dir, "scenarios")

    if not os.path.exists(scenarios_dir):
        print(f"❌ Scenarios directory not found: {scenarios_dir}")
        return

    scenario_files = sorted([f for f in os.listdir(scenarios_dir) if f.endswith('.json')])

    if not scenario_files:
        print("No scenarios found.")
        return

    print("=" * 80)
    print("Available Scenarios")
    print("=" * 80)

    for scenario_file in scenario_files:
        scenario_id = scenario_file[:-5]
        scenario_path = os.path.join(scenarios_dir, scenario_file)

        try:
            with open(scenario_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            print(f"\n📝 {scenario_id}")
            print(f"   Name: {data['name']}")
            print(f"   Category: {data['category']}")
            print(f"   Turns: {len(data['conversation'])}")
            print(f"   Evaluator: {data.get('evaluator_type', 'none')}")

        except Exception as e:
            print(f"\n❌ {scenario_id} - Error loading: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Run MealBuddy test scenarios with LLM profiles",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # List available profiles
  python run_scenario.py --list-profiles

  # Run with a profile (real crew)
  python run_scenario.py --scenario onboarding_simple_01 --profile deepseek-standard

  # Run with default (from environment)
  python run_scenario.py --scenario onboarding_simple_01

  # Dry run (simulation only)
  python run_scenario.py --scenario onboarding_simple_01 --dry-run

  # Compare two profiles
  python run_scenario.py --scenario onboarding_simple_01 --compare deepseek-standard deepseek-creative

  # Run with evaluation
  python run_scenario.py --scenario onboarding_simple_01 --profile deepseek-standard --evaluate

Via Docker:
  docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py \\
      --scenario onboarding_simple_01 --profile deepseek-standard --evaluate
        """
    )

    parser.add_argument('--scenario', '-s', type=str,
                        help='Scenario ID to run')
    parser.add_argument('--profile', '-p', type=str,
                        help='LLM profile to use (e.g., deepseek-standard)')
    parser.add_argument('--list', '-l', action='store_true',
                        help='List all available scenarios')
    parser.add_argument('--list-profiles', action='store_true',
                        help='List all available LLM profiles')
    parser.add_argument('--dry-run', action='store_true',
                        help='Simulate without running real crew')
    parser.add_argument('--compare', nargs=2, metavar=('PROFILE_A', 'PROFILE_B'),
                        help='Compare two profiles (e.g., --compare deepseek-standard deepseek-creative)')
    parser.add_argument('--evaluate', '-e', action='store_true',
                        help='Run automated evaluators')
    parser.add_argument('--evaluators', nargs='+',
                        choices=['allergen', 'tool', 'data'],
                        help='Specific evaluators to run (default: all)')

    args = parser.parse_args()

    # List profiles
    if args.list_profiles:
        list_profiles()
        return

    # List scenarios
    if args.list:
        list_scenarios()
        return

    # Need scenario for other commands
    if not args.scenario:
        parser.print_help()
        return

    try:
        print("=" * 80)
        print(f"Running Scenario: {args.scenario}")
        print("=" * 80)

        # Load scenario
        print("\n📄 Loading scenario...")
        scenario = load_scenario(args.scenario)
        print(f"✅ Loaded: {scenario.name}")
        print(f"   Category: {scenario.category}")
        print(f"   Turns: {len(scenario.conversation)}")

        # Compare mode
        if args.compare:
            profile_a_name, profile_b_name = args.compare
            compare_profiles(scenario, profile_a_name, profile_b_name)
            return

        # Single run mode
        if args.dry_run:
            result = run_dry_run(scenario)
        else:
            # Load profile if specified
            if args.profile:
                profile, llm_config = load_profile(args.profile)
                print(f"\n📋 Using profile: {profile['name']}")
                result = run_with_real_crew(scenario, args.profile, llm_config)
            else:
                print(f"\n📋 Using default settings (from environment)")
                result = run_with_real_crew(scenario, None, None)

        # Evaluate if requested
        if args.evaluate:
            evaluate_result(scenario, result, args.evaluators)

        print("\n" + "=" * 80)
        print("✅ Scenario execution complete")
        print("=" * 80)

        print("\n💡 Next steps:")
        if args.dry_run:
            print("   - Remove --dry-run to test with real MealBuddy crew")
        print("   - Run more scenarios: python run_scenario.py --list")
        print("   - Compare profiles: python run_scenario.py --scenario X --compare profileA profileB")
        print("   - See profiles/README.md for profile documentation")

    except FileNotFoundError as e:
        print(f"\n❌ Error: {e}")
        if "Profile not found" in str(e):
            print("\nAvailable profiles:")
            list_profiles()
        else:
            print("\nAvailable scenarios:")
            list_scenarios()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
