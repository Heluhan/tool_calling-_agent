import datetime
import os
from typing import Optional

import requests
import wikipedia
from langchain_core.tools import tool

# 设置Wikipedia语言为中文
wikipedia.set_lang("zh")


@tool
def get_current_time(format: str = "%Y-%m-%d %H:%M:%S") -> str:
    """获取当前格式化的北京时间。"""
    # 假设服务器在UTC时区，转换为北京时间 (UTC+8)
    beijing_time = datetime.datetime.utcnow() + datetime.timedelta(hours=8)
    return f"当前北京时间是：{beijing_time.strftime(format)}"


@tool
def search_wikipedia(query: str) -> str:
    """在中文维基百科中搜索一个词条，并返回其摘要。"""
    try:
        summary = wikipedia.summary(query, sentences=2)
        return f"关于'{query}'的维基百科摘要：{summary}"
    except wikipedia.exceptions.PageError:
        return f"抱歉，在维基百科上找不到关于'{query}'的页面。"
    except wikipedia.exceptions.DisambiguationError as e:
        return f"您查询的'{query}'有歧义，可能是指：{e.options[:3]}"""
    except Exception as e:
        return f"查询出错：{str(e)}"


def _get_qweather_base_url() -> Optional[str]:
    """获取和风天气 API 基础 URL（例如：https://abcxyz.qweatherapi.com）。"""
    return os.getenv("QWEATHER_API_BASE")


def _get_qweather_api_key() -> Optional[str]:
    """获取和风天气 API Key。"""
    return os.getenv("QWEATHER_API_KEY")


def _qweather_headers() -> dict:
    api_key = _get_qweather_api_key()
    return {"X-QW-Api-Key": api_key} if api_key else {}


def _lookup_city_id(city: str) -> Optional[dict]:
    """
    使用城市搜索 API 获取城市的 LocationID 等基础信息。
    只返回匹配度最高的一个城市。
    """
    base_url = _get_qweather_base_url()
    api_key = _get_qweather_api_key()

    if not base_url or not api_key:
        raise RuntimeError("QWEATHER_API_BASE 或 QWEATHER_API_KEY 未配置。")

    url = f"{base_url}/geo/v2/city/lookup"
    params = {
        "location": city,
        "range": "cn",  # 只在中国范围内搜索，必要时可调整
        "number": 1,
        "lang": "zh",
    }

    resp = requests.get(url, headers=_qweather_headers(), params=params, timeout=5)
    resp.raise_for_status()
    data = resp.json()

    if data.get("code") != "200" or not data.get("location"):
        return None

    return data["location"][0]


def _get_realtime_weather(location_id: str) -> Optional[dict]:
    """调用实时天气 API 获取指定 LocationID 的实时天气数据。"""
    base_url = _get_qweather_base_url()
    api_key = _get_qweather_api_key()

    if not base_url or not api_key:
        raise RuntimeError("QWEATHER_API_BASE 或 QWEATHER_API_KEY 未配置。")

    url = f"{base_url}/v7/weather/now"
    params = {
        "location": location_id,
        "lang": "zh",
        "unit": "m",  # 公制
    }

    resp = requests.get(url, headers=_qweather_headers(), params=params, timeout=5)
    resp.raise_for_status()
    data = resp.json()

    if data.get("code") != "200" or not data.get("now"):
        return None

    return data


@tool
def get_weather_forecast(city: str) -> str:
    """获取指定城市的实时天气信息（使用和风天气 API）。"""
    try:
        city_info = _lookup_city_id(city)
        if not city_info:
            return f"抱歉，没有找到城市“{city}”的天气信息。请尝试输入更完整的地名。"

        location_id = city_info["id"]
        city_name = city_info.get("name", city)
        adm1 = city_info.get("adm1")

        weather_data = _get_realtime_weather(location_id)
        if not weather_data:
            return f"抱歉，暂时无法获取“{city_name}”的实时天气数据。"

        now = weather_data["now"]

        text = now.get("text", "未知天气")
        temp = now.get("temp")
        feels_like = now.get("feelsLike")
        wind_dir = now.get("windDir")
        wind_scale = now.get("windScale")
        humidity = now.get("humidity")
        precip = now.get("precip")
        vis = now.get("vis")
        obs_time = now.get("obsTime")

        location_label = f"{adm1}{city_name}" if adm1 and adm1 not in city_name else city_name

        parts = [
            f"【{location_label}实时天气】{text}",
        ]

        if temp is not None:
            parts.append(f"，气温 {temp}°C")
        if feels_like is not None:
            parts.append(f"，体感 {feels_like}°C")
        if wind_dir or wind_scale:
            wind_desc = wind_dir or ""
            if wind_scale:
                wind_desc += f"{wind_scale}级"
            parts.append(f"，{wind_desc}")
        if humidity is not None:
            parts.append(f"，相对湿度 {humidity}%")
        if precip is not None:
            parts.append(f"，过去1小时降水量 {precip} 毫米")
        if vis is not None:
            parts.append(f"，能见度 {vis} 公里")

        if obs_time:
            parts.append(f"。观测时间：{obs_time}（该数据可能较真实天气有5-20分钟延迟）。")
        else:
            parts.append("。")

        return "".join(parts)

    except requests.exceptions.Timeout:
        return "查询天气失败：请求超时，请稍后重试。"
    except requests.exceptions.RequestException as e:
        return f"查询天气失败：网络异常或服务不可用（{e}）。"
    except Exception as e:
        return f"查询天气时发生错误：{e}"

