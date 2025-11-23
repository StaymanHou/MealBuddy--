"""
MealBuddy CrewAI Tools.

This module provides 6 specialized tools for the MealBuddy agent to interact
with family data, meal plans, cooking instructions, and feedback.

Note: For testing with local storage instead of Google Drive, set:
    - TEST_MODE=true
    - TEST_DATA_PATH=/path/to/test/storage
"""

from crewai.tools import tool
from ..storage.chat_data_manager import ChatDataManager
import json
import logging
from datetime import datetime, timedelta
from typing import Optional

logger = logging.getLogger(__name__)


@tool
def get_family_profile(chat_id: str) -> str:
    """
    Get the complete family profile including all members' preferences and shared data.

    Use this tool when you need to:
    - Understand family dietary habits and preferences
    - Check for allergies or dietary restrictions
    - Review family members and their preferences
    - Check available ingredients in inventory

    Args:
        chat_id: Telegram Chat ID (identifies the family)

    Returns:
        JSON string containing the family profile data
    """
    try:
        logger.info(f"Tool: get_family_profile called for chat_id: {chat_id}")
        manager = ChatDataManager(chat_id)
        profile = manager.load_profile()

        # Return formatted JSON
        return json.dumps(profile, ensure_ascii=False, indent=2)

    except Exception as e:
        logger.error(f"Error in get_family_profile: {e}")
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@tool
def update_family_profile(chat_id: str, updates: str) -> str:
    """
    Update family profile information (member preferences, shared habits, dietary needs, etc.).

    Use this tool when users share information about:
    - Personal preferences (allergies, dislikes, favorite dishes)
    - Shared dietary habits (meals per day, cooking frequency)
    - Nutrition needs or goals
    - Available ingredients or equipment

    Args:
        chat_id: Telegram Chat ID
        updates: JSON string with updates to apply (supports nested updates)

    Returns:
        Status message indicating success or failure

    Example updates format:
    {
        "family_members": {
            "user_123": {
                "personal_preferences": {
                    "allergies": ["peanuts", "seafood"]
                }
            }
        },
        "shared_dietary_habits": {
            "meals_per_day": 3
        }
    }
    """
    try:
        logger.info(f"Tool: update_family_profile called for chat_id: {chat_id}")
        manager = ChatDataManager(chat_id)
        profile = manager.load_profile()

        # Parse updates
        try:
            update_dict = json.loads(updates)
        except json.JSONDecodeError as e:
            return f"❌ Invalid JSON format: {str(e)}"

        # Deep merge function
        def deep_merge(base, updates):
            """Recursively merge updates into base dictionary."""
            for key, value in updates.items():
                if isinstance(value, dict) and key in base and isinstance(base[key], dict):
                    deep_merge(base[key], value)
                else:
                    base[key] = value

        # Apply updates
        deep_merge(profile, update_dict)

        # Save updated profile
        success = manager.save_profile(profile)

        if success:
            logger.info(f"Profile updated successfully for chat_id: {chat_id}")
            return "✅ 家庭画像已更新成功。我已经记住了这些信息。"
        else:
            return "❌ 更新失败，请稍后重试。"

    except Exception as e:
        logger.error(f"Error in update_family_profile: {e}")
        return f"❌ 更新时出错: {str(e)}"


