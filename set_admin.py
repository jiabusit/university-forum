import psycopg2

conn = psycopg2.connect(
    host='192.168.220.128',
    port='5432',
    user='postgres',
    password='postgres',
    database='university_forum'
)
cur = conn.cursor()

# 检查 admin 用户是否存在
cur.execute("SELECT id, username, role FROM users WHERE username = 'admin'")
user = cur.fetchone()

if user:
    cur.execute("UPDATE users SET role = 'admin' WHERE username = 'admin'")
    print(f"User {user[1]} updated to admin")
else:
    print("Admin user not found, creating...")
    # 创建 admin 用户（需要先有密码hash）
    from werkzeug.security import generate_password_hash
    password_hash = generate_password_hash('adminjia')
    cur.execute(
        "INSERT INTO users (username, email, password_hash, school, role) VALUES (%s, %s, %s, %s, %s)",
        ('admin', 'admin@example.com', password_hash, 'Admin School', 'admin')
    )
    print("Admin user created")

conn.commit()
cur.close()
conn.close()

print("Done!")
