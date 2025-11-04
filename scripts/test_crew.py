#!/usr/bin/env python3
"""
Test script for CrewAI Hierarchical Process and Agent Collaboration.

This script tests the MealBuddy crew with various scenarios:
1. Profile query
2. Meal planning
3. Cooking instructions
"""

import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'meal_buddy', 'src'))

from meal_buddy.crew_factory import create_mealbuddy_crew
from meal_buddy.storage.chat_data_manager import ChatDataManager


def setup_test_data(chat_id: str):
    """Set up test data for the test family."""
    print(f"\n{'='*60}")
    print(f"Setting up test data for chat_id: {chat_id}")
    print(f"{'='*60}\n")

    manager = ChatDataManager(chat_id)

    # Initialize chat
    manager.initialize_chat("group", "Test Family")

    # Add family members
    manager.add_family_member("user_001", "张三", "张三")
    manager.add_family_member("user_002", "李四", "李四")

    # Update profile with preferences
    profile = manager.load_profile()

    # Add dietary preferences
    profile["family_members"]["user_001"]["personal_preferences"] = {
        "allergies": ["花生"],
        "dislikes": ["香菜"],
        "favorites": ["川菜", "烤鸭"]
    }

    profile["family_members"]["user_002"]["personal_preferences"] = {
        "allergies": ["海鲜"],
        "dislikes": [],
        "favorites": ["粤菜", "炖汤"]
    }

    profile["shared_dietary_habits"] = {
        "meals_per_day": 3,
        "cooking_frequency": "每天自己做",
        "preferred_cuisines": ["川菜", "粤菜", "家常菜"]
    }

    manager.save_profile(profile)

    print("✅ Test data setup complete")
    print(f"   - Family members: 张三, 李四")
    print(f"   - 张三 allergies: 花生, dislikes: 香菜")
    print(f"   - 李四 allergies: 海鲜")
    print()


def test_profile_query(chat_id: str):
    """Test: Query family profile."""
    print(f"\n{'='*60}")
    print("TEST 1: Profile Query")
    print(f"{'='*60}\n")

    print("User Message: 我们家有什么饮食偏好？")
    print("\nCreating and executing crew...\n")

    crew = create_mealbuddy_crew(
        chat_id=chat_id,
        user_id="user_001",
        username="张三",
        user_message="我们家有什么饮食偏好？"
    )

    result = crew.kickoff()

    print(f"\n{'='*60}")
    print("RESPONSE:")
    print(f"{'='*60}")
    print(result.raw)
    print(f"{'='*60}\n")

    return result


def test_meal_planning(chat_id: str):
    """Test: Meal planning."""
    print(f"\n{'='*60}")
    print("TEST 2: Meal Planning")
    print(f"{'='*60}\n")

    print("User Message: 帮我规划一下这周的食谱，冰箱里有白菜、鸡蛋、番茄和鸡肉")
    print("\nCreating and executing crew...\n")

    crew = create_mealbuddy_crew(
        chat_id=chat_id,
        user_id="user_001",
        username="张三",
        user_message="帮我规划一下这周的食谱，冰箱里有白菜、鸡蛋、番茄和鸡肉"
    )

    result = crew.kickoff()

    print(f"\n{'='*60}")
    print("RESPONSE:")
    print(f"{'='*60}")
    print(result.raw)
    print(f"{'='*60}\n")

    return result


def test_cooking_instruction(chat_id: str):
    """Test: Cooking instructions."""
    print(f"\n{'='*60}")
    print("TEST 3: Cooking Instructions")
    print(f"{'='*60}\n")

    print("User Message: 番茄炒蛋怎么做？")
    print("\nCreating and executing crew...\n")

    crew = create_mealbuddy_crew(
        chat_id=chat_id,
        user_id="user_002",
        username="李四",
        user_message="番茄炒蛋怎么做？"
    )

    result = crew.kickoff()

    print(f"\n{'='*60}")
    print("RESPONSE:")
    print(f"{'='*60}")
    print(result.raw)
    print(f"{'='*60}\n")

    return result


def test_casual_chat(chat_id: str):
    """Test: Casual conversation."""
    print(f"\n{'='*60}")
    print("TEST 4: Casual Chat")
    print(f"{'='*60}\n")

    print("User Message: 今天天气真好啊")
    print("\nCreating and executing crew...\n")

    crew = create_mealbuddy_crew(
        chat_id=chat_id,
        user_id="user_001",
        username="张三",
        user_message="今天天气真好啊"
    )

    result = crew.kickoff()

    print(f"\n{'='*60}")
    print("RESPONSE:")
    print(f"{'='*60}")
    print(result.raw)
    print(f"{'='*60}\n")

    return result


def main():
    """Run all crew tests."""
    print("\n" + "="*60)
    print("MealBuddy CrewAI Integration Test Suite")
    print("="*60)

    # Use a test chat ID
    test_chat_id = "test_crew_123456"

    # Setup test data
    setup_test_data(test_chat_id)

    # Run tests
    try:
        test_profile_query(test_chat_id)

        test_meal_planning(test_chat_id)

        test_cooking_instruction(test_chat_id)

        test_casual_chat(test_chat_id)

        print("\n" + "="*60)
        print("✅ All tests completed successfully!")
        print("="*60 + "\n")

    except Exception as e:
        print(f"\n❌ Test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
