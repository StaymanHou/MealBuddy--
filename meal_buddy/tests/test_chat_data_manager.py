"""
Unit tests for ChatDataManager.
"""

import pytest
import os
from unittest.mock import Mock, patch
from datetime import datetime
from meal_buddy.storage.chat_data_manager import ChatDataManager


@pytest.fixture
def chat_manager():
    """Set up test fixtures."""
    # Mock the environment variable to use default value
    with patch.dict(os.environ, {'GOOGLE_DRIVE_FOLDER_NAME': 'mealbuddy_data'}, clear=False):
        with patch('meal_buddy.storage.chat_data_manager.GoogleDriveService'):
            manager = ChatDataManager('test_chat_123')
            manager.drive = Mock()
            yield manager


def test_initialization(chat_manager):
    """Test manager initialization."""
    assert chat_manager.chat_id == 'test_chat_123'
    assert chat_manager.folder_path == 'mealbuddy_data/chat_test_chat_123'


def test_initialize_chat_new(chat_manager):
    """Test initializing a new chat."""
    # Mock load_profile to return empty profile
    chat_manager.drive.load_json.return_value = {
        "chat_id": "",
        "family_members": {}
    }
    chat_manager.drive.save_json.return_value = True

    result = chat_manager.initialize_chat(
        chat_type='group',
        chat_title='Test Family',
        first_user_id='user_123',
        first_username='test_user',
        first_name='Test'
    )

    assert result is True
    chat_manager.drive.save_json.assert_called_once()


def test_initialize_chat_existing(chat_manager):
    """Test initializing an already initialized chat."""
    # Mock load_profile to return existing profile
    chat_manager.drive.load_json.return_value = {
        "chat_id": "test_chat_123",
        "family_members": {}
    }

    result = chat_manager.initialize_chat(
        chat_type='group',
        chat_title='Test Family'
    )

    assert result is True
    # save_json should not be called for existing chat
    chat_manager.drive.save_json.assert_not_called()


def test_add_family_member_new(chat_manager):
    """Test adding a new family member."""
    chat_manager.drive.load_json.return_value = {
        "chat_id": "test_chat_123",
        "family_members": {}
    }
    chat_manager.drive.save_json.return_value = True

    result = chat_manager.add_family_member('user_456', 'new_user', 'New User')

    assert result is True
    chat_manager.drive.save_json.assert_called_once()


def test_add_family_member_existing(chat_manager):
    """Test adding an existing family member."""
    chat_manager.drive.load_json.return_value = {
        "chat_id": "test_chat_123",
        "family_members": {
            "user_456": {
                "username": "existing_user",
                "first_name": "Existing"
            }
        }
    }

    result = chat_manager.add_family_member('user_456', 'existing_user', 'Existing')

    assert result is True
    # Should not save since user already exists
    chat_manager.drive.save_json.assert_not_called()


def test_load_profile(chat_manager):
    """Test loading profile."""
    mock_profile = {"chat_id": "test_chat_123", "family_members": {}}
    chat_manager.drive.load_json.return_value = mock_profile

    profile = chat_manager.load_profile()

    assert profile == mock_profile
    chat_manager.drive.load_json.assert_called_once_with(
        'mealbuddy_data/chat_test_chat_123/family_profile.json'
    )


def test_save_profile(chat_manager):
    """Test saving profile."""
    test_data = {"chat_id": "test_chat_123", "family_members": {}}
    chat_manager.drive.save_json.return_value = True

    result = chat_manager.save_profile(test_data)

    assert result is True
    # Verify last_updated was added
    saved_data = chat_manager.drive.save_json.call_args[0][1]
    assert 'last_updated' in saved_data


def test_update_profile_field(chat_manager):
    """Test updating a specific profile field."""
    chat_manager.drive.load_json.return_value = {
        "chat_id": "test_chat_123",
        "shared_dietary_habits": {
            "meals_per_day": 2
        }
    }
    chat_manager.drive.save_json.return_value = True

    result = chat_manager.update_profile_field('shared_dietary_habits.meals_per_day', 3)

    assert result is True


def test_load_meal_plans(chat_manager):
    """Test loading meal plans."""
    mock_plans = {"current_week": {}, "history": []}
    chat_manager.drive.load_json.return_value = mock_plans

    plans = chat_manager.load_meal_plans()

    assert plans == mock_plans


def test_save_current_meal_plan_new(chat_manager):
    """Test saving a new current meal plan."""
    chat_manager.drive.load_json.return_value = {
        "current_week": {},
        "history": []
    }
    chat_manager.drive.save_json.return_value = True

    daily_plans = {
        "Monday": {"lunch": {"dish": "Test Dish"}}
    }
    shopping_list = {"items": [{"name": "Test Ingredient"}]}

    result = chat_manager.save_current_meal_plan(
        week_start='2025-11-04',
        week_end='2025-11-10',
        daily_plans=daily_plans,
        shopping_list=shopping_list
    )

    assert result is True


