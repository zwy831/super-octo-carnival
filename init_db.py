from db_config import get_conn, DB_PATH

def init_database():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute('''
    CREATE TABLE IF NOT EXISTS user (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password TEXT NOT NULL,
        create_time DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    cur.execute('''
    CREATE TABLE IF NOT EXISTS consume (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        amount REAL NOT NULL,
        category TEXT NOT NULL,
        platform TEXT NOT NULL,
        consume_time DATETIME NOT NULL,
        mood TEXT NOT NULL,
        remark TEXT,
        FOREIGN KEY (user_id) REFERENCES user(id)
    )
    ''')

    conn.commit()
    conn.close()
    print("✅ 数据库和数据表创建成功！")
    print("   位置：", DB_PATH)


# 这一行很关键！用来运行函数
if __name__ == "__main__":
    init_database()