@tool
def get_meal_plan(chat_id: str, week_start: str = "") -> str:
    """
    Get the meal plan for a specific week or the current week's plan.

    Use this tool when users ask:
    - "What's the meal plan for this week?"
    - "What should I cook today?"
    - "Show me the shopping list"

    Args:
        chat_id: Telegram Chat ID
        week_start: Week start date (YYYY-MM-DD). If empty or not provided, returns current week.

    Returns:
        JSON string containing the meal plan data
    """
    try:
        logger.info(f"Tool: get_meal_plan called for chat_id: {chat_id}, week_start: {week_start}")
        manager = ChatDataManager(chat_id)
        plans = manager.load_meal_plans()

        # If week_start is provided and not empty, try to find that specific week in history
        if week_start and week_start.strip():
            # Check current week first
            current = plans.get("current_week", {})
            if current.get("week_start") == week_start:
                return json.dumps(current, ensure_ascii=False, indent=2)

            # Check history
            history = plans.get("history", [])
            for plan in history:
                if plan.get("week_start") == week_start:
                    return json.dumps(plan, ensure_ascii=False, indent=2)

            return json.dumps({
                "error": f"No meal plan found for week starting {week_start}"
            }, ensure_ascii=False)

        # Return current week's plan
        current = plans.get("current_week")
        if current:
            return json.dumps(current, ensure_ascii=False, indent=2)
        else:
            return json.dumps({
                "message": "还没有制定本周的食谱规划。需要我帮你制定吗？"
            }, ensure_ascii=False)

    except Exception as e:
        logger.error(f"Error in get_meal_plan: {e}")
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@tool
def create_weekly_meal_plan(
    chat_id: str,
    week_start: str,
    daily_plans: str,
    shopping_list: str,
    nutrition_summary: Optional[str] = None
) -> str:
    """
    Create and save a new weekly meal plan with shopping list.

    Use this tool when creating a new meal plan after considering:
    - Family preferences and dietary restrictions
    - Available ingredients
    - Nutrition balance
    - Variety and non-repetition

    Args:
        chat_id: Telegram Chat ID
        week_start: Week start date (YYYY-MM-DD, typically Monday)
        daily_plans: JSON string with daily meal plans
        shopping_list: JSON string with shopping list items
        nutrition_summary: Optional string with nutrition summary (can be plain text or JSON)

    Returns:
        Status message with the created plan summary

    Example daily_plans format:
    {
        "Monday": {
            "breakfast": {"dish": "豆浆油条", "ingredients": ["豆浆", "油条"]},
            "lunch": {"dish": "番茄炒蛋", "ingredients": ["番茄", "鸡蛋"]},
            "dinner": {"dish": "白菜炖豆腐", "ingredients": ["白菜", "豆腐"]}
        },
        "Tuesday": {...}
    }

    Example shopping_list format:
    {
        "items": [
            {"name": "番茄", "quantity": "3个", "category": "蔬菜"},
            {"name": "鸡蛋", "quantity": "1打", "category": "蛋类"}
        ]
    }
    """
    try:
        logger.info(f"Tool: create_weekly_meal_plan called for chat_id: {chat_id}, week: {week_start}")
        manager = ChatDataManager(chat_id)

        # Parse inputs
        try:
            daily_plans_dict = json.loads(daily_plans)
            shopping_list_dict = json.loads(shopping_list)

            # Handle nutrition_summary - can be JSON string or plain text
            if nutrition_summary:
                try:
                    nutrition_dict = json.loads(nutrition_summary)
                except json.JSONDecodeError:
                    # If not valid JSON, treat as plain text summary
                    nutrition_dict = {"summary": nutrition_summary}
            else:
                nutrition_dict = {}

        except json.JSONDecodeError as e:
            return f"❌ Invalid JSON format in input: {str(e)}"

        # Calculate week end date (6 days after start)
        start_date = datetime.strptime(week_start, "%Y-%m-%d")
        week_end = (start_date + timedelta(days=6)).strftime("%Y-%m-%d")

        # Save the meal plan
        success = manager.save_current_meal_plan(
            week_start=week_start,
            week_end=week_end,
            daily_plans=daily_plans_dict,
            shopping_list=shopping_list_dict,
            nutrition_summary=nutrition_dict
        )

        if success:
            logger.info(f"Meal plan created successfully for chat_id: {chat_id}, week: {week_start}")
            item_count = len(shopping_list_dict.get("items", []))
            return f"✅ 已为你制定好本周（{week_start} 至 {week_end}）的食谱规划！\n" \
                   f"共包含 {len(daily_plans_dict)} 天的菜单，购物清单有 {item_count} 项食材。"
        else:
            return "❌ 保存食谱规划失败，请稍后重试。"

    except Exception as e:
        logger.error(f"Error in create_weekly_meal_plan: {e}")
        return f"❌ 创建食谱规划时出错: {str(e)}"


