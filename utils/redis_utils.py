import os
from redis import Redis
from dotenv import load_dotenv

load_dotenv()


def get_redis_client():
    client = Redis(host=os.getenv("REDIS_HOST"), decode_responses=True)
    return client
