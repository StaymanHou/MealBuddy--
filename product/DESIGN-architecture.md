# 饭小宝 (MealBuddy) 架构设计文档

## 🏗️ 整体架构

```
┌─────────────────────────────────────────────────────────┐
│                    Telegram Bot                         │
│                  (消息入口与分发)                        │
└────────────────────┬────────────────────────────────────┘
                     │
                     │ 提取: chat_id, user_id, username, message
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│              Message Handler Layer                      │
│           (消息处理与上下文构建)                         │
└────────────────────┬────────────────────────────────────┘
                     │
                     │ 创建 Crew 实例 + Task
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│           CrewAI Hierarchical Process                   │
│                                                          │
│  ┌────────────────────────────────────────────┐        │
│  │   CrewAI Automatic Manager (自动协调器)    │        │
│  │  - 自动任务协调                             │        │
│  │  - 意图理解                                 │        │
│  │  - 结果整合                                 │        │
│  └───────────────┬────────────────────────────┘        │
│                  │ 协调                                │
│                  ▼                                      │
│  ┌────────────────────────────────────────────┐        │
│  │      MealBuddy Agent (执行者)              │        │
│  │  - 调用工具获取数据                         │        │
│  │  - 生成回复内容                             │        │
│  │  - 维护上下文                               │        │
│  │  - 包含所有 6 个工具                        │        │
│  └───────────────┬────────────────────────────┘        │
│                  │                                      │
└──────────────────┼──────────────────────────────────────┘
                   │
                   │ 调用工具
                   ▼
┌─────────────────────────────────────────────────────────┐
│                    Tool Layer                           │
│  ┌──────────────────────────────────────────────┐      │
│  │  - get_family_profile()                      │      │
│  │  - update_family_profile()                   │      │
│  │  - get_meal_plan()                           │      │
│  │  - create_weekly_meal_plan()                 │      │
│  │  - get_cooking_instructions()                │      │
│  │  - save_feedback()                           │      │
│  └───────────────┬──────────────────────────────┘      │
└──────────────────┼──────────────────────────────────────┘
                   │
                   │ 读写数据
                   ▼
┌─────────────────────────────────────────────────────────┐
│               Storage Layer                             │
│            (ChatDataManager)                            │
│                                                          │
│  按 chat_id 隔离的数据管理                               │
│  - 加载/保存家庭画像                                     │
│  - 加载/保存食谱规划                                     │
│  - 追加对话记录                                          │
│  - 保存烹饪反馈                                          │
└────────────────────┬────────────────────────────────────┘
                     │
                     │ Google Drive API v3
                     ▼
┌─────────────────────────────────────────────────────────┐
│                  Google Drive                           │
│                                                          │
│  mealbuddy_data/                                        │
│  ├── chat_123456/                                       │
│  │   ├── family_profile.json                           │
│  │   ├── meal_plans.json                               │
│  │   ├── conversation_history.json                     │
│  │   └── cooking_feedback.json                         │
│  ├── chat_789012/                                       │
│  │   └── ...                                            │
│  └── ...                                                │
└─────────────────────────────────────────────────────────┘
```

---

## 📊 数据模型设计

### 数据隔离原则
- **隔离单元**：`chat_id`（一个家庭/群聊）
- **共享范围**：同一 `chat_id` 下的所有成员共享所有数据
- **识别目的**：`user_id` 和 `username` 仅用于识别谁在发消息，不作为数据隔离维度

### 1. 家庭画像 (family_profile.json)

