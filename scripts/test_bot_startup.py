#!/usr/bin/env python
"""
Test script to verify the Telegram bot can start up successfully.
This doesn't actually run the bot, just validates configuration.
"""
import sys
import os

# Add meal_buddy to path
sys.path.insert(0, 'meal_buddy/src')

def test_bot_startup():
    """Test that all bot components can be imported and configured"""

    print("=" * 60)
    print("饭小宝 (MealBuddy) Telegram Bot Startup Test")
    print("=" * 60)
    print()

    # Test 1: Check environment variables
    print("✓ Test 1: Environment Variables")
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        print("  ❌ TELEGRAM_BOT_TOKEN not found")
        return False
    print(f"  ✅ TELEGRAM_BOT_TOKEN: {token[:10]}...")

    openai_key = os.getenv("OPENAI_API_KEY")
    if not openai_key:
        print("  ❌ OPENAI_API_KEY not found")
        return False
    print(f"  ✅ OPENAI_API_KEY: {openai_key[:10]}...")
    print()

    # Test 2: Check Google Drive credentials
    print("✓ Test 2: Google Drive Credentials")
    if not os.path.exists("credentials/token.json"):
        print("  ❌ credentials/token.json not found")
        return False
    print("  ✅ credentials/token.json exists")
    print()

    # Test 3: Import bot modules
    print("✓ Test 3: Import Bot Modules")
    try:
        from meal_buddy.telegram_bot import start_command, help_command, handle_message
        print("  ✅ telegram_bot handlers imported")
    except Exception as e:
        print(f"  ❌ Failed to import telegram_bot: {e}")
        return False

    try:
        from meal_buddy.crew_factory import create_mealbuddy_crew
        print("  ✅ crew_factory imported")
    except Exception as e:
        print(f"  ❌ Failed to import crew_factory: {e}")
        return False

    try:
        from meal_buddy.storage.chat_data_manager import ChatDataManager
        print("  ✅ ChatDataManager imported")
    except Exception as e:
        print(f"  ❌ Failed to import ChatDataManager: {e}")
        return False
    print()

    # Test 4: Test ChatDataManager initialization
    print("✓ Test 4: ChatDataManager Initialization")
    try:
        manager = ChatDataManager("test_startup")
        print("  ✅ ChatDataManager initialized successfully")
    except Exception as e:
        print(f"  ❌ Failed to initialize ChatDataManager: {e}")
        return False
    print()

    # Test 5: Test Crew Factory
    print("✓ Test 5: Crew Factory")
    try:
        crew = create_mealbuddy_crew(
            chat_id="test_startup",
            user_id="user_test",
            username="@test",
            user_message="Hello"
        )
        print("  ✅ Crew created successfully")
    except Exception as e:
        print(f"  ❌ Failed to create crew: {e}")
        return False
    print()

    print("=" * 60)
    print("✅ All startup tests passed!")
    print("=" * 60)
    print()
    print("To run the bot:")
    print("  docker-compose exec crewai-app python -m meal_buddy.src.meal_buddy.telegram_bot")
    print()
    return True

if __name__ == "__main__":
    success = test_bot_startup()
    sys.exit(0 if success else 1)
