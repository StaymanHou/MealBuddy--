#!/usr/bin/env python
"""
MealBuddy Telegram Bot

Integrates CrewAI-powered agents with Telegram to provide family dietary management services.
"""
import os
import logging
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes
)
from dotenv import load_dotenv

from .crew_factory import create_mealbuddy_crew
from .storage.chat_data_manager import ChatDataManager

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Get bot token from environment
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle /start command - Initialize family profile and welcome the user
    """
    # Extract user and chat information
    chat_id = str(update.message.chat_id)
    user_id = str(update.message.from_user.id)
    username = update.message.from_user.username or update.message.from_user.first_name
    first_name = update.message.from_user.first_name
    chat_type = update.message.chat.type
    chat_title = update.message.chat.title or ""

    logger.info(f"Start command - Chat: {chat_id}, User: {username} ({user_id})")

    try:
        # Initialize chat data
        data_manager = ChatDataManager(chat_id)
        data_manager.initialize_chat(chat_type, chat_title)
        data_manager.add_family_member(user_id, username, first_name)

        # Welcome message
        welcome_message = f"""👋 你好 {first_name}！我是饭小宝（MealBuddy），你的家庭饮食管理助手。

我可以帮你：
✅ 了解并记住家庭的饮食习惯和偏好
✅ 规划一周的食谱和购物清单
✅ 提供详细的烹饪指导
✅ 根据反馈持续优化建议

让我先了解一下你们家的情况吧！你们家平时一天吃几餐？"""

        await update.message.reply_text(welcome_message)
        logger.info(f"User {username} initialized successfully")

    except Exception as e:
        logger.error(f"Error in start command: {str(e)}", exc_info=True)
        await update.message.reply_text(
            "抱歉，初始化时出错了。请稍后再试或联系管理员。"
        )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle /help command - Show usage instructions
    """
    help_text = """🍳 饭小宝 (MealBuddy) 使用指南

**我能做什么：**
• 记录家庭饮食习惯和偏好
• 规划营养均衡的周食谱
• 生成购物清单
• 提供烹饪指导和提醒
• 学习并优化建议

**如何使用：**
直接发送消息即可，例如：
• "我不吃花生，对海鲜过敏"
• "帮我规划这周的食谱"
• "今天中午做什么？"
• "番茄炒蛋怎么做？"
• "今天的菜有点咸了"

我会理解你的需求并提供帮助！

**多用户支持：**
如果是家庭群聊，每个成员都可以和我交流。
我会记住所有成员的偏好，并在规划食谱时综合考虑。"""

    await update.message.reply_text(help_text)
    logger.info(f"Help command sent to chat {update.message.chat_id}")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle all text messages - Process through CrewAI and respond
    """
    # Extract information
    chat_id = str(update.message.chat_id)
    user_id = str(update.message.from_user.id)
    username = update.message.from_user.username or update.message.from_user.first_name
    first_name = update.message.from_user.first_name
    user_message = update.message.text
    message_timestamp = update.message.date  # This is timezone-aware datetime

    logger.info(f"Message received - Chat: {chat_id}, User: {username}, Time: {message_timestamp}, Message: {user_message}")

    # Send typing indicator
    await update.message.chat.send_action("typing")

    try:
        # Ensure user is registered in family
        data_manager = ChatDataManager(chat_id)
        profile = data_manager.load_profile()

        if user_id not in profile.get("family_members", {}):
            data_manager.add_family_member(user_id, username, first_name)
            logger.info(f"Added new family member: {username} ({user_id})")

        # Create and execute Crew
        logger.info(f"Creating crew for chat {chat_id}")
        crew = create_mealbuddy_crew(
            chat_id=chat_id,
            user_id=user_id,
            username=username,
            user_message=user_message,
            message_timestamp=message_timestamp
        )

        logger.info("Executing crew...")
        result = crew.kickoff()

        # Extract response
        bot_response = result.raw if hasattr(result, 'raw') else str(result)

        logger.info(f"Crew completed - Response length: {len(bot_response)} chars")

        # Save conversation history
        data_manager.append_conversation(
            user_id=user_id,
            username=username,
            message=user_message,
            response=bot_response
        )

        # Send response to user
        await update.message.reply_text(bot_response)
        logger.info(f"Response sent to chat {chat_id}")

    except Exception as e:
        error_msg = "抱歉，处理您的请求时出错了。请稍后再试。"
        logger.error(f"Error processing message: {str(e)}", exc_info=True)
        await update.message.reply_text(error_msg)


def main() -> None:
    """
    Start the Telegram bot
    """
    if not TELEGRAM_BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN not found in environment variables!")
        raise ValueError("未找到 TELEGRAM_BOT_TOKEN 环境变量")

    logger.info("Initializing 饭小宝 (MealBuddy) Telegram bot...")

    # Create application
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    # Register handlers
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    # Start bot
    logger.info("饭小宝 (MealBuddy) 正在启动...")
    logger.info("Bot is ready to receive messages!")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()
