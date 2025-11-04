#!/usr/bin/env python3
"""
Test script for verifying DeepSeek LLM API connection
Tests basic chat completion and OpenAI compatibility
"""

import os
from openai import OpenAI


def test_deepseek_connection():
    """Test DeepSeek API connection and basic chat completion"""

    print("\n" + "="*60)
    print("🧪 DeepSeek LLM API 连接测试")
    print("="*60 + "\n")

    # Get configuration from environment
    api_key = os.getenv('OPENAI_API_KEY')
    api_base = os.getenv('OPENAI_API_BASE', 'https://api.deepseek.com')
    model = os.getenv('OPENAI_MODEL_NAME', 'deepseek-chat')

    # Display configuration
    print("📝 当前配置:")
    print(f"   - API Base: {api_base}")
    print(f"   - Model: {model}")
    print(f"   - API Key: {'✅ 已配置' if api_key else '❌ 未配置'}")
    print()

    if not api_key:
        print("❌ 错误: OPENAI_API_KEY 未配置")
        print("请在 .env 文件中配置 DeepSeek API 密钥")
        print("示例: OPENAI_API_KEY=sk-xxxxx\n")
        return False

    try:
        # Initialize OpenAI client with DeepSeek endpoint
        print("🔌 初始化 OpenAI 客户端...")
        client = OpenAI(
            api_key=api_key,
            base_url=api_base
        )
        print("✅ 客户端初始化成功\n")

        # Test 1: Simple greeting
        print("="*60)
        print("测试 1: 简单问候")
        print("="*60)
        print("📤 发送消息: 你好")

        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "user", "content": "你好"}
            ],
            max_tokens=100
        )

        reply = response.choices[0].message.content
        print(f"📥 收到回复: {reply}")
        print(f"✅ 测试 1 通过\n")

        # Test 2: Context understanding
        print("="*60)
        print("测试 2: 上下文理解")
        print("="*60)
        print("📤 发送对话序列...")

        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "user", "content": "我喜欢吃川菜"},
                {"role": "assistant", "content": "好的，我记住了你喜欢吃川菜。"},
                {"role": "user", "content": "那你推荐一道菜给我"}
            ],
            max_tokens=150
        )

        reply = response.choices[0].message.content
        print(f"📥 收到回复: {reply}")
        print(f"✅ 测试 2 通过\n")

        # Test 3: JSON understanding (important for tool calling)
        print("="*60)
        print("测试 3: JSON 格式理解")
        print("="*60)
        print("📤 请求生成 JSON 格式数据...")

        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "user", "content": "请用 JSON 格式返回一个简单的家庭画像数据结构，包含 family_size, members, preferences 三个字段"}
            ],
            max_tokens=200
        )

        reply = response.choices[0].message.content
        print(f"📥 收到回复:\n{reply}")
        print(f"✅ 测试 3 通过\n")

        # Summary
        print("="*60)
        print("✅ 所有测试通过!")
        print("="*60)
        print(f"\n📊 API 信息:")
        print(f"   - Model: {response.model}")
        print(f"   - Tokens used: {response.usage.total_tokens}")
        print(f"   - Prompt tokens: {response.usage.prompt_tokens}")
        print(f"   - Completion tokens: {response.usage.completion_tokens}")
        print()

        return True

    except Exception as e:
        print("="*60)
        print("❌ 测试失败!")
        print("="*60)
        print(f"\n错误类型: {type(e).__name__}")
        print(f"错误信息: {str(e)}\n")

        # Common error hints
        if "401" in str(e) or "Unauthorized" in str(e):
            print("💡 提示: API 密钥无效，请检查 OPENAI_API_KEY 配置")
        elif "404" in str(e) or "Not Found" in str(e):
            print("💡 提示: API 端点或模型名称可能不正确")
        elif "timeout" in str(e).lower():
            print("💡 提示: 请求超时，请检查网络连接")
        elif "connection" in str(e).lower():
            print("💡 提示: 无法连接到 API 服务器，请检查网络和 API Base URL")

        print()
        import traceback
        traceback.print_exc()

        return False


def test_api_model_listing():
    """Test listing available models (optional)"""

    print("="*60)
    print("🔍 可选测试: 列出可用模型")
    print("="*60 + "\n")

    api_key = os.getenv('OPENAI_API_KEY')
    api_base = os.getenv('OPENAI_API_BASE', 'https://api.deepseek.com')

    try:
        client = OpenAI(
            api_key=api_key,
            base_url=api_base
        )

        models = client.models.list()
        print("📋 可用模型:")
        for model in models.data:
            print(f"   - {model.id}")
        print()

    except Exception as e:
        print(f"⚠️ 无法列出模型 (这是正常的，某些 API 不支持此功能)")
        print(f"   错误: {str(e)}\n")


if __name__ == "__main__":
    print("\n🔧 DeepSeek LLM API 验证测试\n")

    # Main test
    success = test_deepseek_connection()

    # Optional: Try to list models
    if success:
        test_api_model_listing()

    # Exit with appropriate code
    if success:
        print("🎉 DeepSeek API 配置正确，可以正常使用!\n")
        exit(0)
    else:
        print("⚠️ DeepSeek API 测试失败，请检查配置和错误信息\n")
        exit(1)
