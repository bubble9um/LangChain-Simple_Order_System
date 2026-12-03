import torch.cuda
import os
from langchain_huggingface import HuggingFaceEmbeddings
from pymilvus import MilvusClient
from dotenv import load_dotenv
from pathlib import Path

ROOT_PATH = Path(__file__).resolve().parent.parent

load_dotenv()


def get_embedding():
    model_name = str(ROOT_PATH / "models" / "bge-base-zh")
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
