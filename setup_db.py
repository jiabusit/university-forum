import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

# 连接 PostgreSQL
conn = psycopg2.connect(
    host='192.168.220.128',
    port='5432',
    user='postgres',
    password='postgres'
)
conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
cur = conn.cursor()

# 检查数据库是否存在
cur.execute("SELECT 1 FROM pg_database WHERE datname = 'university_forum'")
exists = cur.fetchone()

if not exists:
    print("创建数据库 university_forum...")
    cur.execute('CREATE DATABASE university_forum')
    print("数据库创建成功！")
else:
    print("数据库已存在")

cur.close()
conn.close()