```json
{
  "chat_id": "123456",
  "chat_type": "group",
  "chat_title": "张三家",
  "created_at": "2025-11-01T10:00:00",
  "last_updated": "2025-11-01T15:30:00",

  "family_members": {
    "user_111": {
      "username": "@zhang_san",
      "first_name": "张三",
      "joined_at": "2025-11-01T10:00:00",
      "personal_preferences": {
        "allergies": ["花生", "海鲜"],
        "dislikes": ["苦瓜"],
        "favorites": ["川菜", "面食"],
        "health_notes": "血糖偏高，少糖少油"
      }
    },
    "user_222": {
      "username": "@li_si",
      "first_name": "李四",
      "joined_at": "2025-11-01T12:00:00",
      "personal_preferences": {
        "dislikes": ["香菜"],
        "favorites": ["清淡口味"]
      }
    }
  },

  "shared_dietary_habits": {
    "meals_per_day": 3,
    "cooking_or_takeout": "主要自己做",
    "breakfast_lunch_together": true,
    "typical_meal_times": {
      "breakfast": "07:30",
      "lunch": "12:00",
      "dinner": "18:30"
    }
  },

  "cooking_preferences": {
    "dishes_per_meal": 2,
    "complexity": "家常",
    "time_limit_minutes": 30,
    "precooked_food_acceptable": false,
    "preferred_cuisines": ["家常菜", "川菜"]
  },

  "nutrition_needs": {
    "dietary_structure": "均衡",
    "special_requirements": [
      "低糖低油（user_111）",
      "清淡口味（user_222）"
    ]
  },

  "ingredient_inventory": {
    "last_updated": "2025-11-01T15:00:00",
    "items": [
      {
        "name": "白菜",
        "quantity": "1颗",
        "unit": "颗",
        "expiry_date": "2025-11-05",
        "added_by": "user_111"
      },
      {
        "name": "鸡蛋",
        "quantity": "6",
        "unit": "个",
        "expiry_date": "2025-11-10",
        "added_by": "user_222"
      }
    ]
  }
}
```

### 2. 食谱规划 (meal_plans.json)

```json
{
  "current_week": {
    "week_start": "2025-11-04",
    "week_end": "2025-11-10",
    "created_at": "2025-11-01T16:00:00",
    "created_by": "user_111",

    "daily_plans": {
      "2025-11-04": {
        "breakfast": {
          "dishes": ["豆浆", "油条"],
          "ingredients_used": ["黄豆", "面粉", "油"],
          "prep_time_minutes": 20
        },
        "lunch": {
          "dishes": ["番茄炒蛋", "白菜炖豆腐"],
          "ingredients_used": ["番茄", "鸡蛋", "白菜", "豆腐"],
          "prep_time_minutes": 25
        },
        "dinner": {
          "dishes": ["红烧肉", "清炒菜心"],
          "ingredients_used": ["五花肉", "菜心"],
          "prep_time_minutes": 40
        }
      },
      "2025-11-05": {
        "breakfast": {...},
        "lunch": {...},
        "dinner": {...}
      }
    },

    "shopping_list": {
      "generated_at": "2025-11-01T16:00:00",
      "items": [
        {
          "item": "番茄",
          "quantity": "500g",
          "for_dishes": ["番茄炒蛋", "番茄蛋汤"],
          "for_dates": ["2025-11-04", "2025-11-06"],
          "estimated_cost": "5元"
        },
        {
          "item": "五花肉",
          "quantity": "300g",
          "for_dishes": ["红烧肉"],
          "for_dates": ["2025-11-04"],
          "estimated_cost": "20元"
        }
      ],
      "total_estimated_cost": "80元"
    },

    "nutrition_summary": {
      "balanced": true,
      "variety_score": 8.5,
      "notes": "本周食谱考虑了低糖低油和清淡口味的需求"
    }
  },

  "history": [
    {
      "week_start": "2025-10-28",
      "archived_at": "2025-11-03T20:00:00"
    }
  ]
}
```

### 3. 对话历史 (conversation_history.json)

