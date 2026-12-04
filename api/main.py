"""
将agent能力以接口的方式提供给前端调用
- FastAPI：提供后端接口
"""

from difflib import SequenceMatcher
from fastapi import FastAPI
from pymysql.cursors import DictCursor
from starlette.responses import StreamingResponse
from agent.langchain_assistant import stream_response
from pydantic import BaseModel, Field
from utils.redis_utils import get_redis_client
import re, pymysql, os
from dotenv import load_dotenv

load_dotenv()
app = FastAPI()

# 定义正则表达式，用于移除文本中的标点符号
_PUNCT_RE = re.compile(r"[\s,，。.!！？?;；:：'\"“”‘’（）()\[\]【】<>《》、/\\|_\-]+")


# 对文本进行清洗的函数：
def _normalize_text(text: str) -> str:
    return _PUNCT_RE.sub("", (text or "").strip())


class ChatRequest(BaseModel):
    query: str = Field(..., description="用户输入的问题")


# FAQ格式
class FaqResponse(BaseModel):
    success: bool = Field(..., description="是否成功")
    query: str = Field(..., description="用户输入的问题")
    suggestions: list = Field(..., description="FAQ建议列表")


# 预定格式
class ReservationResponse(BaseModel):
    success: bool = Field(..., description="是否成功")
    reservations: list = Field(..., description="预定列表")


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
