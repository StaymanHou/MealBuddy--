"""
CrewAI Factory for MealBuddy.

This module creates and configures CrewAI agents and crews using the Hierarchical Process.
"""

import os
from datetime import datetime
from crewai import Agent, Task, Crew, Process, LLM
from .tools.mealbuddy_tools import (
    get_family_profile,
    update_family_profile,
    get_meal_plan,
    create_weekly_meal_plan,
    get_cooking_instructions,
    save_feedback
)


def create_mealbuddy_crew(
    chat_id: str,
    user_id: str,
    username: str,
    user_message: str,
    message_timestamp: datetime = None,
    llm_config: dict = None
) -> Crew:
    """
    Create a MealBuddy Crew with Hierarchical Process.

    This function dynamically creates a Crew instance for each user request,
    with a Manager Agent for coordination and a MealBuddy Agent for execution.

    Args:
        chat_id: Telegram Chat ID (family identifier)
        user_id: User ID of the person sending the message
        username: Username of the person sending the message
        user_message: The text message from the user
        message_timestamp: Timezone-aware datetime of when the message was sent
        llm_config: Optional custom LLM configuration dict with keys:
                   - model: Model name (default: from env)
                   - api_key: API key (default: from env)
                   - api_base: API base URL (default: from env)
                   - temperature: Temperature 0.0-1.0 (default: None, uses model default)
                   - max_tokens: Max tokens (default: None)

    Returns:
        Configured Crew instance ready for execution

    Note:
        For testing with local storage instead of Google Drive, set environment variables:
        - TEST_MODE=true
        - TEST_DATA_PATH=/path/to/test/storage
    """

    # Use provided timestamp or current time
    if message_timestamp is None:
        message_timestamp = datetime.now()

    # Configure LLM based on environment variables or custom config
    if llm_config:
        api_key = llm_config.get("api_key", os.getenv("OPENAI_API_KEY"))
        api_base = llm_config.get("api_base", os.getenv("OPENAI_API_BASE", "https://api.deepseek.com"))
        model_name = llm_config.get("model", os.getenv("OPENAI_MODEL_NAME", "deepseek-chat"))
        temperature = llm_config.get("temperature")
        max_tokens = llm_config.get("max_tokens")
    else:
        api_key = os.getenv("OPENAI_API_KEY")
        api_base = os.getenv("OPENAI_API_BASE", "https://api.deepseek.com")
        model_name = os.getenv("OPENAI_MODEL_NAME", "deepseek-chat")
        temperature = None
        max_tokens = None

    # Create LLM instance
    llm_params = {
        "model": f"openai/{model_name}",
        "api_key": api_key,
        "base_url": api_base
    }
    if temperature is not None:
        llm_params["temperature"] = temperature
    if max_tokens is not None:
        llm_params["max_tokens"] = max_tokens

    llm = LLM(**llm_params)

    # MealBuddy Agent (with all tools)
    # In Hierarchical mode, CrewAI provides an automatic manager
    # So we only need one agent with all the tools
    mealbuddy = Agent(
        role="MealBuddy",
        goal=f"""
        为 {username} 所在的家庭 (chat_id: {chat_id}) 提供全方位的饮食管理服务。

        核心任务：
        1. 查询和更新家庭成员的饮食偏好（必须使用 get_family_profile 工具）
        2. 规划营养均衡的周食谱（使用 create_weekly_meal_plan 工具）
        3. 提供详细的烹饪指导（使用 get_cooking_instructions 工具）
        4. 记录用户反馈并持续优化（使用 save_feedback 工具）
        """,
        backstory=f"""
        你是饭小宝 (MealBuddy)，一个专业的家庭饮食管理助手。

        当前服务的家庭信息：
        - 家庭ID (chat_id): {chat_id}
        - 当前发言者: {username} (user_id: {user_id})
        - 数据存储: 所有家庭成员共享同一份数据

        工作原则：
        1. **必须使用工具**: 当用户询问家庭信息时，必须调用 get_family_profile 工具获取真实数据，不要编造
        2. **数据准确**: 所有回复都要基于工具返回的真实数据
        3. **友好专业**: 保持友好、耐心、专业的态度
        4. **个性化服务**: 根据家庭历史反馈提供个性化建议
        5. **记录反馈**: 当用户提供烹饪反馈时，必须使用 save_feedback 工具保存

        特别注意：
        - 查询家庭信息时，使用 get_family_profile 工具，参数是 chat_id
        - 更新家庭信息时，使用 update_family_profile 工具
        - 规划食谱时，避免任何成员过敏或忌口的食材
        - 提供烹饪指导时，主动提醒家庭历史上容易犯的错误

        ⚠️ 重要：识别并保存烹饪反馈
        当用户说以下内容时，这是烹饪反馈，必须使用 save_feedback 工具保存：
        - "有点咸/淡/辣"
        - "太咸了/太淡了"
        - "做得不错/很好吃"
        - "这道菜..."（关于菜品的评价）
        - 提到具体菜名 + 味道/口感的描述

        调用 save_feedback 时：
        - chat_id: {chat_id}
        - user_id: {user_id}
        - user_name: {username}
        - dish: 用户提到的菜名（如"青椒肉丝"）
        - feedback: 用户的反馈内容（如"有点咸了"）
        - rating: 如果用户明确打分就填写，否则填0
        """,
        llm=llm,
        tools=[
            get_family_profile,
            update_family_profile,
            get_meal_plan,
            create_weekly_meal_plan,
            get_cooking_instructions,
            save_feedback
        ],
        verbose=True,
        allow_delegation=False
    )

    # Extract time context from message timestamp
    current_date = message_timestamp.strftime("%Y-%m-%d")
    current_time = message_timestamp.strftime("%H:%M:%S")
    current_hour = message_timestamp.hour
    weekday_chinese = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"][message_timestamp.weekday()]
    weekday_english = message_timestamp.strftime("%A")

    # Calculate tomorrow and day after tomorrow
    from datetime import timedelta
    tomorrow = message_timestamp + timedelta(days=1)
    tomorrow_date = tomorrow.strftime("%Y-%m-%d")
    tomorrow_weekday_chinese = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"][tomorrow.weekday()]

    # Infer meal time based on current hour
    if current_hour < 10:
        meal_period = "早餐时段"
        upcoming_meal = "午餐"
    elif current_hour < 14:
        meal_period = "午餐时段"
        upcoming_meal = "晚餐"
    elif current_hour < 19:
        meal_period = "下午时段"
        upcoming_meal = "晚餐"
    else:
        meal_period = "晚间时段"
        upcoming_meal = "明天的早餐"

    # Create Task
    task = Task(
        description=f"""
        当前时间信息:
        - 完整日期时间: {current_date} {current_time} ({weekday_chinese})
        - 当前小时: {current_hour}时
        - 时段: {meal_period}
        - 即将到来的餐次: {upcoming_meal}
        - 明天日期: {tomorrow_date} ({tomorrow_weekday_chinese})

        用户信息:
        - Chat ID: {chat_id}
        - User ID: {user_id}
        - Username: {username}

        用户消息:
        {user_message}

        请理解用户意图并给出合适的回复。
        如果需要查询或更新数据，必须使用相应的工具（如 get_family_profile）。
        不要编造数据，要基于工具返回的真实数据回答。

        重要时间相关提示:
        - 当用户说"明天"时，指的是 {tomorrow_date} ({tomorrow_weekday_chinese})
        - 当用户说"今天"时，指的是 {current_date} ({weekday_chinese})
        - 当用户问"即将到来的餐" 或 "下一顿"时，指的是 {upcoming_meal}
        - 使用工具时，日期参数格式为 YYYY-MM-DD
        - 查询食谱时，week_start 参数可以留空（""）来获取当前周计划

        重要反馈识别提示:
        - 如果用户说"有点咸/淡/辣"或其他味道评价，这是烹饪反馈
        - 如果用户提到具体菜名+评价（如"青椒肉丝有点咸"），必须调用 save_feedback 工具
        - 保存反馈后，要告诉用户"已记录，下次做这道菜时会提醒您注意"
        """,
        agent=mealbuddy,
        expected_output="清晰、友好、有帮助的中文回复，基于真实数据"
    )

    # Create Crew with Hierarchical Process
    crew = Crew(
        agents=[mealbuddy],
        tasks=[task],
        process=Process.hierarchical,
        manager_llm=llm,
        verbose=True
    )

    return crew


def execute_crew(chat_id: str, user_id: str, username: str, user_message: str) -> str:
    """
    Convenience function to create and execute a crew in one call.

    Args:
        chat_id: Telegram Chat ID (family identifier)
        user_id: User ID of the person sending the message
        username: Username of the person sending the message
        user_message: The text message from the user

    Returns:
        The crew's response as a string
    """
    crew = create_mealbuddy_crew(chat_id, user_id, username, user_message)
    result = crew.kickoff()
    return result.raw
