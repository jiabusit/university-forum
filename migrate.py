import psycopg2

# 连接数据库
conn = psycopg2.connect(
    host='192.168.220.128',
    port='5432',
    user='postgres',
    password='postgres',
    database='university_forum'
)
conn.set_isolation_level(0)  # 自动提交
cur = conn.cursor()

# 检查 users 表结构
cur.execute("SELECT column_name FROM information_schema.columns WHERE table_name = 'users'")
columns = [col[0] for col in cur.fetchall()]
print("Current users table columns:", columns)

# 添加缺失的字段
if 'role' not in columns:
    cur.execute("ALTER TABLE users ADD COLUMN role VARCHAR(20) DEFAULT 'user'")
    print("Added role column")

if 'is_active' not in columns:
    cur.execute("ALTER TABLE users ADD COLUMN is_active BOOLEAN DEFAULT TRUE")
    print("Added is_active column")

# 检查并创建 boards 表
cur.execute("SELECT table_name FROM information_schema.tables WHERE table_name = 'boards'")
if not cur.fetchone():
    cur.execute("""
        CREATE TABLE boards (
            id SERIAL PRIMARY KEY,
            name VARCHAR(50) UNIQUE NOT NULL,
            description VARCHAR(200),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            posts_count INTEGER DEFAULT 0
        )
    """)
    print("Created boards table")
else:
    print("boards table already exists")

# 插入默认板块
cur.execute("SELECT COUNT(*) FROM boards")
if cur.fetchone()[0] == 0:
    boards = [
        ('综合', '综合讨论区'),
        ('学习', '学习交流'),
        ('生活', '生活分享'),
        ('职业', '职业发展'),
        ('失物招领', '失物招领信息'),
    ]
    for name, desc in boards:
        cur.execute("INSERT INTO boards (name, description) VALUES (%s, %s)", (name, desc))
    print("Inserted default boards")

# 检查并创建 board_moderators 表
cur.execute("SELECT table_name FROM information_schema.tables WHERE table_name = 'board_moderators'")
if not cur.fetchone():
    cur.execute("""
        CREATE TABLE board_moderators (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL,
            board_id INTEGER NOT NULL,
            appointed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, board_id),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (board_id) REFERENCES boards(id) ON DELETE CASCADE
        )
    """)
    print("Created board_moderators table")

# 检查 posts 表结构
cur.execute("SELECT column_name FROM information_schema.columns WHERE table_name = 'posts'")
post_cols = [col[0] for col in cur.fetchall()]
print("Current posts table columns:", post_cols)

if 'board_id' not in post_cols:
    cur.execute("ALTER TABLE posts ADD COLUMN board_id INTEGER DEFAULT 1")
    print("Added board_id column to posts")

if 'status' not in post_cols:
    cur.execute("ALTER TABLE posts ADD COLUMN status VARCHAR(20) DEFAULT 'pending'")
    print("Added status column to posts")

if 'reviewed_by' not in post_cols:
    cur.execute("ALTER TABLE posts ADD COLUMN reviewed_by INTEGER")
    print("Added reviewed_by column to posts")

if 'reviewed_at' not in post_cols:
    cur.execute("ALTER TABLE posts ADD COLUMN reviewed_at TIMESTAMP")
    print("Added reviewed_at column to posts")

if 'reject_reason' not in post_cols:
    cur.execute("ALTER TABLE posts ADD COLUMN reject_reason VARCHAR(500)")
    print("Added reject_reason column to posts")

# 检查 comments 表结构
cur.execute("SELECT column_name FROM information_schema.columns WHERE table_name = 'comments'")
comment_cols = [col[0] for col in cur.fetchall()]

if 'status' not in comment_cols:
    cur.execute("ALTER TABLE comments ADD COLUMN status VARCHAR(20) DEFAULT 'approved'")
    print("Added status column to comments")

# 检查并创建 audit_logs 表
cur.execute("SELECT table_name FROM information_schema.tables WHERE table_name = 'audit_logs'")
if not cur.fetchone():
    cur.execute("""
        CREATE TABLE audit_logs (
            id SERIAL PRIMARY KEY,
            action VARCHAR(50) NOT NULL,
            target_type VARCHAR(20) NOT NULL,
            target_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            details TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)
    print("Created audit_logs table")

cur.close()
conn.close()

print("\nDone!")
