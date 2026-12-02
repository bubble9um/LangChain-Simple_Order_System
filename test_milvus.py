"""
学习如何使用 Milvus 进行向量的存储和检索
1. 生成向量：需要使用向量模型，可以使用 在线模型 或 开源模型
2. 存储向量
3. 检索向量
"""

import os
import torch.cuda
from langchain_huggingface import HuggingFaceEmbeddings
from pymilvus import MilvusClient, DataType


def get_embedding():
    model_name = "./models/bge-base-zh"
    model_kwargs = {"device": "cuda" if torch.cuda.is_available() else "cpu"}
    encode_kwargs = {"normalize_embeddings": True}  # 是否对向量进行归一化
    return HuggingFaceEmbeddings(
        model_name=model_name,
        model_kwargs=model_kwargs,
        encode_kwargs=encode_kwargs,
    )


def insert_data():
    # 1.生成向量
    documents = [
        "你好",
        "hello world",
        "你好世界",
        "hello milvus",
        "hello langchain",
        "你好langchain",
    ]
    embeddings = get_embedding()
    vectors = embeddings.embed_documents(documents)  # 将文本转为向量

    # 2.创建集合
    client = MilvusClient(uri=os.getenv("MILVUS_URL"), token=os.getenv("MILVUS_TOKEN"))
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
            dim=os.getenv("MIVLUS_DIMENSION"),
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
