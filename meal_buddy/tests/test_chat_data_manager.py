"""
Unit tests for ChatDataManager.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import unittest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
from meal_buddy.storage.chat_data_manager import ChatDataManager


class TestChatDataManager(unittest.TestCase):
    """Test cases for ChatDataManager class."""

    def setUp(self):
        """Set up test fixtures."""
        # Mock the environment variable to use default value
        with patch.dict(os.environ, {'GOOGLE_DRIVE_FOLDER_NAME': 'mealbuddy_data'}, clear=False):
            with patch('meal_buddy.storage.chat_data_manager.GoogleDriveService'):
                self.manager = ChatDataManager('test_chat_123')
                self.manager.drive = Mock()

    def test_initialization(self):
        """Test manager initialization."""
        self.assertEqual(self.manager.chat_id, 'test_chat_123')
        self.assertEqual(self.manager.folder_path, 'mealbuddy_data/chat_test_chat_123')

    def test_initialize_chat_new(self):
        """Test initializing a new chat."""
        # Mock load_profile to return empty profile
        self.manager.drive.load_json.return_value = {
            "chat_id": "",
            "family_members": {}
        }
        self.manager.drive.save_json.return_value = True

        result = self.manager.initialize_chat(
            chat_type='group',
            chat_title='Test Family',
            first_user_id='user_123',
            first_username='test_user',
            first_name='Test'
        )

        self.assertTrue(result)
        self.manager.drive.save_json.assert_called_once()

    def test_initialize_chat_existing(self):
        """Test initializing an already initialized chat."""
        # Mock load_profile to return existing profile
        self.manager.drive.load_json.return_value = {
            "chat_id": "test_chat_123",
            "family_members": {}
        }

        result = self.manager.initialize_chat(
            chat_type='group',
            chat_title='Test Family'
        )

        self.assertTrue(result)
        # save_json should not be called for existing chat
        self.manager.drive.save_json.assert_not_called()

    def test_add_family_member_new(self):
        """Test adding a new family member."""
        self.manager.drive.load_json.return_value = {
            "chat_id": "test_chat_123",
            "family_members": {}
        }
        self.manager.drive.save_json.return_value = True

        result = self.manager.add_family_member('user_456', 'new_user', 'New User')

        self.assertTrue(result)
        self.manager.drive.save_json.assert_called_once()

    def test_add_family_member_existing(self):
        """Test adding an existing family member."""
        self.manager.drive.load_json.return_value = {
            "chat_id": "test_chat_123",
            "family_members": {
                "user_456": {
                    "username": "existing_user",
                    "first_name": "Existing"
                }
            }
        }

        result = self.manager.add_family_member('user_456', 'existing_user', 'Existing')

        self.assertTrue(result)
        # Should not save since user already exists
        self.manager.drive.save_json.assert_not_called()

    def test_load_profile(self):
        """Test loading profile."""
        mock_profile = {"chat_id": "test_chat_123", "family_members": {}}
        self.manager.drive.load_json.return_value = mock_profile

        profile = self.manager.load_profile()

        self.assertEqual(profile, mock_profile)
        self.manager.drive.load_json.assert_called_once_with(
            'mealbuddy_data/chat_test_chat_123/family_profile.json'
        )

    def test_save_profile(self):
        """Test saving profile."""
        test_data = {"chat_id": "test_chat_123", "family_members": {}}
        self.manager.drive.save_json.return_value = True

        result = self.manager.save_profile(test_data)

        self.assertTrue(result)
        # Verify last_updated was added
        saved_data = self.manager.drive.save_json.call_args[0][1]
        self.assertIn('last_updated', saved_data)

    def test_update_profile_field(self):
        """Test updating a specific profile field."""
        self.manager.drive.load_json.return_value = {
            "chat_id": "test_chat_123",
            "shared_dietary_habits": {
                "meals_per_day": 2
            }
        }
        self.manager.drive.save_json.return_value = True

        result = self.manager.update_profile_field('shared_dietary_habits.meals_per_day', 3)

        self.assertTrue(result)

    def test_load_meal_plans(self):
        """Test loading meal plans."""
        mock_plans = {"current_week": {}, "history": []}
        self.manager.drive.load_json.return_value = mock_plans

        plans = self.manager.load_meal_plans()

        self.assertEqual(plans, mock_plans)

    def test_save_current_meal_plan_new(self):
        """Test saving a new current meal plan."""
        self.manager.drive.load_json.return_value = {
            "current_week": {},
            "history": []
        }
        self.manager.drive.save_json.return_value = True

        daily_plans = {
            "Monday": {"lunch": {"dish": "Test Dish"}}
        }
        shopping_list = {"items": [{"name": "Test Ingredient"}]}

        result = self.manager.save_current_meal_plan(
            week_start='2025-11-04',
            week_end='2025-11-10',
            daily_plans=daily_plans,
            shopping_list=shopping_list
        )

        self.assertTrue(result)

    def test_save_current_meal_plan_with_existing(self):
        """Test saving a new plan when one exists (should move to history)."""
        existing_plan = {
            "week_start": "2025-10-28",
            "daily_plans": {}
        }
        self.manager.drive.load_json.return_value = {
            "current_week": existing_plan,
            "history": []
        }
        self.manager.drive.save_json.return_value = True

        daily_plans = {"Monday": {}}
        shopping_list = {"items": []}

        result = self.manager.save_current_meal_plan(
            week_start='2025-11-04',
            week_end='2025-11-10',
            daily_plans=daily_plans,
            shopping_list=shopping_list
        )

        self.assertTrue(result)
        # Verify existing plan was moved to history
        saved_data = self.manager.drive.save_json.call_args[0][1]
        self.assertIn(existing_plan, saved_data['history'])

    def test_append_conversation(self):
        """Test appending a conversation."""
        self.manager.drive.load_json.return_value = {
            "interactions": [],
            "metadata": {}
        }
        self.manager.drive.save_json.return_value = True

        result = self.manager.append_conversation(
            user_id='user_123',
            username='test_user',
            message='Test message',
            response='Test response',
            intent='test_intent',
            tools_used=['tool1', 'tool2']
        )

        self.assertTrue(result)
        # Verify conversation was appended
        saved_data = self.manager.drive.save_json.call_args[0][1]
        self.assertEqual(len(saved_data['interactions']), 1)
        self.assertEqual(saved_data['interactions'][0]['message'], 'Test message')

    def test_save_cooking_feedback(self):
        """Test saving cooking feedback."""
        self.manager.drive.load_json.return_value = {
            "recipes_completed": [],
            "optimization_notes": [],
            "stats": {}
        }
        self.manager.drive.save_json.return_value = True

        result = self.manager.save_cooking_feedback(
            user_id='user_123',
            user_name='Test User',
            dish='Test Dish',
            feedback='It was great!',
            rating=5
        )

        self.assertTrue(result)
        # Verify feedback was saved
        saved_data = self.manager.drive.save_json.call_args[0][1]
        self.assertEqual(len(saved_data['recipes_completed']), 1)
        self.assertEqual(saved_data['recipes_completed'][0]['dish'], 'Test Dish')

    def test_add_optimization_note(self):
        """Test adding an optimization note."""
        self.manager.drive.load_json.return_value = {
            "recipes_completed": [],
            "optimization_notes": [],
            "stats": {}
        }
        self.manager.drive.save_json.return_value = True

        result = self.manager.add_optimization_note(
            dish='Test Dish',
            note='Remember to reduce salt',
            category='seasoning'
        )

        self.assertTrue(result)

    def test_get_dish_history(self):
        """Test getting dish history."""
        self.manager.drive.load_json.return_value = {
            "recipes_completed": [
                {"dish": "Test Dish", "feedback": "Good"},
                {"dish": "Other Dish", "feedback": "OK"},
                {"dish": "Test Dish", "feedback": "Great"}
            ]
        }

        history = self.manager.get_dish_history('Test Dish')

        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]['dish'], 'Test Dish')

    def test_get_optimization_notes_for_dish(self):
        """Test getting optimization notes for a dish."""
        self.manager.drive.load_json.return_value = {
            "optimization_notes": [
                {"dish": "Test Dish", "note": "Note 1"},
                {"dish": "Other Dish", "note": "Note 2"},
                {"dish": "Test Dish", "note": "Note 3"}
            ]
        }

        notes = self.manager.get_optimization_notes_for_dish('Test Dish')

        self.assertEqual(len(notes), 2)
        self.assertEqual(notes[0]['note'], 'Note 1')

    def test_calculate_most_cooked(self):
        """Test calculating most cooked dishes."""
        recipes = [
            {"dish": "Dish A"},
            {"dish": "Dish B"},
            {"dish": "Dish A"},
            {"dish": "Dish C"},
            {"dish": "Dish A"},
            {"dish": "Dish B"}
        ]

        result = self.manager._calculate_most_cooked(recipes, top_n=2)

        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]['dish'], 'Dish A')
        self.assertEqual(result[0]['count'], 3)
        self.assertEqual(result[1]['dish'], 'Dish B')
        self.assertEqual(result[1]['count'], 2)

    def test_get_chat_summary(self):
        """Test getting chat summary."""
        self.manager.drive.load_json.side_effect = [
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

        summary = self.manager.get_chat_summary()

        self.assertEqual(summary['chat_id'], 'test_chat_123')
        self.assertEqual(summary['family_members_count'], 2)
        self.assertEqual(summary['total_conversations'], 50)
        self.assertTrue(summary['has_current_meal_plan'])
        self.assertEqual(summary['total_dishes_cooked'], 10)


if __name__ == '__main__':
    unittest.main()
