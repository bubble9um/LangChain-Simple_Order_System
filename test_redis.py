"""
在 Python 中操作 redis
"""

from redis import Redis
import os, re
from dotenv import load_dotenv
from difflib import SequenceMatcher

load_dotenv()

# 定义正则表达式，用于移除文本中的标点符号
_PUNCT_RE = re.compile(r"[\s,，。.!！？?;；:：'\"“”‘’（）()\[\]【】<>《》、/\\|_\-]+")


# 对文本进行清洗的函数：
def _normalize_text(text: str) -> str:
    return _PUNCT_RE.sub("", (text or "").strip())


def redis_command_demo1():
    """
    每需要执行一个命令时，都访问一次 Redis
    """

    client = Redis.from_url(os.getenv("REDIS_URL"))
    # 设置一个字符串类型的key，名称为 foo，值为 bar
    client.set("foo", "bar")  # 第一次:set

    # 获取foo的值
    print(client.get("foo"))  # 第二次：get

    # 设置一个哈希类型的key，名称为 user:1,值为{"name":"zhangsan","age":19}
    client.hset(
        "user:1",
        mapping={
            "name": "zhangsan",
            "age": 19,
        },
    )  # 第三次:hset

    # 获取 user:1 的值
    print(client.hgetall("user:1"))  # 第四次:hgetall


def redis_command_demo2():
    """
    将多个需要执行的命令“打包”在一起，批量执行命令
    """

    client = Redis.from_url(os.getenv("REDIS_URL"), decode_responses=True)

    # 构建“管道”
    pipeline = client.pipeline()

    # 设置一个字符串类型的key，名称为 foo，值为 bar
    pipeline.set(
        "foo", "bar"
    )  # 向 pipeline 中添加一个 set 命令，这时候命令不会立即执行

    # 获取foo的值
    pipeline.get("foo")

    # 设置一个哈希类型的key，名称为 user:1,值为{"name":"zhangsan","age":19}
    pipeline.hset(
        "user:1",
        mapping={
            "name": "zhangsan",
            "age": 19,
        },
    )

    # 获取 user:1 的值
    pipeline.hgetall("user:1")

    # 执行所有命令
    results = pipeline.execute()
    print(results)


def faq_search(query: str):
    """
    基于 Redis 实现“字符串”的相似度匹配
    :param query:
    :return:
    """
    # 将所有的 FAQ 查询出来
    client = Redis(host=os.getenv("REDIS_HOST"), decode_responses=True)
    faq_ids = client.smembers("faq_id")  # 获取所有faq的id
    full_keys = [f"faq:item:{id}" for id in faq_ids]  # 获取所有faq的key
    all_faqs = []
    for key in full_keys:
        item = client.hgetall(key)  # 获取faq的question
        all_faqs.append(item)
    # print(all_faqs)

    scores_list = []
    for faq in all_faqs:
        q = _normalize_text(query)
        f = _normalize_text(faq["question"])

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
        scores_list.append((score, faq))

    # 根据的分进行排序
    scores_list.sort(key=lambda x: x[0], reverse=True)
    limit = 2  # 只取得分最高的前2个
    print(scores_list[:limit])


if __name__ == "__main__":
    # redis_command_demo2()
    faq_search("什么")
