"""
将后端接口以服务的方式运行
"""

import uvicorn  # 是 ASGI 服务器，用于运行FastAPI应用

if __name__ == "__main__":
    # api 目录下有个 main.py 文件，app是 main.py 文件中定义的FastAPI实例
    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=True)