```json
{
  "interactions": [
    {
      "id": "msg_001",
      "timestamp": "2025-11-01T10:30:00",
      "user_id": "user_111",
      "username": "@zhang_san",
      "first_name": "张三",
      "message": "今天晚上吃什么？",
      "bot_response": "根据今天的食谱，晚上是红烧肉和清炒菜心...",
      "intent": "cooking_inquiry",
      "tools_used": ["get_meal_plan"]
    },
    {
      "id": "msg_002",
      "timestamp": "2025-11-01T11:00:00",
      "user_id": "user_222",
      "username": "@li_si",
      "first_name": "李四",
      "message": "我不想吃红烧肉，换成清蒸鱼吧",
      "bot_response": "好的，我已经把今晚的红烧肉改成清蒸鱼了...",
      "intent": "meal_plan_update",
      "tools_used": ["get_meal_plan", "create_weekly_meal_plan"]
    }
  ],

  "metadata": {
    "total_messages": 45,
    "first_interaction": "2025-11-01T10:00:00",
    "last_interaction": "2025-11-01T15:30:00"
  }
}
```

### 4. 烹饪反馈 (cooking_feedback.json)

```json
{
  "recipes_completed": [
    {
      "id": "cook_001",
      "date": "2025-10-30",
      "meal": "lunch",
      "dish": "番茄炒蛋",
      "cooked_by": "user_111",
      "cooked_by_name": "张三",
      "feedback": "忘记放盐了，味道有点淡",
      "rating": 3,
      "common_mistakes": ["忘记调味"],
      "recorded_at": "2025-10-30T13:00:00"
    },
    {
      "id": "cook_002",
      "date": "2025-10-31",
      "meal": "dinner",
      "dish": "红烧肉",
      "cooked_by": "user_222",
      "cooked_by_name": "李四",
      "feedback": "火候掌握得不错，但是有点甜",
      "rating": 4,
      "improvement_notes": ["下次少放糖"],
      "recorded_at": "2025-10-31T19:30:00"
    }
  ],

  "optimization_notes": [
    {
      "user_id": "user_111",
      "pattern": "经常忘记调味",
      "recommendation": "做菜时主动提醒调味步骤",
      "identified_at": "2025-10-30"
    },
    {
      "user_id": "user_222",
      "pattern": "糖放得偏多",
      "recommendation": "提示时强调少糖（符合user_111的健康需求）",
      "identified_at": "2025-10-31"
    }
  ],

  "stats": {
    "total_cooked": 15,
    "average_rating": 4.2,
    "most_cooked_dish": "番茄炒蛋",
    "user_111_cooked": 8,
    "user_222_cooked": 7
  }
}
```

---

## 🤖 CrewAI 架构设计

### Hierarchical Process 模式

```python
Process: HIERARCHICAL
├── CrewAI Automatic Manager (LLM: deepseek-chat)
│   ├── 由 CrewAI 自动提供，无需手动配置
│   └── Capabilities:
│       ├── 自动任务协调
│       ├── 意图识别
│       └── 结果整合
│
└── MealBuddy Agent (单一执行者)
    ├── Role: MealBuddy家庭饮食助手
    ├── Goal: 提供全方位的饮食管理服务
    ├── Backstory: 记住当前 chat_id 和当前发言的 user
    ├── LLM: deepseek-chat (从环境变量配置)
    └── Tools (全部 6 个工具):
        ├── get_family_profile(chat_id)
        ├── update_family_profile(chat_id, updates)
        ├── get_meal_plan(chat_id, week_start)
        ├── create_weekly_meal_plan(chat_id, ...)
        ├── get_cooking_instructions(chat_id, dish, date)
        └── save_feedback(chat_id, user_id, dish, feedback)
```

### Agent 详细设计

> **架构说明**: 实现采用简化架构：单个 MealBuddy Agent + CrewAI 自动 Manager。CrewAI 的 Hierarchical Process 自动提供管理功能，因此不需要手动配置 Manager Agent。这种架构简化了复杂度，同时保持了所有功能。实现见 `meal_buddy/src/meal_buddy/crew_factory.py`。

#### 1. Manager Agent（协调器）

