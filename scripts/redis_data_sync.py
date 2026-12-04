"""
将常见的FAQ问题同步到Redis数据库中
"""

import sys, asyncio, json
from typing import List, Dict, Optional, Tuple
from pathlib import Path
from redis.asyncio import Redis
from utils.redis_utils import get_redis_client

ROOT_PATH = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_PATH))

FAQ_ITEMS: List[Dict[str, str]] = [
    {
        "id": "business_hours",
        "question": "营业时间是什么时候？",
        "answer": "我们的营业时间是每天早9点至晚10点。",
    },
    {"id": "address", "question": "位置在哪里？", "answer": "我们位于上海人民广场。"},
    {
        "id": "phone",
        "question": "联系方式是什么？",
        "answer": "您可以添加官方微信 shanghai_123，或拨打电话 021-11111111。",
    },
    {
        "id": "parking",
        "question": "停车方便吗？",
        "answer": "可优先使用附近公共停车场或路边划线车位；车位实时情况建议电话确认：021-11111111。",
    },
    {
        "id": "promotion",
        "question": "有什么优惠活动？",
        "answer": "优惠活动：单次消费满200九折，满500八折。",
    },
]
# 在 redis 中存储所有 FAQ问题的 ID，采用集合类型set,key 为 faq_ids:[bussiness_hours,address,phone,parking,promotino]
# 存储每个 FAQ 的详细内容，采用 hash结构：hset("faq:item:faq_id",mapping={"id":"...","question":"...","answer":"..."})


def faq_data_to_redis():
    client = get_redis_client()
    pipeline = client.pipeline()

    for item in FAQ_ITEMS:
        faq_id = item["id"]
        pipeline.sadd("faq_id", faq_id)
        pipeline.hset(f"faq:item:{faq_id}", mapping=item)
    pipeline.execute()
    print("FAQ数据同步到Redis完成")


if __name__ == "__main__":
    faq_data_to_redis()
