"""
SQLAlchemy 操作 MySQL 数据库
"""

from sqlalchemy import create_engine, text

engine = create_engine(
    "mysql+pymysql://root:123456@localhost:3306/menu?charset=utf8mb4"
)

with engine.connect() as conn:
    result = conn.execute(text("select * from menu_items"))
    print(result)
