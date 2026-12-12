"""
实现订餐的智能体开发：
1. 推荐特色菜:连接 MySQL 数据库
2. 偏好推荐：连接 Milvus 向量数据库，相似度检索
- 嵌入模型生成向量、向量存储、相似度检索
3. 预定：根据用户的信息添加到数据库表中
4. 导航：调用高德MCP服务
5. FAQ
6. 配送服务（拓展）
"""

import os, sys, time, pymysql, asyncio, json
from pathlib import Path

ROOT_PATH = Path(__file__).resolve().parent.parent  # 获取项目根目录
sys.path.insert(0, str(ROOT_PATH))  # 需放在项目内模块导入之前，否则直接运行本文件时会找不到utils、agent包

from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langgraph.checkpoint.memory import InMemorySaver
from dotenv import load_dotenv
from langchain.tools import tool
from langchain.messages import HumanMessage, AIMessage, SystemMessage, ToolMessage
from pydantic import BaseModel, Field
from langchain_mcp_adapters.client import MultiServerMCPClient
from utils.milvus_utils import get_embedding, get_client
from utils.gaode_utils import compare_distance, get_location, get_restaurant_location

load_dotenv()

agent = None
_mcp_tools = None


# 从数据库中获取餐厅的特色菜
@tool
def search_featured_dish():
    """搜索餐厅中的特色菜"""
    with pymysql.connect(
        host=os.getenv("MYSQL_HOST"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DATABASE"),
        charset=os.getenv("MYSQL_CHARSET"),
        port=int(os.getenv("MYSQL_PORT")),
    ) as conn:
        cursor = conn.cursor()
        cursor.execute("""
                       SELECT 
                           dish_name as `菜品名称`,
                           price as `价格`, 
                           description as `描述`,
                           category as `菜品分类`,
                           spice_level as `麻辣程度`,
                           flavor as `口味`,
                           main_ingredients as `主料`,
                           cooking_method as `烹饪方式`,
                           is_vegetarian as `是否素食`,
                           allergens as `过敏源`
                       FROM menu.menu_items 
                       WHERE is_featured=1""")
        result = cursor.fetchall()
        return result


@tool
def user_flavor_preference(query):
    """根据用户口味偏好推荐菜品"""
    embeddings = get_embedding()
    query_vector = embeddings.embed_query(query)

    client = get_client()
    result = client.search(
        collection_name=os.getenv("MILVUS_COLLECTION"),
        data=[query_vector],
        anns_field="vector",
        output_fields=["text"],
        limit=5,
    )  # 检索向量，从语义层面进行相似度检索

    # 解析结果
    if result:
        all_result = result[0]
        final_result = []
        for item in all_result:
            distance = item["distance"]
            if distance > 0.5:
                final_result.append(item["entity"]["text"])
        return final_result
    else:
        return "在当前库中没有找到和用户喜好相关的菜品"


class ReservationToolArgsSchema(BaseModel):
    num_people: int = Field(description="预定的人数")
    num_children: int = Field(description="预定儿童人数")
    arrival_time: str = Field(description="到店时间，格式：YYYY-MM-DD HH")
    seat_preference: str = Field(description="座位偏好")
    main_dish_preference: str = Field(description="主菜偏好")
    other_comments: str = Field(description="其他备注")


@tool(args_schema=ReservationToolArgsSchema)
def make_reservation(
    num_people,
    num_children,
    arrival_time,
    seat_preference,
    main_dish_preference,
    other_comments,
):
    """根据用户需求预定座位
    :param num_people:int,预定的人数
    :param num_children:int,儿童人数
    :param arrival_time:str,到达时间
    :param seat_preference:str,座位偏好
    :param main_dish_preference:str,主菜偏好
    :param other_comments:str,其他备注
    """
    try:
        with pymysql.connect(
            host=os.getenv("MYSQL_HOST"),
            user=os.getenv("MYSQL_USER"),
            password=os.getenv("MYSQL_PASSWORD"),
            database=os.getenv("MYSQL_DATABASE"),
            charset=os.getenv("MYSQL_CHARSET"),
            port=int(os.getenv("MYSQL_PORT")),
        ) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                           INSERT INTO reservation_order(num_people,num_children,arrival_time,seat_preference,main_dish_preference,other_comments)
                           values (%s,%s,%s,%s,%s,%s)
                            """,
                (
                    num_people,
                    num_children,
                    arrival_time,
                    seat_preference,
                    main_dish_preference,
                    other_comments,
                ),
            )
            conn.commit()  # 提交事务，conn.rollback() 回滚事务
            return "座位预定成功！"
    except Exception as ex:
        return f"预定失败,错误信息：{str(ex)}"


async def get_amap_mcp_tools():
    """获得高德地图导航工具"""
    global _mcp_tools

    key = os.getenv("GAODE_KEY")
    if _mcp_tools is None:
        _mcp_tools = await MultiServerMCPClient(
            {
                "amap-maps": {
                    "transport": "streamable-http",
                    "url": f"https://mcp.amap.com/mcp?key={key}",
                }
            }
        ).get_tools()

    return _mcp_tools


@tool
def get_delivery_info_from_gaode_mcp(address: str, travel_mode: str = "2"):
    """判断是否能配送到指定地址
    :param address: 用户要配送到的地址，如：上海市浦东新区陆家嘴环路1000号
    :param travel_mode: 出行方式：1-骑行 2-驾车 3-直线距离，默认驾车
    """
    try:
        start = get_restaurant_location()  # 餐厅(配送起点)经纬度
        end = get_location(address)  # 配送地址经纬度
        result = compare_distance(start, end, address, travel_mode)
        return (
            f"配送地址：{result['address']}；出行方式：{result['travel_mode']}；"
            f"距离餐厅约{result['distance_km']}公里；"
            f"预计耗时{result['duration_min']}分钟；{result['message']}。"
        )
    except Exception:
        return f"地址“{address}”无法解析，请提供更准确的配送地址。"

async def get_agent():
    global agent  # 引用全局变量,单例设计模式：singleton

    if agent is None:  # 全局变量目前为空，则创建该对象
        model = init_chat_model(
            model="openai:qwen3.8-flash",
            base_url=os.getenv("DASHSCOPE_BASE_URL"),
            api_key=os.getenv("DASHSCOPE_API_KEY"),
        )
        # 读取提示词文件
        with open(
            str(ROOT_PATH / "agent" / "prompt" / "system_prompt.txt"),
            "r",
            encoding="utf-8",
        ) as f:
            system_prompt = f.read()

        mcp_amap_tools = await get_amap_mcp_tools()

        checkpointer = InMemorySaver()
        all_tools = [
            search_featured_dish,
            user_flavor_preference,
            make_reservation,
            get_delivery_info_from_gaode_mcp,
        ] + mcp_amap_tools
        agent = create_agent(
            model,
            tools=all_tools,
            system_prompt=system_prompt,
            checkpointer=checkpointer,
        )
    return agent


async def test_agent():
    current_date = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
    agent = await get_agent()
    cfg = {"configurable": {"thread_id": "001"}}

    """预定餐厅"""
    # result1 = agent.invoke(
    #     {
    #         "messages": [
    #             SystemMessage(f"当前时间为：{current_date}"),
    #             # HumanMessage("我喜欢吃川菜，请问你们餐厅有什么推荐吗"),
    #             HumanMessage(
    #                 "请帮我预定一下明天下午的座位，总共5个大人，以为小朋友，大概下午4点到点，喜欢靠窗，口味偏清淡"
    #             ),
    #         ],
    #     },
    #     config=cfg,
    # )
    # print(result1["messages"][-1].content)
    # print_info(result1)
    #
    # result2 = agent.invoke(
    #     {
    #         "messages": [
    #             HumanMessage("我确认以上的信息，请帮我预定！"),
    #         ],
    #     },
    #     config=cfg,
    # )
    # print(result2["messages"][-1].content)
    # print_info(result2)

    """规划路线导航"""
    # ainvoke因为调用的工具存在异步过程
    # result = await agent.ainvoke(
    #     {
    #         "messages": [
    #             HumanMessage("我现在在中山公园，帮我规划一下如何去你们餐厅"),
    #         ],
    #     },
    #     config=cfg,
    # )
    # print(result["messages"][-1].content)
    # print_info(result)
    
    """判断是否能配送到指定地址"""
    result = agent.invoke(
        {
            "messages": [
                HumanMessage("是否能配送到上海市浦东新区陆家嘴环路1000号"),
            ],
        },
        config=cfg,
    )
    print(result["messages"][-1].content)



def print_info(result):
    """
    打印模型调用的信息，包括Token消耗和工具调用情况
    参数:
        result (dict): 包含模型调用结果的字典，其中包含messages键
    """

    # 统计 Token 的消耗
    total_input_tokens = 0  # 输入的总token
    total_output_tokens = 0  # 输出的总token
    total_tokens = 0  # 总token=输入+输出
    model_calls = 0  # 模型调用的次数

    for msg in result["messages"]:
        if isinstance(msg, AIMessage):
            model_calls = model_calls + 1  # 每遇到一个AIMessage，模型调用次数加1

            # 获取消息的元数据，包含token使用信息
            usage = (
                msg.usage_metadata or {}
            )  # usage_metadata={'input_tokens': 541, 'output_tokens': 18, 'total_tokens': 559,

            # 从元数据中提取输入、输出和总token数，如果不存在则默认为0
            inputs_tokens = usage.get("input_tokens", 0)
            output_tokens = usage.get("output_tokens", 0)
            current_tokens = usage.get("total_tokens", 0)

            # 累加token统计
            total_input_tokens += inputs_tokens
            total_output_tokens += output_tokens
            total_tokens += current_tokens

            # 打印当前模型调用和token消耗情况
            print(
                f"模型调用了{model_calls}次，总共消耗了{total_tokens}个token，其中输入了{total_input_tokens}个token，输出了{total_output_tokens}个token"
            )

            # 如果消息包含工具调用，打印工具调用信息
            if msg.tool_calls:
                print(f"调用了工具：{msg.tool_calls}")

    print("\n========= Token 消耗总计 ==========")
    print(
        f"模型调用了{model_calls}次，总共消耗了{total_tokens}个token，其中输入了{total_input_tokens}个token，输出了{total_output_tokens}个token"
    )


# 实现流式输出
async def stream_response(user_query: str, session_id):
    """
    接收来自用户的需求，调用 agent 实现流式输出
    :param user_query: 用户的问题
    :param session_id: 会话id
    """
    agent = await get_agent()
    current_date = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
    cfg = {"configurable": {"thread_id": session_id}}
    async for chunk in agent.astream(
        {
            "messages": [
                SystemMessage(f"当前时间为：{current_date}"),
                HumanMessage(user_query),
            ]
        },
        config=cfg,
        stream_mode="messages",
    ):
        messages = chunk[0]
        if type(messages) == ToolMessage:
            continue
        # print(messages.content, end="", flush=True)
        payload_str = json.dumps(
            {"content": messages.content, "type": "token"}, ensure_ascii=False
        )
        yield f"data: {payload_str}\n\n"


if __name__ == "__main__":
    # asyncio.run(test_agent())
    # asyncio.run(stream_response("你们这有什么特色菜可推荐", "session_001"))
    asyncio.run(test_agent())