**职责**：
- 接收用户消息和上下文（chat_id, user_id, username）
- 理解用户意图
- 将任务委派给 MealBuddy Agent
- 整合结果并生成最终回复

**关键配置**：
```python
manager = Agent(
    role="对话协调器",
    goal=f"理解来自 {username} (user_id: {user_id}) 在家庭 {chat_id} 中的需求，并协调团队完成任务",
    backstory="""
    你是一个智能对话协调器。当前对话场景：
    - 这是一个家庭/群聊（chat_id: {chat_id}）
    - 可能有多个家庭成员
    - 当前发言者: {username} (user_id: {user_id})
    - 所有数据都属于这个家庭，成员间共享

    你的职责：
    1. 判断用户意图（画像管理/食谱规划/烹饪指导/反馈）
    2. 委派给 MealBuddy Agent 处理
    3. 确保回复友好、准确、有帮助
    """,
    allow_delegation=True
)
```

#### 2. MealBuddy Agent（执行者）

**职责**：
- 调用相应工具获取或更新数据
- 生成详细的回复内容
- 记忆家庭的上下文信息

**关键配置**：
```python
mealbuddy = Agent(
    role="MealBuddy - 家庭饮食助手",
    goal="""
    为家庭提供全方位的饮食管理服务：
    1. 了解和记忆家庭成员的饮食偏好
    2. 规划营养均衡的周食谱
    3. 提供详细的烹饪指导
    4. 根据反馈持续优化
    """,
    backstory=f"""
    你是 MealBuddy，正在服务一个家庭（chat_id: {chat_id}）。

    当前场景：
    - 家庭ID: {chat_id}
    - 当前发言者: {username} (user_id: {user_id})
    - 家庭成员共享所有数据

    你需要：
    - 通过工具查询家庭画像、食谱、历史反馈
    - 识别每个成员的个人偏好
    - 制定符合全家人的食谱
    - 根据历史反馈提供个性化建议
    - 保持友好、耐心、专业的态度
    """,
    tools=[...],
    allow_delegation=False
)
```

---

## 🛠️ 工具层设计

### 工具列表

| 工具名称 | 功能 | 输入 | 输出 |
|---------|------|------|------|
| `get_family_profile` | 获取家庭画像 | chat_id | 家庭画像JSON |
| `update_family_profile` | 更新家庭画像 | chat_id, updates | 更新结果 |
| `get_meal_plan` | 获取食谱规划 | chat_id, week_start | 食谱JSON |
| `create_weekly_meal_plan` | 创建周食谱 | chat_id, week_start, preferences, ingredients | 新食谱JSON |
| `get_cooking_instructions` | 获取烹饪指导 | chat_id, dish_name, date | 详细步骤 + 提醒 |
| `save_feedback` | 保存反馈 | chat_id, user_id, dish, feedback | 保存结果 |

### 工具实现示例

