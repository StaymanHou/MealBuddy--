"""
Pytest configuration and shared fixtures.

This file is automatically loaded by pytest and provides:
1. Python path setup for importing meal_buddy modules
2. Shared fixtures for testing
3. Helper functions for unittest.TestCase setUp methods

IMPORTANT: This file is only loaded by pytest, NOT by unittest.TestLoader.
Test runner scripts (run_tests.py) that use unittest still need sys.path.insert.

When running tests via pytest, this eliminates the need for sys.path.insert()
boilerplate in individual test files.

Usage:
    # Via pytest (loads conftest.py automatically)
    pytest meal_buddy/tests/

    # Via unittest (uses sys.path in run_tests.py)
    python meal_buddy/tests/run_tests.py
"""
import sys
import os
import pytest
from unittest.mock import Mock, MagicMock, patch
from typing import Dict, Any

# Add src directory to Python path for meal_buddy imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))


# =============================================================================
# Common Test Data
# =============================================================================

SAMPLE_CHAT_ID = "test_chat_123"
SAMPLE_USER_ID = "user_001"
SAMPLE_USERNAME = "test_user"

SAMPLE_FAMILY_PROFILE = {
    "chat_id": SAMPLE_CHAT_ID,
    "chat_type": "group",
    "chat_title": "Test Family",
    "family_members": {
        SAMPLE_USER_ID: {
            "username": SAMPLE_USERNAME,
            "first_name": "Test User",
            "personal_preferences": {
                "allergies": ["peanuts"],
                "dislikes": []
            }
        }
    },
    "shared_dietary_habits": {
        "meals_per_day": 3,
        "cooking_frequency": "daily",
        "cuisine_preferences": ["Chinese", "Italian"]
    }
}

SAMPLE_MEAL_PLAN = {
    "current_week": {
        "week_start": "2025-11-18",
        "week_end": "2025-11-24",
        "daily_plans": {
            "Monday": {
                "lunch": {
                    "dish": "Tomato Egg Stir-Fry",
                    "ingredients": ["tomatoes", "eggs", "oil"]
                }
            }
        }
    },
    "history": []
}


# =============================================================================
# Pytest Fixtures (for pytest-based tests)
# =============================================================================

@pytest.fixture
def sample_chat_id():
    """Standard test chat ID."""
    return SAMPLE_CHAT_ID


@pytest.fixture
def sample_user_id():
    """Standard test user ID."""
    return SAMPLE_USER_ID


@pytest.fixture
def sample_family_profile():
    """Sample family profile data."""
    return SAMPLE_FAMILY_PROFILE.copy()


@pytest.fixture
def sample_meal_plan():
    """Sample meal plan data."""
    return SAMPLE_MEAL_PLAN.copy()


@pytest.fixture
def mock_google_drive():
    """Mock Google Drive service dependencies."""
    with patch('meal_buddy.storage.google_drive_service.Credentials') as mock_creds, \
         patch('meal_buddy.storage.google_drive_service.build') as mock_build:

        mock_creds.from_authorized_user_file.return_value = MagicMock()
        mock_service = MagicMock()
        mock_build.return_value = mock_service

        yield {
            'credentials': mock_creds,
            'service': mock_service,
            'build': mock_build
        }


# =============================================================================
# Helper Functions (for unittest.TestCase setUp methods)
# =============================================================================

def create_mock_chat_data_manager(chat_id: str = SAMPLE_CHAT_ID) -> Mock:
    """
    Create a mock ChatDataManager for testing.

    This helper is useful in unittest setUp methods where pytest fixtures
    aren't available.

    Args:
        chat_id: Chat ID for the mock manager

    Returns:
        Mock ChatDataManager with common methods stubbed

    Example:
        def setUp(self):
            self.manager = create_mock_chat_data_manager()
            self.manager.load_profile.return_value = {...}
    """
    mock_manager = Mock()
    mock_manager.chat_id = chat_id
    mock_manager.folder_path = f"mealbuddy_data/chat_{chat_id}"

    # Set default return values for common methods
    mock_manager.load_profile.return_value = SAMPLE_FAMILY_PROFILE.copy()
    mock_manager.load_meal_plans.return_value = SAMPLE_MEAL_PLAN.copy()
    mock_manager.load_conversation_history.return_value = {"interactions": [], "metadata": {}}
    mock_manager.load_cooking_feedback.return_value = {"recipes_completed": [], "optimization_notes": []}

    # Set default success returns for write operations
    mock_manager.save_profile.return_value = True
    mock_manager.save_meal_plans.return_value = True
    mock_manager.save_cooking_feedback.return_value = True
    mock_manager.append_conversation.return_value = True

    return mock_manager


def get_sample_data(data_type: str) -> Dict[str, Any]:
    """
    Get sample test data by type.

    Args:
        data_type: One of 'profile', 'meal_plan', 'conversation', 'feedback'

    Returns:
        Copy of the requested sample data

    Example:
        profile = get_sample_data('profile')
    """
    data_map = {
        'profile': SAMPLE_FAMILY_PROFILE,
        'meal_plan': SAMPLE_MEAL_PLAN,
        'conversation': {"interactions": [], "metadata": {"total_messages": 0}},
        'feedback': {"recipes_completed": [], "optimization_notes": [], "stats": {}}
    }

    return data_map.get(data_type, {}).copy()
