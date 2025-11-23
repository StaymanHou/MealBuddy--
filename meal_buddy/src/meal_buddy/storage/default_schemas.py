"""
Default data schemas for MealBuddy storage.

This module centralizes the default data structures used across all storage
services (GoogleDriveService, LocalFileSystemService, etc.).
"""

from typing import Dict, Any
from .constants import (
    FAMILY_PROFILE_FILE,
    MEAL_PLANS_FILE,
    CONVERSATION_HISTORY_FILE,
    COOKING_FEEDBACK_FILE
)


# Default schema for family profile data
FAMILY_PROFILE_SCHEMA: Dict[str, Any] = {
    "chat_id": "",
    "chat_type": "",
    "chat_title": "",
    "created_at": "",
    "last_updated": "",
    "family_members": {},
    "shared_dietary_habits": {
        "meals_per_day": 0,
        "cooking_frequency": "",
        "cuisine_preferences": []
    },
    "cooking_preferences": {
        "difficulty_level": "",
        "time_constraints": {},
        "equipment_available": []
    },
    "nutrition_needs": {
        "restrictions": [],
        "goals": []
    },
    "ingredient_inventory": {
        "items": [],
        "last_updated": ""
    }
}

# Default schema for meal plans data
MEAL_PLANS_SCHEMA: Dict[str, Any] = {
    "current_week": {},
    "history": []
}

# Default schema for conversation history data
CONVERSATION_HISTORY_SCHEMA: Dict[str, Any] = {
    "interactions": [],
    "metadata": {
        "total_messages": 0,
        "last_interaction": ""
    }
}

# Default schema for cooking feedback data
COOKING_FEEDBACK_SCHEMA: Dict[str, Any] = {
    "recipes_completed": [],
    "optimization_notes": [],
    "stats": {
        "total_dishes_cooked": 0,
        "average_rating": 0.0,
        "most_cooked_dishes": []
    }
}


def get_default_data(file_path: str) -> Dict[str, Any]:
    """
    Get default data structure based on file type.

    This function determines the appropriate default schema based on the
    file path pattern. It matches against the file name constants.

    Args:
        file_path: Path to the file (e.g., "folder/family_profile.json")

    Returns:
        Default data structure matching the file type, or empty dict if unknown
    """
    if FAMILY_PROFILE_FILE in file_path:
        return FAMILY_PROFILE_SCHEMA.copy()
    elif MEAL_PLANS_FILE in file_path:
        return MEAL_PLANS_SCHEMA.copy()
    elif CONVERSATION_HISTORY_FILE in file_path:
        return CONVERSATION_HISTORY_SCHEMA.copy()
    elif COOKING_FEEDBACK_FILE in file_path:
        return COOKING_FEEDBACK_SCHEMA.copy()

    return {}
