"""
Storage constants for MealBuddy.

This module centralizes all storage-related constants including file names,
reducing duplication and providing a single source of truth.
"""

# Data file names
FAMILY_PROFILE_FILE = "family_profile.json"
MEAL_PLANS_FILE = "meal_plans.json"
CONVERSATION_HISTORY_FILE = "conversation_history.json"
COOKING_FEEDBACK_FILE = "cooking_feedback.json"

# List of all data files (useful for bulk operations)
ALL_DATA_FILES = [
    FAMILY_PROFILE_FILE,
    MEAL_PLANS_FILE,
    CONVERSATION_HISTORY_FILE,
    COOKING_FEEDBACK_FILE
]
