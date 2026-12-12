## 一、UV环境介绍
官方网址：https://docs.astral.sh/uv/
> - uv:快速的、统一的Python项目管理器：快（Rust编写）、包管理、虚拟环境、Python版本都集成在一起
> - pip: Python官方的标准包安装器：慢（依赖解析），仅包安装
> - conda: 跨语言、数据科学导向的环境管理器：较慢，环境与包管理，还可以处理非Python依赖 

在Windows环境中安装uv：
```shell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

UV常见的命令：
```shell

uv venv --python 3.12 # 创建虚拟环境并指定python版本
#uv init 项目名   # 通过uv创建一个空项目
uv init # 初始化项目，会自动创建一个pyproject.toml文件
uv add langchain # 添加langchain的依赖
uv add langchain-openai # 添加多个依赖
uv add langchain-deepseek # 添加多个依赖
#uv add langchain,langchain-openai,langchain-deepseek
uv remove langchain-deepseek # 移除依赖

# uv add|remove 包：会自动管理当前项目依赖包的内容，对应的pyproject.toml文件和uv.lock会自动更新,并将包装入虚拟环境中。
如果手动修改了pyproject.toml文件中的内容，如果需要反应到项目环境中则需要同步一下：uv sync

uv run python文件：运行python

# uv可以和pip结合，但是慎用！
# uv pip install langchain-deepseek # pyproject.toml文件是不会自动记录的
# uv pip uninstall langchain-deepseek

```
## 二、Milvus向量数据库
官方网址：https://milvus.io/zh

Milvus 原厂团队打造的生产级向量数据库（Vector Database）与向量湖库方案（Vector Lakebase）：能提供千亿级规模低延迟实时检索，同时以湖原生架构支持批量分析、多模态数据治理与开放格式兼容。

> 特点介绍：
> - 百亿级别的向量数据，保持毫秒级的查询延迟
> - 计算和存储分离
> - 内部由多个独立的微服务组件构成：Proxy、Query Node、Data Node、Index Node,独立或方便水平扩容
> - 支持混合检索

Mivlus的数据模型是层级嵌套的：Database -> Collection -> Partition -> Segment -> Field -> Row
- Collection集合，等价于关系数据库中的“表”，每个Collection必须定义Schema,至少包含一个主键字段和一个向量字段，还可以包含多个
- Partition分区，Collection内部的逻辑子单元，用于按规则缩小检索时的扫描范围。在小量数据的情况下可以不使用
- Segment段，物理存储和索引构建的最小单元，数据先写入内存段，满足阈值后持久化为磁盘段。
  Database == 数据库  
  Collection == 表
  Row == 行
  Field == 列

> 什么是度量？
度量（metric）仅仅是一个函数，它接受两个向量作为输入，并返回一个数值，该数值表示这两个向量有多相似（或多不同）。向量搜索的核心在于“找出与我的查询匹配度量分数最高的 K 个向量”。 其他一切——索引、聚类、图——都只是为了避免对数据库中的每个向量都计算该分数而进行的辅助管理。
您选择的度量标准决定了“相似”在您的数据中的含义。两个嵌入向量在某种度量标准下可能“接近”，而在另一种度量标准下却可能“遥远”——数据相同，结果却不同。这就是为什么必须在构建索引之前就做出这一选择。

三种常用的相似度度量:
- L2 (欧几里得)：直线距离。数值越低越好。当方向和大小都重要时使用——例如图像嵌入、地理坐标、原始传感器读数。这是大多数计算机视觉模型的默认设置。
- 余弦值：向量之间的夹角，不考虑长度。数值越高越好。仅当方向重要时使用——例如文本嵌入（BERT 、OpenAI 等），以及向量“流行度”不应占据主导地位的推荐系统。
- 内积（IP ）：点积，同时考虑向量对齐度和模长。数值越高越好。应与明确针对IP （DPR ，许多检索模型）进行归一化的模型配合使用。当向量长度为单位长度时，其数学意义与余弦值完全相同。

两条实用规则:
- 将度量标准与模型相匹配。嵌入模型是在特定度量标准下训练的。在搜索时使用不同的度量标准会悄无声息地破坏你的召回率。选择前请检查模型卡片。
- 保持一致性。集合中的所有向量必须使用相同的度量标准。不得在单个索引中混合使用不同度量标准，且无法对不同度量标准下的评分进行有意义的比较。


## 三、Agent的观测平台
langsmith

## 四、SQLALchemy操作MySQL数据库
SQLALchemy也是python中操作mysql数据库的框架，支持直接使用SQL，也支持ORM(对象关系映射)方式操作数据库

```uv add sqlalchemy pymysql```

> 连接的字符串格式：数据库类型+驱动://用户名:密码@IP地址:端口号/数据库名称?charset=utf8mb4
engine = create_engine(
    "mysql+pymysql://root:123456@localhost:3306/menu?charset=utf8mb4",
)


## 五、Redis
中文参考地址：https://redis.com.cn/tutorial.html

Redis 是开源的内存数据结构服务器，可用作缓存、数据库和消息中间件。它将数据保存在内存中，并提供持久化、复制、哨兵和集群等能力，适合需要低延迟读写、灵活数据结构或实时消息处理的场景。

Redis 可以用来做什么
常见用途包括：
- 缓存：保存数据库查询结果、页面片段或计算结果，并通过过期时间控制缓存生命周期。
- 会话与临时状态：存储登录会话、验证码和短期令牌。
- 计数与限流：利用 INCR、EXPIRE 等命令实现计数器、访问频率限制和配额控制。
- 排行榜与范围查询：使用有序集合按分数排序和检索。
- 任务与事件处理：使用列表、Stream 或发布订阅传递任务和事件。不同方案的持久性、确认机制和消费语义不同，需要按业务要求选择。

支持的数据类型
Redis 支持多种数据类型，每种类型都有对应的专用命令：
- 字符串（String）：保存字节序列，也可用于计数器和位操作。 set name zhangsan
- 哈希（Hash）：保存字段与值的映射，适合表示对象属性。 hset user name zhangsan age 18  == user={name:"zhangsan", "age":18}
- 列表（List）：按插入顺序保存元素，支持两端操作和阻塞读取。 lpush user zhangsan lpush user lisi
- 集合（Set）：保存不重复成员，支持交集、并集和差集。 sadd user zhangsan sadd user lisi
- 有序集合（Sorted Set）：为成员关联分数，支持排名和范围查询。 zadd user 1 zhangsan zadd user 2 lisi

