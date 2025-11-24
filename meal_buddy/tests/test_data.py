"""
Shared test data for all test suites.

This module provides standardized test data structures that can be used across
all test files, reducing duplication and ensuring consistency.

Usage:
    from meal_buddy.tests.test_data import MOCK_FAMILY_PROFILE, MOCK_CHAT_ID

Notes:
    - All data structures are immutable constants
    - Use .copy() when modifying test data to avoid side effects
    - For pytest fixtures, see conftest.py
"""

# =============================================================================
# Basic Test Identifiers
# =============================================================================

MOCK_CHAT_ID = "test_chat_123"
MOCK_USER_ID = "user_001"
MOCK_USERNAME = "test_user"
MOCK_FIRST_NAME = "Test User"

MOCK_USER_ID_2 = "user_002"
MOCK_USERNAME_2 = "second_user"
MOCK_FIRST_NAME_2 = "Second User"


# =============================================================================
# Family Profile Data
# =============================================================================

MOCK_FAMILY_PROFILE = {
    "chat_id": MOCK_CHAT_ID,
    "chat_type": "group",
    "chat_title": "Test Family",
    "family_members": {
        MOCK_USER_ID: {
            "user_id": MOCK_USER_ID,
            "username": MOCK_USERNAME,
            "first_name": MOCK_FIRST_NAME,
            "personal_preferences": {
                "allergies": ["peanuts", "seafood"],
                "dislikes": ["cilantro"],
                "favorites": ["spicy food", "italian cuisine"]
            },
            "joined_date": "2025-11-01T10:00:00Z"
        }
    },
    "shared_dietary_habits": {
        "meals_per_day": 3,
        "cooking_frequency": "daily",
        "cuisine_preferences": ["Chinese", "Italian", "Japanese"],
        "budget_level": "moderate",
        "household_size": 2
    },
    "timezone": "Asia/Shanghai",
    "created_date": "2025-11-01T10:00:00Z",
    "last_updated": "2025-11-20T15:30:00Z"
}

# Simple profile for basic tests
MOCK_FAMILY_PROFILE_SIMPLE = {
    "chat_id": MOCK_CHAT_ID,
    "family_members": {}
}

# Profile with multiple members
MOCK_FAMILY_PROFILE_MULTI = {
    "chat_id": MOCK_CHAT_ID,
    "chat_type": "group",
    "chat_title": "Test Family",
    "family_members": {
        MOCK_USER_ID: {
            "user_id": MOCK_USER_ID,
            "username": MOCK_USERNAME,
            "first_name": MOCK_FIRST_NAME,
            "personal_preferences": {
                "allergies": ["peanuts"],
                "dislikes": []
            }
        },
        MOCK_USER_ID_2: {
            "user_id": MOCK_USER_ID_2,
            "username": MOCK_USERNAME_2,
            "first_name": MOCK_FIRST_NAME_2,
            "personal_preferences": {
                "allergies": ["dairy"],
                "dislikes": ["mushrooms"]
            }
        }
    },
    "shared_dietary_habits": {
        "meals_per_day": 3,
        "cooking_frequency": "daily"
    }
}


# =============================================================================
# Meal Plan Data
# =============================================================================

MOCK_MEAL_PLAN = {
    "current_week": {
        "week_start": "2025-11-18",
        "week_end": "2025-11-24",
        "daily_plans": {
            "Monday": {
                "lunch": {
                    "dish": "Tomato Egg Stir-Fry",
                    "ingredients": ["tomatoes", "eggs", "oil", "salt"],
                    "estimated_time": "15 minutes",
                    "difficulty": "easy"
                },
                "dinner": {
                    "dish": "Kung Pao Chicken",
                    "ingredients": ["chicken breast", "bell peppers", "peanuts", "soy sauce"],
                    "estimated_time": "25 minutes",
                    "difficulty": "medium"
                }
            },
            "Tuesday": {
                "lunch": {
                    "dish": "Fried Rice",
                    "ingredients": ["rice", "eggs", "vegetables", "soy sauce"],
                    "estimated_time": "20 minutes",
                    "difficulty": "easy"
                }
            }
        },
        "shopping_list": {
            "vegetables": ["tomatoes", "bell peppers", "carrots"],
            "proteins": ["eggs", "chicken breast"],
            "pantry": ["oil", "salt", "soy sauce", "peanuts"]
        },
        "nutrition_summary": {
            "avg_calories_per_day": 2000,
            "protein_percentage": 25,
            "carbs_percentage": 50,
            "fats_percentage": 25
        }
    },
    "history": []
}

# Simple meal plan for basic tests
MOCK_MEAL_PLAN_SIMPLE = {
    "current_week": {
        "week_start": "2025-11-18",
        "week_end": "2025-11-24",
        "daily_plans": {}
    },
    "history": []
}


