"""
调用高德mcp获取配送信息
"""

import asyncio
import json
import os
from functools import lru_cache
from dotenv import load_dotenv

load_dotenv()

DELIVERY_RANGE_KM = 5  # 默认配送范围为5km之内
RESTAURANT_ADDRESS = "上海市黄浦区人民广场中财国际"
TRAVEL_MODE_NAMES = {"1": "骑行", "2": "驾车", "3": "直线"}
MEASURE_TYPES = {"2": "1", "3": "0"}


async def _call_tools(tool_name: str, arguments: dict) -> dict:
    """调用高德MCP工具，并将返回的文本内容解析为JSON字典"""
    from agent.langchain_assistant import get_amap_mcp_tools

    # 获取工具列表
    tools = {tool.name: tool for tool in await get_amap_mcp_tools()}
    blocks = await tools[tool_name].ainvoke(arguments)

    # 获取工具返回的内容
    text = "".join(
        block.get("text", "") if isinstance(block, dict) else str(block)
        for block in blocks
    )

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        raise ValueError(f"高德MCP工具{tool_name}返回异常：{text}")


def get_location(address: str, city: str = None):
    """根据地址获取经纬度(坐标)
    :param address: 地址
    :param city: 城市(可不填)
    :return: 经纬度，格式为"经度,纬度"
    """
    arguments = {"address": address}
    if city:
        arguments["city"] = city
    results = asyncio.run(_call_tools("maps_geo", arguments)).get("results") or []
    if not results:
        raise ValueError(f"地址解析失败：{address}")
    return results[0]["location"]


@lru_cache(maxsize=1)
def get_restaurant_location():
    """获取餐厅(配送起点)的经纬度，进程内只解析一次"""
    return get_location(RESTAURANT_ADDRESS)


def calculate_distance(start: str, end: str, travel_mode: str = "2"):
    """计算两点之间的距离(单位：公里)
    :param start: 起点(经纬度)
    :param end: 终点(经纬度)
    :param travel_mode: 出行方式：1-骑行 2-驾车 3-直线距离，默认驾车
    :return: distance_km (规划距离，公里)，duration_min (耗时，分钟)
    """
    travel_mode = str(travel_mode)
    if travel_mode == "1":  # 骑行：测距接口不支持骑行，改用骑行路径规划
        paths = (
            asyncio.run(
                _call_tools(
                    "maps_direction_bicycling", {"origin": start, "destination": end}
                )
            ).get("paths")
            or []
        )
    else:
        paths = (
            asyncio.run(
                _call_tools(
                    "maps_distance",
                    {
                        "origins": start,
                        "destination": end,
                        "type": MEASURE_TYPES.get(travel_mode, "1"),
                    },
                )
            ).get("results")
            or []
        )
    if not paths:
        raise ValueError(f"距离计算失败：{start} -> {end}")
    result = paths[0]
    distance_km = round(int(result["distance"]) / 1000, 1)  # 接口返回单位为米
    duration_min = round(int(result["duration"]) / 60)  # 接口返回单位为秒
    return {"distance_km": distance_km, "duration_min": duration_min}


def compare_distance(start: str, end: str, address: str = None, travel_mode: str = "2"):
    """比较两点之间的距离是否在配送范围内,默认固定5km之内能够配送
    :param start: 起点(经纬度)
    :param end: 终点(经纬度)
    :param address: 配送地址(不填时使用终点经纬度)
    :param travel_mode: 出行方式：1-骑行 2-驾车 3-直线距离，默认驾车
    :return: 配送信息响应结构：是否在配送范围内、距离、时间、配送方式及提示消息
    """
    result = calculate_distance(start, end, travel_mode)
    in_range = result["distance_km"] <= DELIVERY_RANGE_KM
    return {
        "success": True,
        "address": address or end,
        "distance_km": result["distance_km"],
        "duration_min": result["duration_min"],
        "in_range": in_range,
        "travel_mode": TRAVEL_MODE_NAMES.get(str(travel_mode), "驾车"),
        "message": (
            "在配送范围内"
            if in_range
            else f"超出配送范围，{DELIVERY_RANGE_KM}km以内可配送"
        ),
    }
