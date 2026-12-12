"""
将agent能力以接口的方式提供给前端调用
- FastAPI：提供后端接口
"""

from difflib import SequenceMatcher
from functools import lru_cache
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pymysql.cursors import DictCursor
from starlette.responses import StreamingResponse
from agent.langchain_assistant import stream_response
from pydantic import BaseModel, Field
from utils.gaode_utils import compare_distance, get_location
from utils.redis_utils import get_redis_client
import re, pymysql, os
from dotenv import load_dotenv
from typing import List

load_dotenv()
app = FastAPI()

# 定义正则表达式，用于移除文本中的标点符号
_PUNCT_RE = re.compile(r"[\s,，。.!！？?;；:：'\"“”‘’（）()\[\]【】<>《》、/\\|_\-]+")

# 餐厅(配送起点)地址
RESTAURANT_ADDRESS = "上海市黄浦区人民广场中财国际"


# 对文本进行清洗的函数：
def _normalize_text(text: str) -> str:
    return _PUNCT_RE.sub("", (text or "").strip())


class ChatRequest(BaseModel):
    query: str = Field(..., description="用户输入的问题")


# 配送入参格式
class DeliveryRequest(BaseModel):
    travel_mode: str = Field(..., description="出行方式：1-骑行 2-驾车 3-直线距离")
    address: str = Field(..., description="配送地址")


# 配送响应格式
class DeliveryResponse(BaseModel):
    success: bool = Field(..., description="是否成功")
    address: str = Field(..., description="配送地址")
    distance_km: float = Field(..., description="配送距离（公里）")
    duration_min: int = Field(..., description="配送时间（分钟）")
    in_range: bool = Field(..., description="是否在配送范围内")
    travel_mode: str = Field(..., description="配送方式：骑行/驾车/直线")
    message: str = Field(..., description="响应消息:是否在配送范围内")


# 菜单
class MenuItem(BaseModel):
    id: int
    dish_name: str
    price: float
    formatted_price: str
    description: str
    category: str
    spice_level: int
    spice_text: str
    flavor: str
    main_ingredients: str
    cooking_method: str
    is_vegetarian: bool
    allergens: str
    is_available: bool


# FAQ响应格式
class FaqResponse(BaseModel):
    success: bool = Field(..., description="是否成功")
    query: str = Field(..., description="用户输入的问题")
    suggestions: list = Field(..., description="FAQ建议列表")


# 预定响应格式
class ReservationResponse(BaseModel):
    success: bool = Field(..., description="是否成功")
    reservations: list = Field(..., description="预定列表")


# 菜单响应格式
class MenuResponse(BaseModel):
    success: bool = Field(..., description="是否成功")
    menu_items: List[MenuItem] = Field(..., description="菜单列表")
    count: int = Field(..., description="菜品数")
    message: str = Field(..., description="响应消息")


@app.post("/chat")
def chat_endpoint(request: ChatRequest):
    session_id = "00001"
    return StreamingResponse(
        stream_response(user_query=request.query, session_id=session_id)
    )


# 获取所有faq
def get_all_faqs():
    client = get_redis_client()
    faq_ids = client.smembers("faq_id")  # 获取所有faq的id
    full_keys = [f"faq:item:{id}" for id in faq_ids]  # 获取所有faq的key
    all_faqs = []
    for key in full_keys:
        item = client.hgetall(key)  # 获取faq的question
        all_faqs.append(item)
    return all_faqs


# 获取相似度分数
def get_similar_faq(query: str, faq_question: str):
    q = _normalize_text(query)
    f = _normalize_text(faq_question["question"])

    # 1. 计算顺序有多少是一致的
    r1 = SequenceMatcher(None, q, f).ratio()

    # 2. 计算字符有多少是一样的
    a = set(list(q))
    b = set(list(f))
    r2 = len(a.intersection(b)) / len(a.union(b))

    # 3. 计算是否存在包含关系
    b = 0
    if q in f or f in q:
        b = 0.5
    score = r1 * 0.6 + r2 * 0.4 + b
    return score


