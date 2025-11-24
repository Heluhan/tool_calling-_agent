## 3. 思考与总结报告

### 3.1 任务理解

本题要求实现一个「智能工具调用 Agent」的完整 Demo，包括：

- 后端使用 **FastAPI + LangChain + DeepSeek** 搭建一个支持 Tool Calling 的 Agent；
- 将若干工具函数（当前时间、维基百科查询、实时天气查询）封装为 LangChain 工具；
- 通过一个统一的 `POST /api/agent-execute` 接口，对外返回结构化结果（thought / tool_used / tool_input / output）；
- 前端使用 **React + Vite** 实现一个简单但体验良好的界面，可清晰展示 Agent 的思考与执行过程。

我理解的核心目标是：**让一个 LLM 能够像“有手有脚”的智能体一样，自动决定是否调用工具、选择合适工具并利用工具的结果完成任务，并且把这个过程透明地展示出来**。

我认为的核心挑战有三点：

1. **工具设计与调用链路的可解释性**：不仅要让工具能用，还要把「推理过程」「调用了哪个工具」「入参是什么」这几步以结构化方式暴露出来，方便前端展示。
2. **第三方天气 API 的集成与鲁棒性**：在自然语言查询天气时，需要先根据城市名查出 LocationID，再查实时天气，并处理各种异常（城市模糊匹配、多结果、网络错误、配置缺失等）。

---

### 3.2 开发过程

#### 3.2.1 开发思路与步骤

1. **项目基础搭建**
   - 初始化 `backend/`（FastAPI）与 `frontend/`（React + Vite）目录；
   - 配置 `requirements.txt`（FastAPI、LangChain、langchain-deepseek、wikipedia、python-dotenv 等）并安装；
   - 初始化前端依赖（React、axios 等）并处理 Node 版本与 Vite 版本的兼容问题。
   - 花费 10 min

2. **基础工具函数实现**
   - 在 `backend/tools.py` 中实现并用 `@tool` 装饰：
     - `get_current_time(format: str)`：返回当前北京时间；
     - `search_wikipedia(query: str)`：返回中文维基百科摘要，并处理 PageError、DisambiguationError；
   - 确保工具纯粹，输入输出都易于 LLM 推理。
   - 花费 20 min