```python
from crewai_tools import tool
import json

@tool
def get_family_profile(chat_id: str) -> str:
    """
    获取家庭的完整画像信息，包括所有成员的偏好和共享数据

    Args:
        chat_id: Telegram Chat ID（家庭标识）

    Returns:
        JSON格式的家庭画像数据
    """
    manager = ChatDataManager(chat_id)
    profile = manager.load_profile()
    return json.dumps(profile, ensure_ascii=False, indent=2)

@tool
def update_family_profile(chat_id: str, updates: str) -> str:
    """
    更新家庭画像信息（可以更新成员偏好或共享数据）

    Args:
        chat_id: Telegram Chat ID
        updates: JSON格式的更新数据

    Returns:
        更新结果说明

    Example:
        updates = {
            "family_members": {
                "user_111": {
                    "personal_preferences": {
                        "favorites": ["川菜", "面食", "粤菜"]
                    }
                }
            }
        }
    """
    manager = ChatDataManager(chat_id)
    profile = manager.load_profile()

    update_dict = json.loads(updates)
    deep_merge(profile, update_dict)

    manager.save_profile(profile)
    return "家庭画像已更新成功"

@tool
def get_cooking_instructions(chat_id: str, dish_name: str, date: str) -> str:
    """
    获取指定菜品的详细烹饪指导，包括基于家庭历史反馈的个性化提醒

    Args:
        chat_id: Telegram Chat ID
        dish_name: 菜名
        date: 日期 (YYYY-MM-DD)

    Returns:
        详细的烹饪步骤和个性化注意事项
    """
    manager = ChatDataManager(chat_id)

    # 加载历史反馈
    feedback = manager.load_cooking_feedback()

    # 查找这个家庭做这道菜的历史问题
    family_mistakes = []
    for record in feedback.get("recipes_completed", []):
        if record["dish"] == dish_name:
            family_mistakes.extend(record.get("common_mistakes", []))

    # 查找优化建议
    optimization_notes = feedback.get("optimization_notes", [])

    result = {
        "dish": dish_name,
        "date": date,
        "family_common_mistakes": list(set(family_mistakes)),
        "personalized_reminders": optimization_notes
    }

    return json.dumps(result, ensure_ascii=False, indent=2)
```

---

## 💾 存储层设计

### ChatDataManager 类

```python
class ChatDataManager:
    """
    管理单个 chat_id 的数据读写
    数据隔离单元：chat_id
    """

    def __init__(self, chat_id: str):
        self.chat_id = chat_id
        self.drive = GoogleDriveService()
        self.folder_path = f"mealbuddy_data/chat_{chat_id}/"

    # 家庭画像
    def load_profile(self) -> dict:
        return self.drive.load_json(f"{self.folder_path}family_profile.json")

    def save_profile(self, data: dict):
        self.drive.save_json(f"{self.folder_path}family_profile.json", data)

    # 食谱规划
    def load_meal_plans(self) -> dict:
        return self.drive.load_json(f"{self.folder_path}meal_plans.json")

    def save_meal_plans(self, data: dict):
        self.drive.save_json(f"{self.folder_path}meal_plans.json", data)

    # 对话历史
    def append_conversation(self, user_id: str, username: str,
                           message: str, response: str):
        history = self.drive.load_json(f"{self.folder_path}conversation_history.json")
        history["interactions"].append({
            "timestamp": datetime.now().isoformat(),
            "user_id": user_id,
            "username": username,
            "message": message,
            "bot_response": response
        })
        self.drive.save_json(f"{self.folder_path}conversation_history.json", history)

    # 烹饪反馈
    def load_cooking_feedback(self) -> dict:
        return self.drive.load_json(f"{self.folder_path}cooking_feedback.json")

    def save_cooking_feedback(self, user_id: str, dish: str, feedback: str):
        data = self.drive.load_json(f"{self.folder_path}cooking_feedback.json")
        data["recipes_completed"].append({
            "date": datetime.now().date().isoformat(),
            "dish": dish,
            "cooked_by": user_id,
            "feedback": feedback,
            "recorded_at": datetime.now().isoformat()
        })
        self.drive.save_json(f"{self.folder_path}cooking_feedback.json", data)
```

### Google Drive 存储结构

```
Google Drive: mealbuddy_data/
│
├── chat_123456/                 # 张三家
│   ├── family_profile.json
│   ├── meal_plans.json
│   ├── conversation_history.json
│   └── cooking_feedback.json
│
├── chat_789012/                 # 李四家
│   ├── family_profile.json
│   ├── meal_plans.json
│   ├── conversation_history.json
│   └── cooking_feedback.json
│
└── ...
```

**特点**：
- 按 chat_id 完全隔离
- 每个家庭独立文件夹
- 结构化 JSON 存储
- 易于人工检查和修改
- 支持未来迁移到 S3/数据库

---

## 🔧 技术栈

