"""
Chat Data Manager for MealBuddy.

This module manages all data operations for a specific chat (family),
including profile management, meal planning, conversation history, and feedback.
"""

from datetime import datetime
from typing import Optional, Dict, Any, List
from .google_drive_service import GoogleDriveService
from .local_filesystem_service import LocalFileSystemService
from .constants import (
    FAMILY_PROFILE_FILE,
    MEAL_PLANS_FILE,
    CONVERSATION_HISTORY_FILE,
    COOKING_FEEDBACK_FILE,
    ALL_DATA_FILES
)
import logging
import os

logger = logging.getLogger(__name__)


class ChatDataManager:
    """
    Manages data operations for a single chat_id (one family).

    Each chat has its own isolated data stored in Google Drive under
    the path: {GOOGLE_DRIVE_FOLDER_NAME}/chat_{chat_id}/

    The base folder name is configurable via GOOGLE_DRIVE_FOLDER_NAME
    environment variable (defaults to 'mealbuddy_data').
    """

    def __init__(
        self,
        chat_id: str,
        credentials_path: Optional[str] = None,
        storage_service=None
    ):
        """
        Initialize the ChatDataManager for a specific chat.

        Args:
            chat_id: Telegram chat ID (identifies one family)
            credentials_path: Optional path to Google Drive credentials
            storage_service: Optional storage service instance (GoogleDriveService or LocalFileSystemService)
        """
        self.chat_id = chat_id

        # Determine storage service to use
        if storage_service is not None:
            # Use provided storage service
            self.drive = storage_service
            logger.debug("Using injected storage service")
        elif os.getenv("TEST_MODE", "false").lower() == "true":
            # Use local filesystem for testing
            base_path = os.getenv("TEST_DATA_PATH", f"test_data/chat_{chat_id}")
            self.drive = LocalFileSystemService(base_path)
            logger.debug(f"TEST_MODE enabled: using LocalFileSystemService with base_path: {base_path}")
        else:
            # Use Google Drive (production)
            self.drive = GoogleDriveService(credentials_path)
            logger.debug("Using GoogleDriveService")

        # Get base folder from environment variable, default to 'mealbuddy_data'
        base_folder = os.getenv("GOOGLE_DRIVE_FOLDER_NAME", "mealbuddy_data")
        self.folder_path = f"{base_folder}/chat_{chat_id}"

        logger.info(f"ChatDataManager initialized for chat_id: {chat_id}, folder: {self.folder_path}")

    def initialize_chat(
        self,
        chat_type: str,
        chat_title: str = "",
        first_user_id: Optional[str] = None,
        first_username: Optional[str] = None,
        first_name: Optional[str] = None
    ) -> bool:
        """
        Initialize a new chat with basic structure.

        Args:
            chat_type: Type of chat (private, group, supergroup)
            chat_title: Title of the chat (for groups)
            first_user_id: ID of the first user
            first_username: Username of the first user
            first_name: First name of the first user

        Returns:
            True if initialization successful
        """
        logger.info(f"Initializing chat: {self.chat_id} (type: {chat_type})")

        profile = self.load_profile()

        # Only initialize if not already initialized
        if not profile.get("chat_id"):
            profile.update({
                "chat_id": self.chat_id,
                "chat_type": chat_type,
                "chat_title": chat_title,
                "created_at": datetime.now().isoformat(),
                "last_updated": datetime.now().isoformat()
            })

            # Add first user if provided
            if first_user_id and first_username:
                profile["family_members"][first_user_id] = {
                    "username": first_username,
                    "first_name": first_name or "",
                    "joined_at": datetime.now().isoformat(),
                    "personal_preferences": {
                        "allergies": [],
                        "dislikes": [],
                        "favorite_dishes": [],
                        "dietary_restrictions": []
                    }
                }

            success = self.save_profile(profile)
            if success:
                logger.info(f"Chat initialized successfully: {self.chat_id}")
            return success

        logger.debug(f"Chat already initialized: {self.chat_id}")
        return True

    def add_family_member(
        self,
        user_id: str,
        username: str,
        first_name: str
    ) -> bool:
        """
        Add a new family member to the chat.

        Args:
            user_id: Telegram user ID
            username: Telegram username
            first_name: User's first name

        Returns:
            True if successful
        """
        profile = self.load_profile()

        if user_id not in profile.get("family_members", {}):
            profile.setdefault("family_members", {})[user_id] = {
                "username": username,
                "first_name": first_name,
                "joined_at": datetime.now().isoformat(),
                "personal_preferences": {
                    "allergies": [],
                    "dislikes": [],
                    "favorite_dishes": [],
                    "dietary_restrictions": []
                }
            }

            success = self.save_profile(profile)
            if success:
                logger.info(f"Added family member: {username} (user_id: {user_id})")
            return success

        logger.debug(f"Family member already exists: {username}")
        return True

    def load_profile(self) -> Dict[str, Any]:
        """
        Load the family profile.

        Returns:
            Family profile dictionary
        """
        file_path = f"{self.folder_path}/{FAMILY_PROFILE_FILE}"
        return self.drive.load_json(file_path)

    def save_profile(self, data: Dict[str, Any]) -> bool:
        """
        Save the family profile.

        Args:
            data: Profile data to save

        Returns:
            True if successful
        """
        data["last_updated"] = datetime.now().isoformat()
        file_path = f"{self.folder_path}/{FAMILY_PROFILE_FILE}"
        return self.drive.save_json(file_path, data)

    def update_profile_field(
        self,
        field_path: str,
        value: Any
    ) -> bool:
        """
        Update a specific field in the profile.

        Args:
            field_path: Dot-notation path to field (e.g., "shared_dietary_habits.meals_per_day")
            value: New value for the field

        Returns:
            True if successful
        """
        profile = self.load_profile()

        # Navigate to the field using dot notation
        parts = field_path.split('.')
        current = profile

        for i, part in enumerate(parts[:-1]):
            if part not in current:
                current[part] = {}
            current = current[part]

        # Set the value
        current[parts[-1]] = value

        return self.save_profile(profile)

    def load_meal_plans(self) -> Dict[str, Any]:
        """
        Load meal planning data.

        Returns:
            Meal plans dictionary
        """
        file_path = f"{self.folder_path}/{MEAL_PLANS_FILE}"
        return self.drive.load_json(file_path)

    def save_meal_plans(self, data: Dict[str, Any]) -> bool:
        """
        Save meal planning data.

        Args:
            data: Meal plans data to save

        Returns:
            True if successful
        """
        file_path = f"{self.folder_path}/{MEAL_PLANS_FILE}"
        return self.drive.save_json(file_path, data)

    def get_current_meal_plan(self) -> Optional[Dict[str, Any]]:
        """
        Get the current week's meal plan.

        Returns:
            Current week's meal plan or None if not set
        """
        plans = self.load_meal_plans()
        return plans.get("current_week")

    def save_current_meal_plan(
        self,
        week_start: str,
        week_end: str,
        daily_plans: Dict[str, Any],
        shopping_list: Dict[str, List[str]],
        nutrition_summary: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Save a new current meal plan.

        Args:
            week_start: Start date (YYYY-MM-DD)
            week_end: End date (YYYY-MM-DD)
            daily_plans: Dictionary of daily meal plans
            shopping_list: Shopping list with items
            nutrition_summary: Optional nutrition summary

        Returns:
            True if successful
        """
        plans = self.load_meal_plans()

        # Move current plan to history if it exists
        if plans.get("current_week"):
            plans.setdefault("history", []).append(plans["current_week"])

        # Set new current plan
        plans["current_week"] = {
            "week_start": week_start,
            "week_end": week_end,
            "created_at": datetime.now().isoformat(),
            "daily_plans": daily_plans,
            "shopping_list": shopping_list,
            "nutrition_summary": nutrition_summary or {}
        }

        return self.save_meal_plans(plans)

    def load_conversation_history(self) -> Dict[str, Any]:
        """
        Load conversation history.

        Returns:
            Conversation history dictionary
        """
        file_path = f"{self.folder_path}/{CONVERSATION_HISTORY_FILE}"
        return self.drive.load_json(file_path)

    def append_conversation(
        self,
        user_id: str,
        username: str,
        message: str,
        response: str,
        intent: str = "",
        tools_used: Optional[List[str]] = None
    ) -> bool:
        """
        Append a new conversation interaction.

        Args:
            user_id: User who sent the message
            username: Username of the sender
            message: User's message
            response: Bot's response
            intent: Identified intent (optional)
            tools_used: List of tools used (optional)

        Returns:
            True if successful
        """
        history = self.load_conversation_history()

        interaction_id = f"msg_{len(history.get('interactions', [])) + 1:04d}"

        history.setdefault("interactions", []).append({
            "id": interaction_id,
            "timestamp": datetime.now().isoformat(),
            "user_id": user_id,
            "username": username,
            "message": message,
            "bot_response": response,
            "intent": intent,
            "tools_used": tools_used or []
        })

        # Update metadata
        history["metadata"] = {
            "total_messages": len(history["interactions"]),
            "last_interaction": datetime.now().isoformat()
        }

        file_path = f"{self.folder_path}/{CONVERSATION_HISTORY_FILE}"
        success = self.drive.save_json(file_path, history)

        if success:
            logger.info(f"Conversation logged: {interaction_id} (user: {username})")

        return success

    def load_cooking_feedback(self) -> Dict[str, Any]:
        """
        Load cooking feedback data.

        Returns:
            Cooking feedback dictionary
        """
        file_path = f"{self.folder_path}/{COOKING_FEEDBACK_FILE}"
        return self.drive.load_json(file_path)

    def save_cooking_feedback(
        self,
        user_id: str,
        user_name: str,
        dish: str,
        feedback: str,
        rating: int = 0,
        date: Optional[str] = None
    ) -> bool:
        """
        Save cooking feedback from a user.

        Args:
            user_id: User who cooked
            user_name: Name of the user
            dish: Name of the dish
            feedback: Feedback text
            rating: Rating (1-5), 0 if not provided
            date: Date cooked (YYYY-MM-DD), defaults to today

        Returns:
            True if successful
        """
        data = self.load_cooking_feedback()

        if date is None:
            date = datetime.now().date().isoformat()

        feedback_id = f"cook_{len(data.get('recipes_completed', [])) + 1:04d}"

        data.setdefault("recipes_completed", []).append({
            "id": feedback_id,
            "date": date,
            "dish": dish,
            "cooked_by": user_id,
            "cooked_by_name": user_name,
            "feedback": feedback,
            "rating": rating,
            "recorded_at": datetime.now().isoformat()
        })

        # Update stats
        recipes = data["recipes_completed"]
        total = len(recipes)
        avg_rating = sum(r.get("rating", 0) for r in recipes if r.get("rating", 0) > 0)
        count_with_rating = sum(1 for r in recipes if r.get("rating", 0) > 0)

        data["stats"] = {
            "total_dishes_cooked": total,
            "average_rating": avg_rating / count_with_rating if count_with_rating > 0 else 0.0,
            "most_cooked_dishes": self._calculate_most_cooked(recipes)
        }

        file_path = f"{self.folder_path}/{COOKING_FEEDBACK_FILE}"
        success = self.drive.save_json(file_path, data)

        if success:
            logger.info(f"Feedback saved: {feedback_id} (dish: {dish}, user: {user_name})")

        return success

    def add_optimization_note(
        self,
        dish: str,
        note: str,
        category: str = "general"
    ) -> bool:
        """
        Add an optimization note based on feedback patterns.

        Args:
            dish: Name of the dish
            note: Optimization note
            category: Category (e.g., "timing", "seasoning", "technique")

        Returns:
            True if successful
        """
        data = self.load_cooking_feedback()

        note_id = f"opt_{len(data.get('optimization_notes', [])) + 1:04d}"

        data.setdefault("optimization_notes", []).append({
            "id": note_id,
            "dish": dish,
            "note": note,
            "category": category,
            "created_at": datetime.now().isoformat()
        })

        file_path = f"{self.folder_path}/{COOKING_FEEDBACK_FILE}"
        return self.drive.save_json(file_path, data)

    def get_dish_history(self, dish_name: str) -> List[Dict[str, Any]]:
        """
        Get all cooking history for a specific dish.

        Args:
            dish_name: Name of the dish

        Returns:
            List of cooking records for this dish
        """
        feedback = self.load_cooking_feedback()
        recipes = feedback.get("recipes_completed", [])

        return [r for r in recipes if r.get("dish", "").lower() == dish_name.lower()]

    def get_optimization_notes_for_dish(self, dish_name: str) -> List[Dict[str, Any]]:
        """
        Get optimization notes for a specific dish.

        Args:
            dish_name: Name of the dish

        Returns:
            List of optimization notes
        """
        feedback = self.load_cooking_feedback()
        notes = feedback.get("optimization_notes", [])

        return [n for n in notes if n.get("dish", "").lower() == dish_name.lower()]

    def _calculate_most_cooked(
        self,
        recipes: List[Dict[str, Any]],
        top_n: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Calculate the most frequently cooked dishes.

        Args:
            recipes: List of recipe records
            top_n: Number of top dishes to return

        Returns:
            List of top dishes with counts
        """
        dish_counts: Dict[str, int] = {}

        for recipe in recipes:
            dish = recipe.get("dish", "")
            if dish:
                dish_counts[dish] = dish_counts.get(dish, 0) + 1

        # Sort by count and get top N
        sorted_dishes = sorted(
            dish_counts.items(),
            key=lambda x: x[1],
            reverse=True
        )[:top_n]

        return [{"dish": dish, "count": count} for dish, count in sorted_dishes]

    def clear_chat_data(self) -> bool:
        """
        Clear all data for this chat (use with caution).

        Returns:
            True if successful
        """
        logger.warning(f"Clearing all data for chat: {self.chat_id}")

        files = ALL_DATA_FILES

        success = True
        for file_name in files:
            file_path = f"{self.folder_path}/{file_name}"
            if not self.drive.delete_file(file_path):
                success = False

        return success

    def get_chat_summary(self) -> Dict[str, Any]:
        """
        Get a summary of all data for this chat.

        Returns:
            Summary dictionary with key statistics
        """
        profile = self.load_profile()
        meal_plans = self.load_meal_plans()
        history = self.load_conversation_history()
        feedback = self.load_cooking_feedback()

        return {
            "chat_id": self.chat_id,
            "chat_type": profile.get("chat_type", "unknown"),
            "created_at": profile.get("created_at", ""),
            "family_members_count": len(profile.get("family_members", {})),
            "total_conversations": history.get("metadata", {}).get("total_messages", 0),
            "has_current_meal_plan": bool(meal_plans.get("current_week")),
            "meal_plan_history_count": len(meal_plans.get("history", [])),
            "total_dishes_cooked": feedback.get("stats", {}).get("total_dishes_cooked", 0),
            "average_rating": feedback.get("stats", {}).get("average_rating", 0.0)
        }
