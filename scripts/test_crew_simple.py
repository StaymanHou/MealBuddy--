#!/usr/bin/env python3
"""
Simple test script to verify MealBuddy crew tool usage.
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

    # Update profile with preferences
    profile = manager.load_profile()
    profile["family_members"]["user_001"]["personal_preferences"] = {
        "allergies": ["花生"],
        "dislikes": ["香菜"]
    }
    profile["shared_dietary_habits"] = {
        "meals_per_day": 3,
        "cooking_frequency": "每天自己做"
    }
    manager.save_profile(profile)

    print("✅ Test data setup complete")
    print()


def main():
    """Run simple profile query test."""
    test_chat_id = "test_simple_crew"

    setup_test_data(test_chat_id)

    print(f"\n{'='*60}")
    print("TEST: Simple Profile Query")
    print(f"{'='*60}\n")

    print("User Message: 我们家有什么饮食偏好？")
    print("\nCreating and executing crew...\n")

    crew = create_mealbuddy_crew(
        chat_id=test_chat_id,
        user_id="user_001",
        username="张三",
        user_message="我们家有什么饮食偏好？查一下我们的家庭档案吧。"
    )

    result = crew.kickoff()

    print(f"\n{'='*60}")
    print("RESPONSE:")
    print(f"{'='*60}")
    print(result.raw)
    print(f"{'='*60}\n")

    print("✅ Test completed")


if __name__ == "__main__":
    main()
