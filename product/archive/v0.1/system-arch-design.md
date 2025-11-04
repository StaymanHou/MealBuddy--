### 🏗️ 架构设计

```
Telegram Bot (主入口)
├── Chat ID 路由层
├── CrewAI 代理系统
│   ├── 用户画像管理Agent (按chat_id隔离)
│   ├── 食谱规划Agent (按chat_id隔离)  
│   ├── 实时烹饪指导Agent (按chat_id隔离)
│   └── 复盘优化Agent (按chat_id隔离)
└── Google Drive 存储层
    ├── chat_id_xxx/
    │   ├── user_profile.json
    │   ├── meal_plans.json
    │   ├── cooking_history.json
    │   └── feedback_data.json
    └── chat_id_yyy/
```

### 🔧 关键技术实现

#### 1. **Chat ID 隔离机制**
```python
class ChatAwareAgent:
    def __init__(self, chat_id):
        self.chat_id = chat_id
        self.memory_path = f"drive/chat_{chat_id}/"
        
    def get_context(self):
        # 从Google Drive加载该chat_id的上下文
        pass
        
    def save_context(self):
        # 保存到Google Drive该chat_id的目录
        pass
```

#### 2. **Google Drive 集成方案**

- **Google Drive API v3** (直接API调用)

#### 3. **数据存储策略**

```python
# 数据结构示例
chat_data = {
    "chat_id": "123456789",
    "user_profile": {
        "dietary_preferences": {},
        "allergies": [],
        "cooking_habits": {},
        "nutrition_needs": {}
    },
    "meal_plans": {
        "current_week": {},
        "shopping_lists": {},
        "ingredient_inventory": {}
    },
    "cooking_history": {
        "completed_recipes": [],
        "user_feedback": [],
        "common_mistakes": []
    },
    "system_state": {
        "last_interaction": "timestamp",
        "conversation_context": {}
    }
}
```

### 🚀 实现步骤

#### 阶段1：基础框架
1. 设置Telegram Bot基础功能
2. 配置Google Drive API访问
3. 实现Chat ID隔离的数据结构

#### 阶段2：CrewAI集成
1. 创建按chat_id实例化的Agent类
2. 实现记忆系统的Google Drive持久化
3. 建立Agent间的通信机制

#### 阶段3：功能完善
1. 实现完整的对话流程
2. 添加错误处理和恢复机制
3. 优化性能和用户体验

### ⚠️ 技术考虑点（目前不需要）

#### **性能优化**
- 实现本地缓存减少Google Drive API调用
- 批量读写操作
- 异步处理长时间任务

#### **数据安全**
- Google Drive文件夹权限管理
- 敏感信息加密
- 定期备份机制

#### **扩展性**
- 支持多用户并发
- 易于添加新功能
- 模块化设计

### 🔄 存储方案

**选中的方案：全部JSON文件**
- 每个chat_id一个文件夹
- 不同类型数据分开文件
- 易于备份和迁移

**否决的方案：Google Sheets + Drive文件**
- 用户画像：Google Sheets
- 食谱数据：JSON文件存储在Drive
- 对话历史：结构化存储