@tool
def get_cooking_instructions(chat_id: str, dish_name: str, date: Optional[str] = None) -> str:
    """
    Get detailed cooking instructions for a dish, including personalized reminders
    based on the family's cooking history and past mistakes.

    Use this tool when users ask:
    - "How do I cook [dish]?"
    - "What's the recipe for [dish]?"
    - "Give me instructions for [dish]"

    Args:
        chat_id: Telegram Chat ID
        dish_name: Name of the dish to cook
        date: Optional date (YYYY-MM-DD), defaults to today

    Returns:
        JSON string containing:
        - dish: Name of the dish
        - family_history: Past cooking attempts and feedback
        - optimization_notes: Personalized tips and reminders
        - date: Date for cooking

    Note:
        The LLM should use this data to generate detailed cooking instructions
        with personalized reminders based on family history.
    """
    try:
        logger.info(f"Tool: get_cooking_instructions called for chat_id: {chat_id}, dish: {dish_name}")
        manager = ChatDataManager(chat_id)

        if date is None:
            date = datetime.now().date().isoformat()

        # Get family's history with this dish
        dish_history = manager.get_dish_history(dish_name)

        # Get optimization notes for this dish
        optimization_notes = manager.get_optimization_notes_for_dish(dish_name)

        # Compile information for the LLM
        result = {
            "dish": dish_name,
            "date": date,
            "family_history": [
                {
                    "date": record.get("date"),
                    "cooked_by": record.get("cooked_by_name"),
                    "feedback": record.get("feedback"),
                    "rating": record.get("rating", 0)
                }
                for record in dish_history
            ],
            "optimization_notes": [
                {
                    "note": note.get("note"),
                    "category": note.get("category")
                }
                for note in optimization_notes
            ],
            "instructions_context": "请基于以上家庭历史信息，生成详细的烹饪指导，并在关键步骤处添加个性化提醒。"
        }

        return json.dumps(result, ensure_ascii=False, indent=2)

    except Exception as e:
        logger.error(f"Error in get_cooking_instructions: {e}")
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@tool
def save_feedback(
    chat_id: str,
    user_id: str,
    user_name: str,
    dish: str,
    feedback: str,
    rating: int = 0
) -> str:
    """
    Save user feedback about a cooking experience to improve future guidance.

    Use this tool when users provide feedback like:
    - "It was too salty"
    - "I forgot to add the seasoning"
    - "The dish turned out great!"
    - "It took longer than expected"

    Args:
        chat_id: Telegram Chat ID
        user_id: User ID who cooked
        user_name: Name of the user
        dish: Name of the dish
        feedback: Feedback text describing the experience
        rating: Optional rating from 1-5 (0 if not provided)

    Returns:
        Status message confirming feedback was saved
    """
    try:
        logger.info(f"Tool: save_feedback called for chat_id: {chat_id}, dish: {dish}, user: {user_name}")
        manager = ChatDataManager(chat_id)

        # Validate rating
        if rating < 0 or rating > 5:
            rating = 0

        # Save the feedback
        success = manager.save_cooking_feedback(
            user_id=user_id,
            user_name=user_name,
            dish=dish,
            feedback=feedback,
            rating=rating
        )

        if success:
            logger.info(f"Feedback saved for dish: {dish}")

            # Analyze feedback to potentially create optimization notes
            feedback_lower = feedback.lower()

            # Common patterns to detect
            patterns = {
                "咸": ("seasoning", f"记得{user_name}觉得{dish}太咸了，建议少放盐"),
                "淡": ("seasoning", f"记得{user_name}觉得{dish}味道太淡，建议适当增加调味"),
                "忘": ("timing", f"{user_name}做{dish}时曾经忘记某个步骤，需要特别提醒"),
                "烧焦": ("technique", f"{user_name}做{dish}时曾经烧焦，建议注意火候"),
                "生": ("timing", f"{user_name}觉得{dish}没熟透，建议增加烹饪时间"),
            }

            # Check for patterns and add optimization notes
            for keyword, (category, note) in patterns.items():
                if keyword in feedback_lower:
                    manager.add_optimization_note(dish, note, category)
                    logger.info(f"Added optimization note for {dish}: {note}")

            return f"✅ 反馈已记录！这些信息会帮助我在下次指导时提供更好的建议。"
        else:
            return "❌ 保存反馈失败，请稍后重试。"

    except Exception as e:
        logger.error(f"Error in save_feedback: {e}")
        return f"❌ 保存反馈时出错: {str(e)}"


# Export all tools
__all__ = [
    'get_family_profile',
    'update_family_profile',
    'get_meal_plan',
    'create_weekly_meal_plan',
    'get_cooking_instructions',
    'save_feedback'
]
