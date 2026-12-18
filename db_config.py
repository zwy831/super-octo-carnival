# -*- coding: utf-8 -*-
"""
数据库统一入口
------------------------------------------------
原来各个模块都写 sqlite3.connect("consume.db")，这是相对【当前工作目录】找文件。
在根目录启动和在 buget_warn 里启动，会连到两个不同的 consume.db，导致
"注册成功却查不到数据"这种假 bug。

现在统一成：永远指向 buget_warn 目录下的 consume.db，不管从哪启动都一样。
"""

import os
import sqlite3

# 当前文件所在目录（buget_warn），不受启动位置影响
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "consume.db")


def get_conn():
    """获取数据库连接（自动开启外键约束）"""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


if __name__ == "__main__":
    print("数据库路径：", DB_PATH)
    print("文件是否存在：", os.path.exists(DB_PATH))