### 核心框架
- **CrewAI v1.3.0** - AI Agent 协作框架
- **python-telegram-bot v22.5** - Telegram Bot SDK
- **DeepSeek LLM** - 语言模型（通过 OpenAI 兼容 API）

### 存储与工具
- **Google Drive API v3** - 数据持久化
- **Python 3.11** - 运行环境
- **Docker & Docker Compose** - 容器化部署

### 依赖库
```
crewai==1.3.0
python-telegram-bot==22.5
google-api-python-client==2.x
google-auth==2.x
python-dotenv
```

---

## 🔄 数据流示例

### 场景：用户询问今天吃什么

```
1. Telegram 用户发送消息
   ├─ chat_id: 123456
   ├─ user_id: user_111
   ├─ username: @zhang_san
   └─ message: "今天晚上吃什么？"

2. Message Handler 提取信息
   └─ 构建上下文传递给 Crew

3. Crew 启动（Hierarchical）
   ├─ CrewAI Automatic Manager 协调任务
   └─ 分配给 MealBuddy Agent

4. MealBuddy Agent 处理
   ├─ 分析意图 → "查询今日食谱"
   ├─ 调用 get_meal_plan(chat_id="123456", week_start="2025-11-04")
   └─ ChatDataManager 从 Google Drive 加载 meal_plans.json

5. 生成回复
   ├─ MealBuddy: "根据食谱，今晚是红烧肉和清炒菜心..."
   └─ CrewAI Manager 整合并返回

6. 记录对话
   └─ ChatDataManager.append_conversation(...)

7. 回复用户
   └─ Telegram Bot 发送消息
```

---

## 🛡️ 安全性与隔离

### 数据隔离保证
1. **文件系统隔离**：每个 chat_id 独立文件夹
2. **访问控制**：ChatDataManager 强制按 chat_id 读写
3. **无交叉引用**：不同 chat_id 的数据完全独立

### 隐私保护
1. **敏感信息**：健康状况、过敏信息安全存储
2. **访问日志**：记录所有数据访问操作
3. **数据备份**：定期备份到 Google Drive

---

## 📈 扩展性设计

### 存储迁移路径

```
当前: Google Drive JSON
  ↓
阶段2: AWS S3 + JSON
  ├─ 更快的访问速度
  ├─ 更低的延迟
  └─ 成本优化
  ↓
阶段3: 关系型数据库
  ├─ PostgreSQL/MySQL
  ├─ 支持复杂查询
  ├─ 更好的并发性能
  └─ 事务保证
```

### 适配器模式

```python
class StorageAdapter:
    def __init__(self, backend="google_drive"):
        if backend == "google_drive":
            self.storage = GoogleDriveStorage()
        elif backend == "s3":
            self.storage = S3Storage()
        elif backend == "database":
            self.storage = DatabaseStorage()

    # 统一接口
    def load_profile(self, chat_id): ...
    def save_profile(self, chat_id, data): ...
```

---

## ⚡ 性能考虑

### MVP 阶段
- **并发需求**：极低（~10 queries/day）
- **响应时间**：可接受 2-5s
- **缓存策略**：不需要（低频访问）
- **批量操作**：不需要

### 未来优化方向
- 添加本地缓存层（Redis）
- 实现批量读写
- 异步处理长任务
- 连接池管理

---

## 🎯 架构优势

1. **简化的架构设计**
   - CrewAI 自动 Manager 负责协调
   - 单个 MealBuddy Agent 负责执行和工具调用
   - 工具层负责数据操作
   - 减少了复杂度，保持了所有功能

2. **强隔离保证**
   - 按 chat_id 完全隔离
   - 无数据泄漏风险
   - 每个家庭独立的文件夹结构

3. **易于扩展**
   - 添加新工具简单
   - 支持存储后端切换
   - 模块化设计

4. **便于调试**
   - 日志完整
   - 数据可人工检查
   - 流程清晰可追踪
