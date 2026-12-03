"""
学习如何使用 Milvus 进行向量的存储和检索
1. 生成向量：需要使用向量模型，可以使用 在线模型 或 开源模型
2. 存储向量：client.insert(collection_name,data)
3. 检索向量：client.search(collection_name,data,anns_field,output_fields,limit)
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


def get_client():
    client = MilvusClient(uri=os.getenv("MILVUS_URL"), token=os.getenv("MILVUS_TOKEN"))
    return client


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


def search_data(query):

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

    """result返回的内容如下
        data = [
            [
                {
                    "id": 470863376025131582,
                    "distance": 1.0,
                    "entity": {"text": "hello world"},
                },
                {
                    "id": 470863376025131583,
                    "distance": 0.6321512460708618,
                    "entity": {"text": "你好世界"},
                },
            ]
        ]
        """

    # 解析结果
    if result:
        all_result = result[0]
        final_result = []
        for item in all_result:
            distance = item["distance"]
            if distance > 0.7:
                final_result.append(item["entity"]["text"])
                return final_result
    else:
        return "没有查到相关内容"


if __name__ == "__main__":
    # insert_data()
    result = search_data("hello world")
    print(result)
