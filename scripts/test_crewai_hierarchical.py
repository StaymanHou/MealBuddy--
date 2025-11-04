#!/usr/bin/env python3
"""
Test script for verifying CrewAI Hierarchical Process
Tests Manager + Worker delegation and tool calling mechanism
"""

from crewai import Agent, Task, Crew, Process, LLM
from crewai.tools import tool
import json
import os

# Get configuration from environment
API_KEY = os.getenv('OPENAI_API_KEY', '')
API_BASE = os.getenv('OPENAI_API_BASE', 'https://api.deepseek.com')
MODEL_NAME = os.getenv('OPENAI_MODEL_NAME', 'deepseek-chat')

# Create LLM instance for CrewAI
llm = LLM(
    model=f"openai/{MODEL_NAME}",
    api_key=API_KEY,
    base_url=API_BASE
)


@tool
def get_test_data(key: str) -> str:
    """
    Test tool: Get mock family data

    Args:
        key: The data key to retrieve (e.g., 'user', 'preference')

    Returns:
        JSON string with the requested data
    """
    data = {
        "user": "张三",
        "preference": "川菜",
        "family_size": "三口人",
        "dietary_restriction": "不吃花生"
    }
    result = data.get(key, f"未找到键: {key}")
    return json.dumps({"key": key, "value": result}, ensure_ascii=False)


def test_hierarchical_process():
    """Test CrewAI Hierarchical Process with Manager + Worker"""

    print("\n" + "="*60)
    print("🧪 测试 CrewAI Hierarchical Process")
    print("="*60 + "\n")

    # Manager Agent (Coordinator)
    manager = Agent(
        role="对话协调器",
        goal="理解用户意图并委派任务给工作团队",
        backstory="""
        你是一个智能对话协调器。你负责：
        1. 理解用户的问题或请求
        2. 决定需要调用哪些工具来获取信息
        3. 将具体的工具调用任务委派给工作者
        4. 整合结果并生成友好的回复
        """,
        llm=llm,
        allow_delegation=True,
        verbose=True
    )

    # Worker Agent (Executor with tools)
    worker = Agent(
        role="数据查询执行者",
        goal="使用工具查询数据并返回结果",
        backstory="""
        你是一个数据查询执行者。你负责：
        1. 接收来自协调器的任务
        2. 使用可用的工具获取数据
        3. 返回清晰、准确的结果
        """,
        llm=llm,
        tools=[get_test_data],
        allow_delegation=False,
        verbose=True
    )

    # Test Task
    task = Task(
        description="""
        用户问题: "我喜欢什么菜系？"

        请查询用户的饮食偏好并给出友好的回复。
        """,
        agent=manager,
        expected_output="友好、准确的回复，包含用户的饮食偏好信息"
    )

    try:
        # Create Crew with Hierarchical Process
        print("📋 创建 Crew (Hierarchical Process)...")
        crew = Crew(
            agents=[manager, worker],
            tasks=[task],
            process=Process.hierarchical,
            manager_llm=llm,
            verbose=True
        )

        print("\n🚀 启动 Crew...\n")
        result = crew.kickoff()

        print("\n" + "="*60)
        print("✅ 测试成功!")
        print("="*60)
        print(f"\n📤 最终输出:\n{result.raw}\n")

        return True

    except Exception as e:
        print("\n" + "="*60)
        print("❌ 测试失败!")
        print("="*60)
        print(f"\n错误信息: {str(e)}\n")
        import traceback
        traceback.print_exc()
        return False


def test_tool_calling():
    """Test direct tool calling to ensure tools work"""

    print("\n" + "="*60)
    print("🧪 测试工具直接调用")
    print("="*60 + "\n")

    try:
        # Test the tool directly
        print("调用 get_test_data('preference')...")
        result = get_test_data.run(key="preference")
        print(f"✅ 工具响应: {result}\n")

        print("调用 get_test_data('user')...")
        result = get_test_data.run(key="user")
        print(f"✅ 工具响应: {result}\n")

        return True

    except Exception as e:
        print(f"❌ 工具调用失败: {str(e)}\n")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("\n🔧 CrewAI Hierarchical Process 验证测试\n")

    print("📝 环境配置:")
    print(f"   - API Base: {API_BASE}")
    print(f"   - Model: {MODEL_NAME}")
    print(f"   - API Key: {'✅ 已配置' if API_KEY else '❌ 未配置'}")

    if not API_KEY:
        print("\n❌ 错误: OPENAI_API_KEY 未配置")
        print("请在 .env 文件中配置 DeepSeek API 密钥\n")
        exit(1)

    # Run tests
    print("\n" + "="*60)
    print("开始测试...")
    print("="*60)

    # Test 1: Tool calling
    tool_test_passed = test_tool_calling()

    # Test 2: Hierarchical process
    if tool_test_passed:
        hierarchical_test_passed = test_hierarchical_process()
    else:
        print("\n⚠️ 跳过 Hierarchical 测试，因为工具调用测试失败\n")
        hierarchical_test_passed = False

    # Summary
    print("\n" + "="*60)
    print("📊 测试总结")
    print("="*60)
    print(f"   - 工具调用测试: {'✅ 通过' if tool_test_passed else '❌ 失败'}")
    print(f"   - Hierarchical 测试: {'✅ 通过' if hierarchical_test_passed else '❌ 失败'}")

    if tool_test_passed and hierarchical_test_passed:
        print("\n🎉 所有测试通过! CrewAI Hierarchical Process 工作正常\n")
        exit(0)
    else:
        print("\n⚠️ 部分测试失败，请检查配置和错误信息\n")
        exit(1)
