from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from app import db, login_manager

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256))
    school = db.Column(db.String(100))  # 学校
    major = db.Column(db.String(100))    # 专业
    avatar = db.Column(db.String(200), default='/static/default-avatar.png')
    bio = db.Column(db.Text)            # 个人简介
    role = db.Column(db.String(20), default='user')  # user, moderator, admin
    is_active = db.Column(db.Boolean, default=True)   # 用户是否激活
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 关系 - 使用 foreign_keys 明确指定外键
    posts = db.relationship('Post', backref='author', lazy='dynamic', foreign_keys='Post.user_id')
    comments = db.relationship('Comment', backref='author', lazy='dynamic', foreign_keys='Comment.user_id')
    
    # 版主管理的板块
    managed_boards = db.relationship('BoardModerator', backref='user', lazy='dynamic')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        return self.role == 'admin'
    
    def is_moderator(self):
        return self.role in ['moderator', 'admin']
    
    def can_moderate(self, board_id):
        """检查用户是否可以管理某个板块"""
        if self.is_admin():
            return True
        return BoardModerator.query.filter_by(user_id=self.id, board_id=board_id).first() is not None
    
    def get_initials(self):
        """获取用户名的首字母"""
        if len(self.username) >= 2:
            return self.username[:2].upper()
        return self.username.upper()
    
    def __repr__(self):
        return f'<User {self.username}>'


class Board(db.Model):
    """论坛板块"""
    __tablename__ = 'boards'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False, unique=True)
    description = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    posts_count = db.Column(db.Integer, default=0)
    
    # 关系
    posts = db.relationship('Post', backref='board', lazy='dynamic')
    
    def __repr__(self):
        return f'<Board {self.name}>'


class BoardModerator(db.Model):
    """板块版主关联表"""
    __tablename__ = 'board_moderators'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    board_id = db.Column(db.Integer, db.ForeignKey('boards.id'), nullable=False)
    appointed_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (db.UniqueConstraint('user_id', 'board_id', name='unique_user_board'),)
    
    def __repr__(self):
        return f'<BoardModerator user={self.user_id} board={self.board_id}>'


class Post(db.Model):
    __tablename__ = 'posts'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    board_id = db.Column(db.Integer, db.ForeignKey('boards.id'), default=1)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, approved, rejected, hidden
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    views = db.Column(db.Integer, default=0)
    likes = db.Column(db.Integer, default=0)
    
    # 审核信息
    reviewed_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    reviewed_at = db.Column(db.DateTime, nullable=True)
    reject_reason = db.Column(db.String(500), nullable=True)
    
    # 关系
    comments = db.relationship('Comment', backref='post', lazy='dynamic', cascade='all, delete-orphan')
    reviewer = db.relationship('User', foreign_keys=[reviewed_by])
    
    def __repr__(self):
        return f'<Post {self.title}>'


class Comment(db.Model):
    __tablename__ = 'comments'
    
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('posts.id'), nullable=False)
    status = db.Column(db.String(20), default='approved')  # pending, approved, rejected
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Comment {self.id}>'


class AuditLog(db.Model):
    """审核日志"""
    __tablename__ = 'audit_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    action = db.Column(db.String(50), nullable=False)  # approve_post, reject_post, rollback
    target_type = db.Column(db.String(20), nullable=False)  # post, comment
    target_id = db.Column(db.Integer, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    details = db.Column(db.Text)  # 详细说明
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 关系
    user = db.relationship('User', foreign_keys=[user_id])
    
    def __repr__(self):
        return f'<AuditLog {self.action} {self.target_type}:{self.target_id}>'


class PostView(db.Model):
    """帖子浏览记录"""
    __tablename__ = 'post_views'
    
    id = db.Column(db.Integer, primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey('posts.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # 可以是登录用户也可以是游客
    ip_address = db.Column(db.String(50))  # 游客IP
    viewed_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 关系
    user = db.relationship('User', foreign_keys=[user_id])
    
    __table_args__ = (db.UniqueConstraint('post_id', 'user_id', 'viewed_at', name='unique_post_view'),)
    
    def __repr__(self):
        return f'<PostView post={self.post_id} user={self.user_id}>'


class LoginLog(db.Model):
    """登录登出日志"""
    __tablename__ = 'login_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    username = db.Column(db.String(64))
    action = db.Column(db.String(20))  # login, logout, failed
    ip_address = db.Column(db.String(50))
    user_agent = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user = db.relationship('User', foreign_keys=[user_id])
    
    def __repr__(self):
        return f'<LoginLog {self.action} {self.username}>'
