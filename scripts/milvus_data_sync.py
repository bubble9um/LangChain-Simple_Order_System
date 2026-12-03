"""
实现菜品数据同步：将 MySQL数据库中的菜品数据向量化后存入向量数据库
"""

############
import sys
from pathlib import Path

ROOT_PATH = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_PATH))  # 将项目根目录添加到环境变量中
############

import pymysql
from pymilvus import MilvusClient, DataType
from utils.milvus_utils import get_client, get_embedding
import os
from dotenv import load_dotenv
from pymysql.cursors import DictCursor

load_dotenv()


def insert_data():
    # 1.生成向量

    # 从MySQL中获取菜品数据
    with pymysql.connect(
        host=os.getenv("MYSQL_HOST"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DATABASE"),
        charset=os.getenv("MYSQL_CHARSET"),
        port=int(os.getenv("MYSQL_PORT")),
    ) as conn:
        with conn.cursor(DictCursor) as cursor:  # 获取字典类型数据
            cursor.execute("""
                           SELECT 
                                concat(
                               '菜品名称：',ifnull(dish_name,''),';',
                               '价格：',ifnull(price,''), ';',
                               '菜品介绍：',ifnull(description,''),';',
                               '菜品分类：',ifnull(category,'') ,';',
                               '麻辣等级(0-不辣，1-微辣，2-中辣，3-重辣)：',ifnull(spice_level,'') ,';',
                               '口味：',ifnull(flavor,'') ,';'
                            ) as text
                           FROM menu.menu_items
                           """)
            all_rows = cursor.fetchall()
            documents = [row["text"] for row in all_rows]

    embeddings = get_embedding()
    vectors = embeddings.embed_documents(documents)  # 将文本转为向量

    # 2.创建集合
    client = get_client()
    collection_name = os.getenv("MILVUS_COLLECTION")

    # 判断集合是否存在，如果存在则删除
    if client.has_collection(collection_name):
        client.drop_collection(collection_name)

    # 定义集合结构
    schema = (
        MilvusClient.create_schema(auto_id=True)
        .add_field(field_name="id", datatype=DataType.INT64, is_primary=True)
        .add_field(
            field_name="vector",
            datatype=DataType.FLOAT_VECTOR,
            dim=int(os.getenv("MILVUS_DIMENSION")),
        )
        .add_field(field_name="text", datatype=DataType.VARCHAR, max_length=1000)
    )

    # 定义索引类型
    index_params = MilvusClient.prepare_index_params()
    index_params.add_index(
        field_name="vector",
        index_type="HNSW",
        metric_type="IP",
    )

    # 创建集合
    client.create_collection(
        collection_name=collection_name,
        schema=schema,
        index_params=index_params,
    )

    # 3. 插入数据
    data_to_insert = [
        {"vector": vector, "text": document}
        for vector, document in zip(vectors, documents)
    ]
    result = client.insert(
        collection_name=collection_name,
        data=data_to_insert,
    )
    print(result)


if __name__ == "__main__":
    insert_data()
