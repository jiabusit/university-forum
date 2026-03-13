# 大学生论坛

一个基于 Flask + PostgreSQL 的大学生论坛系统。

## 技术栈

- **Web 框架**: Flask 3.0
- **数据库**: PostgreSQL
- **ORM**: SQLAlchemy
- **用户认证**: Flask-Login

## 功能特性

- 用户注册/登录
- 发布帖子（支持分类）
- 评论功能
- 点赞功能
- 用户主页
- 帖子浏览统计

## 快速开始

### 1. 安装依赖

```bash
cd university_forum
pip install -r requirements.txt
```

### 2. 配置数据库

创建 PostgreSQL 数据库：

```sql
CREATE DATABASE university_forum;
```

复制并配置 `.env` 文件：

```bash
cp .env.example .env
# 编辑 .env 填入数据库配置
```

### 3. 运行项目

```bash
python run.py
```

访问 http://localhost:5000

## 项目结构

```
university_forum/
├── app/
│   ├── models/       # 数据模型
│   ├── routes/       # 路由
│   ├── templates/    # 模板
│   └── static/      # 静态文件
├── config.py        # 配置文件
├── run.py          # 启动文件
└── requirements.txt # 依赖
```
