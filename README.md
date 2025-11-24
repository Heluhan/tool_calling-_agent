## Smart Tool Calling Agent

一个基于 **FastAPI + React + LangChain + DeepSeek** 的智能 Agent Demo，支持自动调用工具完成任务，并在前端可视化展示 Agent 的“思考过程”和工具调用细节。

### 功能特性

- **时间工具**：`get_current_time` 获取当前北京时间。
- **百科工具**：`search_wikipedia` 查询中文维基百科摘要。
- **天气工具**：`get_weather_forecast` 通过和风天气 API 获取指定城市的实时天气。
- **Agent 决策可视化**：前端展示：
  - 🤔 思考过程（thought）
  - 🔧 使用的工具名（tool_used）
  - 📥 工具输入参数（tool_input）
  - ✅ 最终执行结果（output）

### 项目结构

```text
backend/      # FastAPI + LangChain + DeepSeek + 工具函数
  main.py     # FastAPI 入口，提供 /api/agent-execute
  agent.py    # LangChain Agent，封装 LLM 与工具
  tools.py    # 时间、百科、天气等工具函数

frontend/     # React + Vite 前端，用于展示 Agent 执行过程
  src/App.jsx
  src/App.css
```

### 环境配置

在项目根目录创建并编辑 `.env`：

```bash
DEEPSEEK_API_KEY=你的_DeepSeek_API_Key

# 和风天气配置（示例）
QWEATHER_API_BASE=https://你的域名.qweatherapi.com
QWEATHER_API_KEY=你的_QWeather_API_Key
```

### 安装依赖

#### 后端

```bash
cd backend
pip install -r requirements.txt
```

#### 前端

```bash
cd frontend
npm install
```

### 启动服务

#### 启动后端（FastAPI）

```bash
cd backend
uvicorn main:app --reload
```

默认运行在 `http://localhost:8000`。

#### 启动前端（React）

```bash
cd frontend
npm run dev
```

默认运行在 `http://localhost:5173`。

### 使用示例

前端页面中输入自然语言指令，例如：

- `现在几点了？`
- `帮我查一下什么是大型语言模型`
- `北京今天天气怎么样？`

前端会从后端获取结构化结果，并分块展示 Thought / Tool / Input / Result。

### 注意事项

- DeepSeek 使用 `langchain-deepseek` 集成，模型名为 `deepseek-chat`，支持工具调用（参考 LangChain Docs: `ChatDeepSeek`）。  
- 和风天气使用 **API Key 认证**，在请求头中添加：

```http
X-QW-Api-Key: your-key
```

请确保 `.env` 中的配置与实际账号信息一致.