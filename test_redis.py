"""
在 Python 中操作 redis
"""

from redis import Redis
import os
from dotenv import load_dotenv

load_dotenv()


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


if __name__ == "__main__":
    redis_command_demo2()
