"""
将agent能力以接口的方式提供给前端调用
- FastAPI：提供后端接口
"""

from fastapi import FastAPI
from starlette.responses import StreamingResponse
from agent.langchain_assistant import stream_response
from pydantic import BaseModel, Field

app = FastAPI()


class ChatRequest(BaseModel):
    query: str = Field(..., description="用户输入的问题")


@app.post("/chat")
def chat_endpoint(request: ChatRequest):
    session_id = "00001"
    return StreamingResponse(
        stream_response(user_query=request.query, session_id=session_id)
    )