def test_save_current_meal_plan_with_existing(chat_manager):
    """Test saving a new plan when one exists (should move to history)."""
    existing_plan = {
        "week_start": "2025-10-28",
        "daily_plans": {}
    }
    chat_manager.drive.load_json.return_value = {
        "current_week": existing_plan,
        "history": []
    }
    chat_manager.drive.save_json.return_value = True

    daily_plans = {"Monday": {}}
    shopping_list = {"items": []}

    result = chat_manager.save_current_meal_plan(
        week_start='2025-11-04',
        week_end='2025-11-10',
        daily_plans=daily_plans,
        shopping_list=shopping_list
    )

    assert result is True
    # Verify existing plan was moved to history
    saved_data = chat_manager.drive.save_json.call_args[0][1]
    assert existing_plan in saved_data['history']


def test_append_conversation(chat_manager):
    """Test appending a conversation."""
    chat_manager.drive.load_json.return_value = {
        "interactions": [],
        "metadata": {}
    }
    chat_manager.drive.save_json.return_value = True

    result = chat_manager.append_conversation(
        user_id='user_123',
        username='test_user',
        message='Test message',
        response='Test response',
        intent='test_intent',
        tools_used=['tool1', 'tool2']
    )

    assert result is True
    # Verify conversation was appended
    saved_data = chat_manager.drive.save_json.call_args[0][1]
    assert len(saved_data['interactions']) == 1
    assert saved_data['interactions'][0]['message'] == 'Test message'


def test_save_cooking_feedback(chat_manager):
    """Test saving cooking feedback."""
    chat_manager.drive.load_json.return_value = {
        "recipes_completed": [],
        "optimization_notes": [],
        "stats": {}
    }
    chat_manager.drive.save_json.return_value = True

    result = chat_manager.save_cooking_feedback(
        user_id='user_123',
        user_name='Test User',
        dish='Test Dish',
        feedback='It was great!',
        rating=5
    )

    assert result is True
    # Verify feedback was saved
    saved_data = chat_manager.drive.save_json.call_args[0][1]
    assert len(saved_data['recipes_completed']) == 1
    assert saved_data['recipes_completed'][0]['dish'] == 'Test Dish'


def test_add_optimization_note(chat_manager):
    """Test adding an optimization note."""
    chat_manager.drive.load_json.return_value = {
        "recipes_completed": [],
        "optimization_notes": [],
        "stats": {}
    }
    chat_manager.drive.save_json.return_value = True

    result = chat_manager.add_optimization_note(
        dish='Test Dish',
        note='Remember to reduce salt',
        category='seasoning'
    )

    assert result is True


def test_get_dish_history(chat_manager):
    """Test getting dish history."""
    chat_manager.drive.load_json.return_value = {
        "recipes_completed": [
            {"dish": "Test Dish", "feedback": "Good"},
            {"dish": "Other Dish", "feedback": "OK"},
            {"dish": "Test Dish", "feedback": "Great"}
        ]
    }

    history = chat_manager.get_dish_history('Test Dish')

    assert len(history) == 2
    assert history[0]['dish'] == 'Test Dish'


def test_get_optimization_notes_for_dish(chat_manager):
    """Test getting optimization notes for a dish."""
    chat_manager.drive.load_json.return_value = {
        "optimization_notes": [
            {"dish": "Test Dish", "note": "Note 1"},
            {"dish": "Other Dish", "note": "Note 2"},
            {"dish": "Test Dish", "note": "Note 3"}
        ]
    }

    notes = chat_manager.get_optimization_notes_for_dish('Test Dish')

    assert len(notes) == 2
    assert notes[0]['note'] == 'Note 1'


def test_calculate_most_cooked(chat_manager):
    """Test calculating most cooked dishes."""
    recipes = [
        {"dish": "Dish A"},
        {"dish": "Dish B"},
        {"dish": "Dish A"},
        {"dish": "Dish C"},
        {"dish": "Dish A"},
        {"dish": "Dish B"}
    ]

    result = chat_manager._calculate_most_cooked(recipes, top_n=2)

    assert len(result) == 2
    assert result[0]['dish'] == 'Dish A'
    assert result[0]['count'] == 3
    assert result[1]['dish'] == 'Dish B'
    assert result[1]['count'] == 2


def test_get_chat_summary(chat_manager):
    """Test getting chat summary."""
    chat_manager.drive.load_json.side_effect = [
        {  # Profile
            "chat_id": "test_chat_123",
            "chat_type": "group",
            "created_at": "2025-11-01T10:00:00",
            "family_members": {"user1": {}, "user2": {}}
        },
        {  # Meal plans
            "current_week": {"week_start": "2025-11-04"},
            "history": [{}]
        },
        {  # Conversation history
            "metadata": {"total_messages": 50}
        },
        {  # Cooking feedback
            "stats": {
                "total_dishes_cooked": 10,
                "average_rating": 4.5
            }
        }
    ]

    summary = chat_manager.get_chat_summary()

    assert summary['chat_id'] == 'test_chat_123'
    assert summary['family_members_count'] == 2
    assert summary['total_conversations'] == 50
    assert summary['has_current_meal_plan'] is True
    assert summary['total_dishes_cooked'] == 10
