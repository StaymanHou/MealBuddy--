# 饭小宝 (MealBuddy)

> AI-Powered Family Dietary Management Bot

[![Status](https://img.shields.io/badge/Status-MVP%20Complete-success)](PROGRESS.md)
[![Python](https://img.shields.io/badge/Python-3.11-blue)](https://www.python.org/)
[![CrewAI](https://img.shields.io/badge/CrewAI-v1.3.0-orange)](https://crewai.com)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)](docker-compose.yml)

饭小宝 (MealBuddy) is an intelligent Telegram bot that helps families manage their dietary needs—from understanding eating habits to planning weekly menus and providing real-time cooking guidance. Powered by CrewAI's Hierarchical Process and DeepSeek LLM, it learns and adapts to each family's preferences over time.

## ✨ Key Features

- 🍽️ **Smart Profile Management** - Learn and remember family dietary habits and preferences
- 📅 **Weekly Meal Planning** - Generate balanced meal schedules with shopping lists
- 👨‍🍳 **Cooking Guidance** - Provide real-time cooking instructions with personalized reminders
- 📝 **Continuous Learning** - Learn from feedback and optimize suggestions over time
- 👥 **Multi-User Support** - Support multiple family members sharing the same chat

## 🚀 Quick Start

For complete setup instructions, see **[CLAUDE.md - Setup Instructions](CLAUDE.md#setup)**.

### Prerequisites

- Docker and Docker Compose
- Telegram Bot Token (from [@BotFather](https://t.me/botfather))
- DeepSeek API Key (from [DeepSeek Platform](https://platform.deepseek.com))
- Google Cloud Project with Drive API enabled

### Running the Bot

```bash
# 1. Clone the repository
git clone <repository-url>
cd MealBuddy

# 2. Configure environment
cp .env.example .env
# Edit .env with your credentials

# 3. Set up Google Drive OAuth
docker-compose exec crewai-app python scripts/setup_oauth.py

# 4. Build and start
docker-compose build
docker-compose up -d

# 5. Run the bot
docker-compose exec crewai-app python -m meal_buddy.src.meal_buddy.telegram_bot
```

For complete setup instructions, see **[CLAUDE.md](CLAUDE.md)**.

## 🏗️ Architecture

```
CrewAI Automatic Manager (Hierarchical Process)
    ↓ coordinates
MealBuddy Agent (Executor with 6 tools)
    ↓ uses
Storage Layer (Google Drive, JSON-based)
```

**Tech Stack:**
- **CrewAI v1.3.0** - AI agent orchestration framework
- **DeepSeek** - LLM provider (OpenAI-compatible API)
- **python-telegram-bot v22.5** - Telegram bot framework
- **Google Drive API v3** - Data persistence and storage
- **Docker & Docker Compose** - Containerized development

For detailed architecture documentation, see **[product/DESIGN-architecture.md](product/DESIGN-architecture.md)**.

## 📚 Documentation

| Document | Description |
|----------|-------------|
| [CLAUDE.md](CLAUDE.md) | **Comprehensive setup guide** and master documentation |
| [PROGRESS.md](PROGRESS.md) | Development history and current status |
| [product/GUIDE-requirements.md](product/GUIDE-requirements.md) | Product requirements and use cases |
| [product/DESIGN-architecture.md](product/DESIGN-architecture.md) | System architecture and data models |
| [product/PLAN-post-mvp.md](product/PLAN-post-mvp.md) | Future enhancements and roadmap |

## 📊 Project Status

For current development status and milestones, see **[PROGRESS.md](PROGRESS.md)**.

**Quick Summary:**
- ✅ **Milestone 1**: MVP Complete (2025-11-03)
- 🚧 **Milestone 2**: Testing & Evaluation Framework (In Progress - 50%)
- 📋 **Milestone 3**: Production-Ready Features (Planned)

## 🧪 Testing

```bash
# Run unit tests
docker-compose exec crewai-app python meal_buddy/tests/run_tests.py

# Run scenario tests
docker-compose exec crewai-app python meal_buddy/tests/scenario_tests/run_scenario.py --list

# Test individual components
docker-compose exec crewai-app python scripts/test_google_drive.py
docker-compose exec crewai-app python scripts/test_deepseek.py
docker-compose exec crewai-app python scripts/test_crew.py
```

## 📝 Example Interaction

```
User: /start
Bot: 👋 你好！我是饭小宝 (MealBuddy)，你的家庭饮食管理助手。
     让我先了解一下你们家的情况吧！你们家平时一天吃几餐？

User: 我不吃花生，对海鲜过敏
Bot: 明白了，我已经记录了你的饮食禁忌。以后规划食谱时会避开这些食材。

User: 帮我规划这周的食谱吧
Bot: 好的！我来为你们规划这周的食谱...
     [生成包含营养均衡、避免重复的周食谱和购物清单]
```

## 🤝 Contributing

This project is currently in active development. For questions or contributions, please refer to the documentation in [CLAUDE.md](CLAUDE.md).

## 📄 License

This project is for personal/educational use.

## 🙏 Credits

- Built with [CrewAI](https://www.crewai.com/)
- Powered by [DeepSeek](https://www.deepseek.com/)
- Telegram integration via [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot)

---

**For detailed setup and usage instructions, see [CLAUDE.md](CLAUDE.md)**