3. **Agent 构建（DeepSeek + LangChain v1）**
   - 使用 `ChatDeepSeek(model="deepseek-chat")` 作为 LLM；
   - 参考 LangChain 文档 [`create_agent`](https://docs.langchain.com/oss/python/langchain/agents)；
   - 配置 `system_prompt`，明确工具使用策略（时间 / 维基 / 天气）；
   - 通过 `agent.astream(..., stream_mode="values")` 获取执行过程，解析 `messages` 中的 `tool_calls` 与最终回答。
   - 花费 1 h

4. **FastAPI 接口设计**
   - 定义 `POST /api/agent-execute`：
     - Request: `{ "query": "用户自然语言指令" }`
     - Response: `{ thought, tool_used, tool_input, output }`
   - 异常统一用 `HTTPException` 返回 500，并在 `output` 中携带错误描述。
   - 花费 15 min

5. **React 前端实现**
   - 使用 Hooks (`useState`) 管理输入内容、加载状态、结果与错误信息；
   - 通过 `axios.post` 调用后端接口；
   - UI 分块展示：
     - 🤔 思考过程（thought）
     - 🔧 调用工具（tool_used）
     - 📥 工具输入（tool_input）
     - ✅ 执行结果（output）
   - 对深色背景做了文本颜色优化，保证可读性。
   - 花费 30 min

6. **天气工具接入 QWeather**
   - 理解题目提供的两组 QWeather 文档（城市搜索 + 实时天气），以及我们实际使用的是 **API Key 认证，而不是 JWT**；
   - 在 `tools.py` 内实现 `get_weather_forecast(city: str)`，内部先调用 `/geo/v2/city/lookup` 获取 LocationID，再调用 `/v7/weather/now` 获取实时天气；
   - 将该函数通过 `@tool` 暴露给 Agent，并更新 Agent 的工具列表与 system prompt，使其能在“北京今天天气怎么样？”这类问句中自动选择天气工具。
   - 花费 1 h

7. **README 与总结文档**
   - 在根目录编写 `README.md`，描述项目结构、运行方式和环境变量配置；
   - 本文件 `REPORT.md` 用于对整个实现过程做系统性总结。
   - 花费 1 h

#### 3.2.2 主要技术难点与解决方案

**难点 1：LangChain Agent API 版本差异（`AgentExecutor` 不再可用）**

- 问题描述  
  AI写langchain代码时习惯写：`from langchain.agents import AgentExecutor, create_tool_calling_agent`，但当前安装的 LangChain v1 报错 `ImportError: cannot import name 'AgentExecutor'`，官方文档也已经切换到 `create_agent` + LangGraph 的模式。

- 解决思路  
  对照最新文档 [`Agents - LangChain`](https://docs.langchain.com/oss/python/langchain/agents)，理解：
  - `create_agent(model, tools=...)` 会构建一个基于 LangGraph 的 Agent 图；
  - Agent 的调用方式从传统的 `.invoke(input)` 变为 `.invoke({"messages": [...]})` 或通过 `.stream` / `.astream` 获取中间状态；
  - 工具调用信息（tool_calls）与最终消息都统一保存在 `messages` 状态中。

- 最终方案  
  - 使用：
    ```python
    from langchain.agents import create_agent
    agent = create_agent(model=llm, tools=tools, system_prompt="...")
    ```
  - 使用 `agent.astream(state, stream_mode="values")` 迭代执行步骤，解析：
    - `latest_message.tool_calls` 得到 `tool_used` 与 `tool_input`；
    - 无 `tool_calls` 且为 assistant 消息时，将其视作最终 `output`。
  - 完全移除 `AgentExecutor` 与旧式 ReAct Loop 的依赖。

---

**难点 2：从 Agent 状态中提取结构化的 thought / tool_used / tool_input / output**

- 问题描述  
  `create_agent` 返回的并不是一个简单的“函数调用结果”，而是一个包含完整对话状态的图。如何从 streaming 的 `chunk` 中抽出我们需要的四个字段，并保证前端展示清晰，是一个设计问题。

- 解决思路  
  - 使用 `stream_mode="values"`，每次拿到的是当前完整 `state`；
  - 关注 `state["messages"][-1]` 作为最新消息：
    - 若存在 `tool_calls`，则这是「思考 + 决定用工具」的消息；
    - 若不存在 `tool_calls` 且角色为 assistant，则可能是最终回答；
  - 将最后一次带 `tool_calls` 的消息记录为 `thought/tool_used/tool_input`；
  - 将最后一次 assistant 普通消息记录为最终 `output`。

- 最终方案  
  - 在 `execute_agent` 中维护：
    ```python
    thought, tool_used, tool_input, output = None, None, None, None
    async for chunk in agent.astream(...):
        latest = chunk["messages"][-1]
        if latest.tool_calls:  # 记录工具调用
            ...
        else:  # 普通消息，更新 output
            ...
    ```
  - 结束后若 `output` 为空，则返回一个兜底文案 `"Agent did not return a final answer."`。

---



### 3.3 AI 工具使用实践


#### 3.3.1 使用场景概览

- **环境与依赖选型**：确认 `langchain-deepseek` 的用法、DeepSeek 模型参数配置；
- **LangChain Agent API 对齐**：理解 `create_agent` 的用法、`astream` 的参数和返回结构；
- **QWeather 接口封装**：阅读中文文档后，请 AI 帮忙整理调用顺序、参数与字段，并生成初版代码；
- **前端 UI 细节**：CSS 颜色对比度优化、错误提示与 Loading 状态设计；
- **文档结构设计**：帮助梳理 README 与报告的结构和要点。

#### 3.3.2 具体示例

**示例 1：LangChain v1 Agent API 使用**

- 任务：使用最新的 LangChain `create_agent` API 构建可调用工具的 Agent，并从中间状态中抽取 `thought/tool_used/tool_input/output`。
- 提问方式：  
  「我现在用的是 langchain 1.0+，官方文档里只有 create_agent，没有 AgentExecutor，请根据文档帮我写一个能调用工具、并且我可以拿到工具调用过程信息的异步执行函数。」
- 得到的帮助：
  - 明确了 `create_agent(model, tools=...)` 的调用方式；
  - 学会了使用 `agent.astream(state, stream_mode="values")` 来逐步查看执行过程；
  - 获得了一个可行的代码骨架，并在此基础上按自己需求做定制。

**示例 2：QWeather 城市搜索 + 实况天气的组合逻辑**

- 任务：根据中文城市名查询当前天气，要求使用城市搜索接口获取 LocationID，再用实况天气接口查询。
- 提问方式：  
  「这里有两段 QWeather 文档，一个是 /geo/v2/city/lookup，一个是 /v7/weather/now，请你帮我设计一个 get_weather_forecast(city) 函数结构，内部要先查城市再查天气，并考虑 API Key 认证和错误处理。」
- 得到的帮助：
  - 自动梳理出两个 API 的调用顺序和关键参数；
  - 给出一个清晰的分层设计（内部函数 `_lookup_city_id` / `_get_realtime_weather` + 外层 `get_weather_forecast`）；
  - 提醒我应使用 `X-QW-Api-Key` 而不是 JWT，这与题目补充一致。

**示例 3：前端交互与展示结构**

- 任务：设计一个界面，将 Agent 的执行过程结构化展示出来，并有 Loading 与错误状态。
- 提问方式：  
  「前端用 React Hooks 和 axios，从 `/api/agent-execute` 拿到 thought/tool_used/tool_input/output 四个字段，请帮我设计一个简洁的 UI 组件结构和 CSS，要求有 Loading、错误提示、emoji 标题，适配深色背景。」
- 得到的帮助：
  - 生成了一个简洁清晰的 `App.jsx` 结构；
  - 给出了一套基础 CSS，我再根据深色背景做了微调；
  - 提醒我在按钮上禁用点击时切换文案为 `Processing...`，提升交互体验。

#### 3.3.3 AI 工具的时间收益

粗略估算：

- LangChain Agent + QWeather 这两个部分若完全手写、频繁查文档，可能需要 **3 小时以上**；
- 在 AI 工具辅助下，我更多是在「理解 +校验 + 微调」而不是「从零查文档 + 写代码」，这部分时间降低到 **1.5 小时左右**；
- 前端 UI 与文档部分也节省了约 **0.5 小时**。

整体来看，AI 工具大约帮助我节省了 **30%~40% 的开发时间**，同时减少了踩坑的次数。

#### 3.3.4 对 AI 辅助编程的感悟

- AI 非常适合充当「**高级搜索 + 代码草稿生成器**」，能快速给出一套可运行的方向；
- 但在涉及 **框架版本差异、具体 API 细节** 时，仍然需要开发者根据官方文档做二次校验（例如这次的 `AgentExecutor` 与 `create_agent` 差异）；
- 最舒适的使用方式是：**让 AI 做 80% 的基础体力活（搭骨架、列步骤、写样例），自己集中精力在 20% 的关键决策和细节打磨上**。

---

### 3.4 技术亮点与不足

#### 3.4.1 做得好的地方

- **紧跟 LangChain v1 官方文档**：使用了 `create_agent` 和 streaming 的新范式，避免依赖过时接口；
- **工具设计清晰**：时间 / 维基 / 天气三类工具职责单一，接口简洁，便于模型理解和选择；
- **错误处理与用户提示友好**：天气工具针对城市不存在、网络错误、配置缺失等情况都有明确中文文案；
- **前后端解耦良好**：后端返回统一结构（thought / tool_used / tool_input / output），前端只负责展示，不关心具体实现细节。

#### 3.4.2 可以改进的地方

- **多轮对话与上下文记忆**：当前 Agent 以单轮为主，没有对对话历史做持久化或复杂记忆；
- **天气城市多候选交互**：当城市搜索返回多条（如多个“朝阳”），目前是直接取第一条，实际产品中应提供让用户选择的机制；
- **前端样式与响应式布局**：目前 UI 简洁但仍偏 Demo，适配移动端与更复杂布局仍有优化空间。

#### 3.4.3 若有更多时间的优化方向

- 引入 **自定义 State / AgentState**，实现带记忆的多轮 Agent（例如先问「北京今天天气如何」，再问「那明天呢？」）；
- 在天气工具中增加 **未来预报** 功能，如 3 日或 7 日预报，并设计更丰富的自然语言摘要；
- 将 Agent 的执行过程接入 **可观测性平台（如 LangSmith）**，便于调试工具调用链路。

---

### 3.5 数据采集实践（基于 API 实时获取天气数据的实现思路）

这里更聚焦于「如何通过 API Key 实时获取天气数据」，而不是落库采集。

1. **配置 API Key 与基础地址**
   - 在根目录 `.env` 中配置：
     ```bash
     QWEATHER_API_BASE=https://你的域名.qweatherapi.com
     QWEATHER_API_KEY=你的_QWeather_API_Key
     ```
   - 在 `tools.py` 中通过 `os.getenv` 读取，并封装：
     - `_get_qweather_base_url()`：返回基础 URL；
     - `_get_qweather_api_key()`：返回 API Key；
     - `_qweather_headers()`：统一生成 `{"X-QW-Api-Key": api_key}` 作为请求头。

2. **通过城市搜索 API 获取 LocationID**
   - 实现 `_lookup_city_id(city: str)`：
     - 请求路径：`/geo/v2/city/lookup`；
     - 查询参数：`location=city`，同时设置 `range=cn`、`number=1`、`lang=zh`；
     - 使用 `requests.get(url, headers=_qweather_headers(), params=params, timeout=5)` 发送请求；
     - 对响应做 `resp.raise_for_status()` 和 `data["code"] == "200"` 的校验；
     - 从 `data["location"][0]` 中取出 `id`、`name`、`adm1` 等信息，作为后续查询天气的输入。

3. **通过实时天气 API 获取当前天气**
   - 实现 `_get_realtime_weather(location_id: str)`：
     - 请求路径：`/v7/weather/now`；
     - 查询参数：`location=location_id`、`lang=zh`、`unit=m`；
     - 同样使用 `requests.get` + API Key 头部请求；
     - 校验 `code == "200"` 且 `now` 字段存在；
     - 返回完整的天气 JSON（包含 `temp`、`feelsLike`、`text`、`windDir`、`humidity`、`precip`、`vis`、`obsTime` 等）。

4. **对外暴露 get_weather_forecast(city: str) 工具函数**
   - 在 `get_weather_forecast` 中串联以上两个内部函数：
     - 先调用 `_lookup_city_id(city)` 拿到 `location_id` 和城市展示名称；
     - 再调用 `_get_realtime_weather(location_id)` 获取实时天气数据；
   - 从 `now` 中抽取关键信息，拼成一段自然语言：
     > 【北京市北京实时天气】多云，气温 24°C，体感 26°C，东南风1级，相对湿度 72%，过去1小时降水量 0.0 毫米，能见度 16 公里。观测时间：2020-06-30T21:40+08:00（该数据可能较真实天气有 5–20 分钟延迟）。
   - 同时处理异常：
     - 城市查不到：提示“没有找到该城市的天气信息”；
     - 请求超时：提示“请求超时，请稍后重试”；
     - 其它网络异常或配置缺失：给出明确的错误文案。

整体来说，天气工具的实现路径就是：**城市名 → 城市搜索 API 获取 LocationID → 实时天气 API 获取 now 数据 → 用中文格式化为可读天气描述**，所有请求都通过 `X-QW-Api-Key` 头完成认证。  



