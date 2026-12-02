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