# 提供FAQ查询结构
@app.get(
    "/faq/suggest", response_model=FaqResponse
)  # response_model表示当前接口返回的数据类型
def faq_endpoint(query: str, limit: int):
    # 先将所有FAQ查询出来
    all_faqs = get_all_faqs()

    scores_list = []
    for faq in all_faqs:
        score = get_similar_faq(query, faq)
        scores_list.append((score, faq))

    # 根据的分进行排序
    scores_list.sort(key=lambda x: x[0], reverse=True)
    top_faq = scores_list[:limit]

    return FaqResponse(
        success=True, query=query, suggestions=[faq for _, faq in top_faq]
    )


@app.get("/reservation/list", response_model=ReservationResponse)
def reservation_endpoint(limit: int = 1):
    """
    获取预定信息
    :param limit:
    """
    with pymysql.connect(
        host=os.getenv("MYSQL_HOST"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DATABASE"),
        charset=os.getenv("MYSQL_CHARSET"),
        port=int(os.getenv("MYSQL_PORT")),
    ) as conn:
        with conn.cursor(DictCursor) as cursor:
            cursor.execute("""
                          SELECT
                               id,
                               num_people,
                               num_children,
                               arrival_time,
                               seat_preference,
                               main_dish_preference,
                               other_comments
                           FROM menu.reservation_order
                          """)
            result = cursor.fetchall()
        return ReservationResponse(success=True, reservations=result[:limit])


@app.get("/menu/list", response_model=MenuResponse)
def menu_endpoint():
    """
    获取菜单信息
    :return:
    """
    with pymysql.connect(
        host=os.getenv("MYSQL_HOST"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DATABASE"),
        charset=os.getenv("MYSQL_CHARSET"),
        port=int(os.getenv("MYSQL_PORT")),
    ) as conn:
        with conn.cursor(DictCursor) as cursor:
            cursor.execute("""
                           SELECT 
                               id,
                               dish_name,
                               price, 
                               description,
                               category,
                               spice_level,
                               flavor,
                               main_ingredients,
                               cooking_method,
                               is_vegetarian,
                               allergens,
                               is_available
                           FROM menu.menu_items 
                           WHERE is_available = 1
                           """)
            results = cursor.fetchall()
            item_list = []
            for result in results:
                spice_levels = {0: "不辣", 1: "微辣", 2: "中辣", 3: "重辣"}
                spice_text = spice_levels.get(result["spice_level"], "未知")
                item = MenuItem(
                    id=result["id"],
                    dish_name=result["dish_name"],
                    price=result["price"],
                    formatted_price=f"¥{result['price']:.2f}",
                    description=result["description"],
                    category=result["category"],
                    spice_level=result["spice_level"],
                    spice_text=spice_text,
                    flavor=result["flavor"],
                    main_ingredients=result["main_ingredients"],
                    cooking_method=result["cooking_method"],
                    is_vegetarian=result["is_vegetarian"],
                    allergens=result["allergens"],
                    is_available=result["is_available"],
                )
                item_list.append(item)

        return MenuResponse(
            success=True, menu_items=item_list, count=len(item_list), message="success"
        )


@lru_cache(maxsize=1)
def get_restaurant_location():
    """获取餐厅(配送起点)的经纬度，进程内只解析一次"""
    return get_location(RESTAURANT_ADDRESS)


@app.post("/api/delivery", response_model=DeliveryResponse)
def delivery_endpoint(request: DeliveryRequest):
    """
    获取配送信息
    :param request: 配送地址、出行方式(1-骑行 2-驾车 3-直线距离)
    :return: 配送信息
    """
    try:
        start = get_restaurant_location()  # 餐厅(配送起点)经纬度
        end = get_location(request.address)  # 配送地址经纬度
        return compare_distance(start, end, request.address, request.travel_mode)
    except Exception:
        return JSONResponse({"success": False, "message": "地址无法解析，请重新输入"})