# =============================================================================
# Conversation History Data
# =============================================================================

MOCK_CONVERSATION_HISTORY = {
    "interactions": [
        {
            "timestamp": "2025-11-20T10:00:00Z",
            "user_id": MOCK_USER_ID,
            "username": MOCK_USERNAME,
            "message": "我不吃花生",
            "agent_response": "好的，我已经记录了你不吃花生。以后规划食谱时会避开花生。"
        },
        {
            "timestamp": "2025-11-20T14:30:00Z",
            "user_id": MOCK_USER_ID,
            "username": MOCK_USERNAME,
            "message": "帮我规划这周的食谱",
            "agent_response": "好的！我来为你们规划这周的食谱..."
        }
    ],
    "metadata": {
        "total_messages": 2,
        "first_interaction": "2025-11-20T10:00:00Z",
        "last_interaction": "2025-11-20T14:30:00Z"
    }
}

# Empty conversation history
MOCK_CONVERSATION_HISTORY_EMPTY = {
    "interactions": [],
    "metadata": {
        "total_messages": 0
    }
}


# =============================================================================
# Cooking Feedback Data
# =============================================================================

MOCK_COOKING_FEEDBACK = {
    "recipes_completed": [
        {
            "feedback_id": "feedback_001",
            "recipe_name": "Tomato Egg Stir-Fry",
            "date": "2025-11-20T12:00:00Z",
            "user_id": MOCK_USER_ID,
            "rating": 4,
            "comments": "味道不错，但有点咸",
            "difficulty_actual": "easy",
            "time_actual": "18 minutes"
        },
        {
            "feedback_id": "feedback_002",
            "recipe_name": "Kung Pao Chicken",
            "date": "2025-11-20T18:30:00Z",
            "user_id": MOCK_USER_ID,
            "rating": 5,
            "comments": "非常好吃！",
            "difficulty_actual": "medium",
            "time_actual": "30 minutes"
        }
    ],
    "optimization_notes": [
        {
            "recipe_name": "Tomato Egg Stir-Fry",
            "note": "下次少放盐",
            "date": "2025-11-20T12:00:00Z"
        }
    ],
    "stats": {
        "total_recipes_completed": 2,
        "avg_rating": 4.5,
        "favorite_cuisines": ["Chinese"]
    }
}

# Empty feedback
MOCK_COOKING_FEEDBACK_EMPTY = {
    "recipes_completed": [],
    "optimization_notes": [],
    "stats": {}
}


# =============================================================================
# Helper Functions
# =============================================================================

def get_mock_profile(profile_type="default"):
    """
    Get a copy of mock family profile by type.

    Args:
        profile_type: One of 'default', 'simple', 'multi', or 'empty'

    Returns:
        Copy of the requested profile (safe to modify)
    """
    profiles = {
        "default": MOCK_FAMILY_PROFILE,
        "simple": MOCK_FAMILY_PROFILE_SIMPLE,
        "multi": MOCK_FAMILY_PROFILE_MULTI,
        "empty": {"chat_id": MOCK_CHAT_ID, "family_members": {}}
    }
    return profiles.get(profile_type, MOCK_FAMILY_PROFILE).copy()


def get_mock_meal_plan(plan_type="default"):
    """
    Get a copy of mock meal plan by type.

    Args:
        plan_type: One of 'default', 'simple', or 'empty'

    Returns:
        Copy of the requested meal plan (safe to modify)
    """
    plans = {
        "default": MOCK_MEAL_PLAN,
        "simple": MOCK_MEAL_PLAN_SIMPLE,
        "empty": {"current_week": {"daily_plans": {}}, "history": []}
    }
    return plans.get(plan_type, MOCK_MEAL_PLAN).copy()


def get_mock_conversation(history_type="default"):
    """
    Get a copy of mock conversation history by type.

    Args:
        history_type: One of 'default' or 'empty'

    Returns:
        Copy of the requested conversation history (safe to modify)
    """
    histories = {
        "default": MOCK_CONVERSATION_HISTORY,
        "empty": MOCK_CONVERSATION_HISTORY_EMPTY
    }
    return histories.get(history_type, MOCK_CONVERSATION_HISTORY).copy()


def get_mock_feedback(feedback_type="default"):
    """
    Get a copy of mock cooking feedback by type.

    Args:
        feedback_type: One of 'default' or 'empty'

    Returns:
        Copy of the requested feedback (safe to modify)
    """
    feedbacks = {
        "default": MOCK_COOKING_FEEDBACK,
        "empty": MOCK_COOKING_FEEDBACK_EMPTY
    }
    return feedbacks.get(feedback_type, MOCK_COOKING_FEEDBACK).copy()
