"""SQLite 调用日志：记录每次提问的 prompt / 耗时 / token。

这个文件的数据就是 D20 "eval 报告" 的原料——简历上"token 成本降低 X%"
的数字全从这张表里来。SQL 语法今天用到什么程度就行，计划对 SQL 的要求
就是"会建表查表"。
"""

import sqlite3
import time
from pathlib import Path

# 数据库文件放在项目根目录（app/ 的上一级）
DB_PATH = Path(__file__).parent.parent / "app.db"


def init_db():
    """建表（如果已存在则不重复建）。
    表名 call_logs，字段：
        id              INTEGER 主键自增
        question        TEXT    用户问题
        duration_ms     INTEGER 耗时（毫秒）
        prompt_tokens   INTEGER 输入 token 数
        completion_tokens INTEGER 输出 token 数
        created_at      REAL    时间戳（time.time()）
    提示：sqlite3.connect(DB_PATH) 拿到连接；
          conn.execute("CREATE TABLE IF NOT EXISTS ...") 执行 SQL；
          conn.commit() 提交；conn.close() 关闭。
    """
    conn = sqlite3.connect(DB_PATH)
    conn.execute('''CREATE TABLE IF NOT EXISTS call_logs
    (id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT,
    duration_ms INTEGER,
    prompt_tokens INTEGER,
    completion_tokens INTEGER,
    created_at REAL)''')
    conn.commit()
    conn.close()

def log_call(question: str, duration_ms: int, prompt_tokens: int, completion_tokens: int):
    """插入一条调用日志。
    INSERT INTO call_logs (question, duration_ms, prompt_tokens,
          completion_tokens, created_at) VALUES (?, ?, ?, ?, ?)
          参数用元组传入，别用字符串拼接（防止 SQL 注入，面试会问）。
    """
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT INTO call_logs (question, duration_ms, prompt_tokens,completion_tokens, created_at) VALUES (?, ?, ?, ?, ?)",(question, duration_ms, prompt_tokens, completion_tokens, time.time()))
    conn.commit()
    conn.close()
