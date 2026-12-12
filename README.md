# 项目介绍

## 1.1 项目说明

本项目使用 LangChain 构建一个简易的智能点餐 Agent ，该 Agent 为用户解决如下问题：
- 基于FAQ回答常见/静态问题；
- 基于用户口味进行菜品推荐；
- 调用高德MCP进行配送范围、导航查询
- 用户预定餐厅信息写入数据库

## 1.2 项目结构

<details>
<summary>点击展开完整项目结构</summary>

```text
OderSystem/
├── agent/                          # Agent 构建代码
│   ├── langchain_assistant.py      # ⭐ 构建 Agent 的主入口
│   ├── milvus_data_sync.py         # Milvus 向量数据同步
│   ├── redis_data_sync.py          # Redis 缓存数据同步
│   └── prompt/
│       └── system_prompt.txt       # 系统提示词
├── api/
│   └── main.py                     # ⭐ 全部 API 接口定义
├── configs/
│   └── config.py                   # 项目配置常量
├── models/                         # 嵌入模型目录
├── ui/                             # 前端代码
├── menu.sql                        # 菜单初始化数据
├── pyproject.toml                  # 项目元数据与依赖声明
├── uv.lock                         # uv 依赖锁文件
├── run.py                          # ⭐ 后端服务启动入口
├── .env                            # 环境变量
├── .gitignore                      # Git 忽略规则
└── .venv/                          # 虚拟环境
```

</details>

## 1.3 前端启动入口

前端启动前，需要保证在Windows当中已安装了Node.js运行环境。

安装完成后，进入到前端ui目录下面，通过如下命令，即可启动前端脚本：
```
start.bat
```

## 1.4 后端启动入口

在项目根目录下面，通过以下命令启动：
```python
uv run python run.py
```
