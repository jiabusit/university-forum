import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import config

db = SQLAlchemy()
login_manager = LoginManager()

def create_app(config_name=None):
    if config_name is None:
        config_name = os.environ.get('FLASK_CONFIG', 'development')
    
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.session_protection = 'strong'
    
    from app.routes.auth import auth
    from app.routes.posts import posts
    from app.routes.admin import admin
    app.register_blueprint(auth)
    app.register_blueprint(posts)
    app.register_blueprint(admin)
    
    with app.app_context():
        db.create_all()
        # 导入模型并创建默认板块
        from app.models import Board
        if not Board.query.first():
            default_boards = [
                Board(name='综合', description='综合讨论区'),
                Board(name='学习', description='学习交流'),
                Board(name='生活', description='生活分享'),
                Board(name='职业', description='职业发展'),
                Board(name='失物招领', description='失物招领信息'),
            ]
            for b in default_boards:
                db.session.add(b)
            db.session.commit()
    
    return app
