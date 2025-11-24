import os
from typing import Any, Dict

from dotenv import load_dotenv, find_dotenv
from langchain_deepseek import ChatDeepSeek
from langchain.agents import create_agent
from tools import get_current_time, search_wikipedia, get_weather_forecast

# Load environment variables (searching upwards for the root .env)
load_dotenv(find_dotenv())

# Initialize Model (DeepSeek Chat with tool-calling support)
llm = ChatDeepSeek(
    model="deepseek-chat",
    temperature=0,
    api_key=os.getenv("DEEPSEEK_API_KEY"),
)

# Define Tools
tools = [get_current_time, search_wikipedia, get_weather_forecast]

# Create Agent using LangChain v1 `create_agent` API
agent = create_agent(
    model=llm,
    tools=tools,
    system_prompt=(
        "You are a helpful assistant. "
        "Decide whether to use tools to answer user questions. "
        "If a tool is helpful (time, Chinese Wikipedia, or real-time weather via QWeather), "
        "call it with correct arguments. "
        "Otherwise, answer directly. Think briefly before acting."
    ),
)


async def execute_agent(query: str) -> Dict[str, Any]:
    """
    Execute the agent with the given query and return a structured response:
    - thought: the reasoning or decision around tool use
    - tool_used: name of the tool (if any)
    - tool_input: arguments passed to the tool
    - output: final answer returned to the user
    """
    try:
        state = {"messages": [{"role": "user", "content": query}]}

        thought = None
        tool_used = None
        tool_input: Any = None
        output: Any = None

        # Stream values to capture tool calls and final answer
        async for chunk in agent.astream(state, stream_mode="values"):
            messages = chunk.get("messages") or []
            if not messages:
                continue

            latest_message = messages[-1]

            # LangChain messages expose `content` and optional `tool_calls`
            tool_calls = getattr(latest_message, "tool_calls", None)

            if tool_calls:
                # Record the most recent tool call
                tc = tool_calls[0]
                tool_used = tc.get("name")
                # LangChain normalizes tool call arguments into `args`
                tool_input = tc.get("args") or tc.get("arguments")

                content = latest_message.content
                if isinstance(content, str):
                    thought = content
                else:
                    thought = str(content)
            else:
                # This is likely a normal assistant or tool message.
                # The *last* assistant message without tool_calls will be our final output.
                content = latest_message.content
                if content:
                    output = content if isinstance(content, str) else str(content)

        if output is None:
            output = "Agent did not return a final answer."

        return {
            "thought": thought or "No explicit reasoning returned.",
            "tool_used": tool_used,
            "tool_input": tool_input,
            "output": output,
        }

    except Exception as e:
        return {
            "thought": "Error occurred during execution.",
            "tool_used": None,
            "tool_input": None,
            "output": f"Error: {str(e)}",
        }

