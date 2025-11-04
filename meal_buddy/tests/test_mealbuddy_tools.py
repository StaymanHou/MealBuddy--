"""
Unit tests for MealBuddy Tools.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import unittest
from unittest.mock import Mock, patch
import json
from meal_buddy.tools.mealbuddy_tools import (
    get_family_profile,
    update_family_profile,
    get_meal_plan,
    create_weekly_meal_plan,
    get_cooking_instructions,
    save_feedback
)


class TestMealBuddyTools(unittest.TestCase):
    """Test cases for MealBuddy CrewAI tools."""

    @patch('meal_buddy.tools.mealbuddy_tools.ChatDataManager')
    def test_get_family_profile_success(self, mock_manager_class):
        """Test getting family profile successfully."""
        mock_manager = Mock()
        mock_manager.load_profile.return_value = {
            "chat_id": "test_123",
            "family_members": {
                "user_1": {
                    "username": "test_user",
                    "personal_preferences": {
                        "allergies": ["peanuts"]
                    }
                }
            }
        }
        mock_manager_class.return_value = mock_manager

        result = get_family_profile.run(chat_id="test_123")

        # Should return JSON string
        self.assertIsInstance(result, str)
        data = json.loads(result)
        self.assertEqual(data['chat_id'], 'test_123')
        self.assertIn('user_1', data['family_members'])

    @patch('meal_buddy.tools.mealbuddy_tools.ChatDataManager')
    def test_get_family_profile_error(self, mock_manager_class):
        """Test getting family profile with error."""
        mock_manager = Mock()
        mock_manager.load_profile.side_effect = Exception("Drive error")
        mock_manager_class.return_value = mock_manager

        result = get_family_profile.run(chat_id="test_123")

        # Should return error JSON
        self.assertIsInstance(result, str)
        data = json.loads(result)
        self.assertIn('error', data)

    @patch('meal_buddy.tools.mealbuddy_tools.ChatDataManager')
    def test_update_family_profile_success(self, mock_manager_class):
        """Test updating family profile successfully."""
        mock_manager = Mock()
        mock_manager.load_profile.return_value = {
            "chat_id": "test_123",
            "family_members": {}
        }
        mock_manager.save_profile.return_value = True
        mock_manager_class.return_value = mock_manager

        updates = json.dumps({
            "shared_dietary_habits": {
                "meals_per_day": 3
            }
        })

        result = update_family_profile.run(chat_id="test_123", updates=updates)

        # Should return success message
        self.assertIn('✅', result)
        self.assertIn('成功', result)

    @patch('meal_buddy.tools.mealbuddy_tools.ChatDataManager')
    def test_update_family_profile_invalid_json(self, mock_manager_class):
        """Test updating with invalid JSON."""
        mock_manager = Mock()
        mock_manager_class.return_value = mock_manager

        result = update_family_profile.run(
            chat_id="test_123",
            updates="not valid json"
        )

        # Should return error message
        self.assertIn('❌', result)
        self.assertIn('Invalid JSON', result)

    @patch('meal_buddy.tools.mealbuddy_tools.ChatDataManager')
    def test_get_meal_plan_current_week(self, mock_manager_class):
        """Test getting current week's meal plan."""
        mock_manager = Mock()
        mock_manager.load_meal_plans.return_value = {
            "current_week": {
                "week_start": "2025-11-04",
                "daily_plans": {
                    "Monday": {"lunch": {"dish": "Test Dish"}}
                }
            }
        }
        mock_manager_class.return_value = mock_manager

        result = get_meal_plan.run(chat_id="test_123")

        # Should return meal plan JSON
        self.assertIsInstance(result, str)
        data = json.loads(result)
        self.assertEqual(data['week_start'], '2025-11-04')

    @patch('meal_buddy.tools.mealbuddy_tools.ChatDataManager')
    def test_get_meal_plan_no_plan(self, mock_manager_class):
        """Test getting meal plan when none exists."""
        mock_manager = Mock()
        mock_manager.load_meal_plans.return_value = {
            "current_week": None
        }
        mock_manager_class.return_value = mock_manager

        result = get_meal_plan.run(chat_id="test_123")

        # Should return message about no plan
        self.assertIsInstance(result, str)
        data = json.loads(result)
        self.assertIn('message', data)

    @patch('meal_buddy.tools.mealbuddy_tools.ChatDataManager')
    def test_get_meal_plan_specific_week(self, mock_manager_class):
        """Test getting a specific week's meal plan."""
        mock_manager = Mock()
        mock_manager.load_meal_plans.return_value = {
            "current_week": {
                "week_start": "2025-11-04",
                "daily_plans": {}
            },
            "history": [
                {
                    "week_start": "2025-10-28",
                    "daily_plans": {}
                }
            ]
        }
        mock_manager_class.return_value = mock_manager

        result = get_meal_plan.run(chat_id="test_123", week_start="2025-10-28")

        # Should return the specific week's plan
        self.assertIsInstance(result, str)
        data = json.loads(result)
        self.assertEqual(data['week_start'], '2025-10-28')

    @patch('meal_buddy.tools.mealbuddy_tools.ChatDataManager')
    def test_create_weekly_meal_plan_success(self, mock_manager_class):
        """Test creating a weekly meal plan successfully."""
        mock_manager = Mock()
        mock_manager.save_current_meal_plan.return_value = True
        mock_manager_class.return_value = mock_manager

        daily_plans = json.dumps({
            "Monday": {"lunch": {"dish": "Test Dish"}},
            "Tuesday": {"lunch": {"dish": "Another Dish"}}
        })
        shopping_list = json.dumps({
            "items": [
                {"name": "Ingredient 1", "quantity": "100g"}
            ]
        })

        result = create_weekly_meal_plan.run(
            chat_id="test_123",
            week_start="2025-11-04",
            daily_plans=daily_plans,
            shopping_list=shopping_list
        )

        # Should return success message
        self.assertIn('✅', result)
        self.assertIn('2025-11-04', result)

    @patch('meal_buddy.tools.mealbuddy_tools.ChatDataManager')
    def test_create_weekly_meal_plan_invalid_json(self, mock_manager_class):
        """Test creating meal plan with invalid JSON."""
        mock_manager = Mock()
        mock_manager_class.return_value = mock_manager

        result = create_weekly_meal_plan.run(
            chat_id="test_123",
            week_start="2025-11-04",
            daily_plans="invalid json",
            shopping_list="{}"
        )

        # Should return error message
        self.assertIn('❌', result)
        self.assertIn('Invalid JSON', result)

    @patch('meal_buddy.tools.mealbuddy_tools.ChatDataManager')
    def test_get_cooking_instructions_with_history(self, mock_manager_class):
        """Test getting cooking instructions with family history."""
        mock_manager = Mock()
        mock_manager.get_dish_history.return_value = [
            {
                "date": "2025-10-20",
                "cooked_by_name": "Test User",
                "feedback": "Too salty",
                "rating": 3
            }
        ]
        mock_manager.get_optimization_notes_for_dish.return_value = [
            {
                "note": "Remember to use less salt",
                "category": "seasoning"
            }
        ]
        mock_manager_class.return_value = mock_manager

        result = get_cooking_instructions.run(
            chat_id="test_123",
            dish_name="Test Dish",
            date="2025-11-04"
        )

        # Should return JSON with history
        self.assertIsInstance(result, str)
        data = json.loads(result)
        self.assertEqual(data['dish'], 'Test Dish')
        self.assertEqual(len(data['family_history']), 1)
        self.assertEqual(len(data['optimization_notes']), 1)

    @patch('meal_buddy.tools.mealbuddy_tools.ChatDataManager')
    def test_get_cooking_instructions_no_history(self, mock_manager_class):
        """Test getting cooking instructions with no history."""
        mock_manager = Mock()
        mock_manager.get_dish_history.return_value = []
        mock_manager.get_optimization_notes_for_dish.return_value = []
        mock_manager_class.return_value = mock_manager

        result = get_cooking_instructions.run(
            chat_id="test_123",
            dish_name="New Dish"
        )

        # Should return JSON with empty history
        self.assertIsInstance(result, str)
        data = json.loads(result)
        self.assertEqual(data['dish'], 'New Dish')
        self.assertEqual(len(data['family_history']), 0)
        self.assertEqual(len(data['optimization_notes']), 0)

    @patch('meal_buddy.tools.mealbuddy_tools.ChatDataManager')
    def test_save_feedback_success(self, mock_manager_class):
        """Test saving feedback successfully."""
        mock_manager = Mock()
        mock_manager.save_cooking_feedback.return_value = True
        mock_manager.add_optimization_note.return_value = True
        mock_manager_class.return_value = mock_manager

        result = save_feedback.run(
            chat_id="test_123",
            user_id="user_1",
            user_name="Test User",
            dish="Test Dish",
            feedback="It was great!",
            rating=5
        )

        # Should return success message
        self.assertIn('✅', result)
        self.assertIn('已记录', result)

    @patch('meal_buddy.tools.mealbuddy_tools.ChatDataManager')
    def test_save_feedback_with_pattern_detection(self, mock_manager_class):
        """Test saving feedback with automatic pattern detection."""
        mock_manager = Mock()
        mock_manager.save_cooking_feedback.return_value = True
        mock_manager.add_optimization_note.return_value = True
        mock_manager_class.return_value = mock_manager

        result = save_feedback.run(
            chat_id="test_123",
            user_id="user_1",
            user_name="Test User",
            dish="Test Dish",
            feedback="今天做得有点咸了",  # Contains "咸" (too salty)
            rating=3
        )

        # Should create optimization note
        self.assertIn('✅', result)
        # Verify add_optimization_note was called
        mock_manager.add_optimization_note.assert_called()

    @patch('meal_buddy.tools.mealbuddy_tools.ChatDataManager')
    def test_save_feedback_invalid_rating(self, mock_manager_class):
        """Test saving feedback with invalid rating (should normalize)."""
        mock_manager = Mock()
        mock_manager.save_cooking_feedback.return_value = True
        mock_manager_class.return_value = mock_manager

        result = save_feedback.run(
            chat_id="test_123",
            user_id="user_1",
            user_name="Test User",
            dish="Test Dish",
            feedback="Test feedback",
            rating=10  # Invalid, should be 0-5
        )

        # Should still succeed (rating normalized to 0)
        self.assertIn('✅', result)

    @patch('meal_buddy.tools.mealbuddy_tools.ChatDataManager')
    def test_save_feedback_failure(self, mock_manager_class):
        """Test saving feedback with failure."""
        mock_manager = Mock()
        mock_manager.save_cooking_feedback.return_value = False
        mock_manager_class.return_value = mock_manager

        result = save_feedback.run(
            chat_id="test_123",
            user_id="user_1",
            user_name="Test User",
            dish="Test Dish",
            feedback="Test feedback"
        )

        # Should return error message
        self.assertIn('❌', result)
        self.assertIn('失败', result)


if __name__ == '__main__':
    unittest.main()
