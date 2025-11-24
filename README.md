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

## 🚀 Setup Instructions

### Prerequisites

- Docker and Docker Compose installed
- Telegram account
- DeepSeek API key (or other OpenAI-compatible LLM provider)
- Google Cloud Project with Drive API enabled (for data storage)

### 1. Get a Telegram Bot Token

Create a bot via [@BotFather](https://t.me/botfather) and copy the token.

### 2. Get DeepSeek API Key

Get your API key from [DeepSeek Platform](https://platform.deepseek.com).

### 3. Set Up Google Drive API

**Authentication Method**: OAuth 2.0 (works with personal Google Drive)

See detailed instructions in: `credentials/README.md`

**Quick setup:**
```bash
# 1. Download OAuth credentials from Google Cloud Console
# 2. Save as credentials/credentials.json
# 3. Run setup script
docker-compose exec crewai-app python scripts/setup_oauth.py

# 4. Test connection
docker-compose exec crewai-app python scripts/test_google_drive.py
```

### 4. Configure Environment

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your credentials
nano .env
```

Key environment variables:
```bash
OPENAI_API_KEY=<deepseek_api_key>
TELEGRAM_BOT_TOKEN=<telegram_bot_token>
GOOGLE_DRIVE_CREDENTIALS_PATH=credentials/token.json
GOOGLE_DRIVE_FOLDER_NAME=<your_drive_folder_path>
```

See `.env.example` for all available options.

### 5. Build and Run

```bash
# Build the Docker image
docker-compose build

# Start the container
docker-compose up -d

# Start the bot manually
docker-compose exec crewai-app python -m meal_buddy.src.meal_buddy.telegram_bot

# View logs
docker-compose logs -f crewai-app
```

For developer documentation and advanced configuration, see **[CLAUDE.md](CLAUDE.md)**.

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
| [CLAUDE.md](CLAUDE.md) | **Developer Guide** - comprehensive developer documentation |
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

## 📝 Usage & Examples

### Basic Commands

- `/start` - Initialize your family's profile with 饭小宝
- `/help` - Get help information about available features
- Any text message - Natural conversation with 饭小宝

### Example Interactions

**Initial Setup:**
```
User: /start
Bot: 👋 你好！我是饭小宝 (MealBuddy)，你的家庭饮食管理助手。
     让我先了解一下你们家的情况吧！你们家平时一天吃几餐？

User: 一天三餐，早餐和午餐会一起准备
Bot: 好的，记住了。你们主要是自己做饭还是点外卖呢？
```

**Recording Preferences:**
```
User: 我不吃花生，对海鲜过敏
Bot: 明白了，我已经记录了你的饮食禁忌。以后规划食谱时会避开这些食材。

User: 我老婆不喜欢吃香菜
Bot: 好的，也记下了。你们家现在有两位成员的偏好信息了。
```

**Weekly Meal Planning:**
```
User: 帮我规划这周的食谱吧，冰箱里有白菜、鸡蛋、番茄和一些肉
Bot: 好的！我来为你们规划这周的食谱...
     [生成包含营养均衡、避免重复的周食谱和购物清单]
     已经为你们规划好了！所有菜品都避开了花生、海鲜和香菜。
```

**Cooking Guidance:**
```
User: 今天中午做什么？
Bot: 根据食谱，今天中午是番茄炒蛋和白菜炖豆腐。需要详细做法吗？

User: 好的，番茄炒蛋怎么做？
Bot: 番茄炒蛋的做法：
     [详细步骤...]
     ⚠️ 提醒：上次做这道菜时忘记了调味，记得在出锅前加盐哦！
```

**Feedback and Learning:**
```
User: 今天的菜有点咸了
Bot: 好的，我记住了。下次会提醒你少放一点盐。这个反馈已经记录，会帮助我更好地指导你！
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
