"""
实现订餐的智能体开发：
1. 推荐特色菜:连接 MySQL 数据库
2. 偏好推荐：连接 Milvus 向量数据库，相似度检索
- 向量：
3. 预定
4. FAQ
5. 配送服务（拓展）
"""

import sys
import os
import pymysql
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langgraph.checkpoint.memory import InMemorySaver
from pathlib import Path
from dotenv import load_dotenv
from langchain.tools import tool
from langchain.messages import HumanMessage, AIMessage
from utils.milvus_utils import get_embedding, get_client

load_dotenv()
ROOT_PATH = Path(__file__).resolve().parent.parent  # 获取项目根目录
sys.path.insert(0, str(ROOT_PATH))

agent = None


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
        ann_field="vector",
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


def get_agent():
    global agent  # 引用全局变量,单例设计模式：singleton

    if agent is None:  # 全局变量目前为空，则创建该对象
        model = init_chat_model(
            model="openai:qwen3.7-flash",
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

        checkpointer = InMemorySaver()
        all_tools = [search_featured_dish, user_flavor_preference]
        agent = create_agent(
            model,
            tools=all_tools,
            system_prompt=system_prompt,
            checkpointer=checkpointer,
        )
    return agent


def test_agent():
    agent = get_agent()
    cfg = {"configurable": {"thread_id": "001"}}
    result = agent.invoke(
        {
            "messages": [HumanMessage("我喜欢吃川菜，请问你们餐厅有什么推荐吗")],
        },
        config=cfg,
    )
    print(result["messages"][-1].content)

    # 统计 Token 的消耗
    total_input_tokens = 0  # 输入的总token
    total_output_tokens = 0  # 输出的总token
    total_tokens = 0  # 总token=输入+输出
    model_calls = 0  # 模型调用的次数
    for msg in result["messages"]:
        if isinstance(msg, AIMessage):
            model_calls = model_calls + 1

            usage = msg.usage_metadata or {}
            inputs_tokens = usage.get("input_tokens", 0)
            output_tokens = usage.get("output_tokens", 0)
            current_tokens = usage.get("total_tokens", 0)

            total_input_tokens += inputs_tokens
            total_output_tokens += output_tokens
            total_tokens += current_tokens
            print(
                f"模型调用了{model_calls}次，总共消耗了{total_tokens}个token，其中输入了{total_input_tokens}个token，输出了{total_output_tokens}个token"
            )

            if msg.tool_calls:
                print(f"调用了工具：{msg.tool_calls}")

    print("\n========= Token 消耗总计 ==========")
    print(
        f"模型调用了{model_calls}次，总共消耗了{total_tokens}个token，其中输入了{total_input_tokens}个token，输出了{total_output_tokens}个token"
    )


if __name__ == "__main__":
    test_agent()
