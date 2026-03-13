# 大学生论坛系统

一个基于 Flask + PostgreSQL 开发的大学生论坛系统，支持用户发帖、评论、点赞、审核管理等功能。

## 功能特性

### 用户系统
- 用户注册/登录
- 头像上传（可选，不上传显示名字首字母）
- 个人资料编辑
- 登录日志记录

### 帖子系统
- 发布帖子（需审核）
- 评论功能
- 点赞/取消点赞
- 浏览记录
- 帖子状态：待审核、已通过、已拒绝、已撤回
- 草稿箱功能（自动保存 + 手动保存）

### 权限系统
- **普通用户**：浏览、发帖、评论、点赞
- **版主**：审核自己板块的帖子、查看审核日志
- **管理员**：管理所有板块、用户、查看所有日志

### 审核系统
- 待审核帖子列表
- 通过/拒绝操作
- 审核日志记录
- 撤回审核功能

### 日志系统
- 登录日志
- 浏览记录
- 审核日志
- 点赞记录

## 技术栈

- **Web 框架**: Flask 3.0
- **数据库**: PostgreSQL
- **ORM**: SQLAlchemy
- **用户认证**: Flask-Login
- **表单验证**: Flask-WTF

## 快速开始

### 1. 克隆项目

```bash
git clone <你的仓库地址>
cd university-forum
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置数据库

创建 PostgreSQL 数据库：

```sql
CREATE DATABASE university_forum;
```

复制并配置 `.env.example` 为 `.env`：

```bash
cp .env.example .env
```

编辑 `.env` 填入数据库配置：

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=university_forum
DB_USER=postgres
DB_PASSWORD=your_password

FLASK_CONFIG=development
SECRET_KEY=your-secret-key
```

### 4. 运行项目

```bash
python run.py
```

访问 http://localhost:5000

### 5. 创建管理员

首次运行后，使用以下方式创建管理员：

```python
# 在 Python 中执行
from app import db, create_app
from app.models import User

app = create_app()
with app.app_context():
    admin = User(username='admin', email='admin@example.com', role='admin')
    admin.set_password('admin123')
    db.session.add(admin)
    db.session.commit()
```

## 项目结构

```
university_forum/
├── app/
│   ├── models/          # 数据模型
│   │   ├── user.py      # 用户、板块、审核日志等
│   │   ├── post.py      # 帖子、评论
│   │   ├── draft.py     # 草稿
│   │   └── like.py     # 点赞
│   ├── routes/          # 路由
│   │   ├── auth.py      # 认证
│   │   ├── posts.py     # 帖子
│   │   └── admin.py     # 管理
│   ├── templates/       # 模板
│   └── static/         # 静态文件
├── config.py           # 配置
├── run.py              # 启动文件
└── requirements.txt    # 依赖
```

## 权限说明

### 用户角色
- **普通用户 (user)**：基础功能
- **版主 (moderator)**：需要分配板块权限
- **管理员 (admin)**：全部权限

### 版主权限
在"论坛设置"中可以给用户分配板块权限：
- `审核` - 可以审核帖子
- `日志` - 可以查看审核日志
- `板块` - 可以管理板块

## 生产环境部署

### 使用 Gunicorn

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 run:app
```

### 使用 Nginx + Gunicorn

1. 安装 Gunicorn
2. 配置 Nginx 反向代理
3. 使用 Systemd 管理 Gunicorn 进程

## 数据库表

- `users` - 用户
- `posts` - 帖子
- `comments` - 评论
- `boards` - 板块
- `board_moderators` - 板块版主关联
- `audit_logs` - 审核日志
- `post_views` - 浏览记录
- `post_likes` - 点赞记录
- `post_drafts` - 草稿
- `login_logs` - 登录日志

## 贡献

欢迎提交 Issue 和 Pull Request！

## 许可证

MIT License
