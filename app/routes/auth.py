from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_user, logout_user, login_required, current_user
from app import db
from app.models import User, Post, LoginLog
from app.forms import LoginForm, RegisterForm, ProfileForm
import os
import uuid

auth = Blueprint('auth', __name__)


def log_login(username, action, user_id=None):
    """记录登录登出日志"""
    log = LoginLog(
        user_id=user_id,
        username=username,
        action=action,
        ip_address=request.remote_addr,
        user_agent=request.headers.get('User-Agent', '')[:200]
    )
    db.session.add(log)
    db.session.commit()


@auth.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('posts.index'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            log_login(user.username, 'login', user.id)
            return redirect(url_for('posts.index'))
        flash('用户名或密码错误', 'danger')
        log_login(form.username.data, 'failed')
    
    return render_template('login.html', form=form, title='登录')


@auth.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('posts.index'))
    
    form = RegisterForm()
    if form.validate_on_submit():
        username = form.username.data
        email = form.email.data
        password = form.password.data
        school = form.school.data
        major = form.major.data
        
        # 检查用户是否已存在
        if User.query.filter_by(username=username).first():
            flash('用户名已存在', 'danger')
            return render_template('register.html', form=form, title='注册')
        
        if User.query.filter_by(email=email).first():
            flash('邮箱已被注册', 'danger')
            return render_template('register.html', form=form, title='注册')
        
        # 创建新用户
        user = User(username=username, email=email, school=school, major=major)
        user.set_password(password)
        
        # 处理头像上传
        if form.avatar.data:
            filename = form.avatar.data.filename
            ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
            if ext in ['jpg', 'jpeg', 'png', 'gif']:
                new_filename = f"{uuid.uuid4().hex}.{ext}"
                upload_path = os.path.join(current_app.root_path, 'static', 'avatars', new_filename)
                os.makedirs(os.path.dirname(upload_path), exist_ok=True)
                form.avatar.data.save(upload_path)
                user.avatar = f'/static/avatars/{new_filename}'
        
        db.session.add(user)
        db.session.commit()
        
        flash('注册成功！请登录', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('register.html', form=form, title='注册')


@auth.route('/logout')
@login_required
def logout():
    log_login(current_user.username, 'logout', current_user.id)
    logout_user()
    flash('已退出登录', 'info')
    return redirect(url_for('auth.login'))


@auth.route('/profile/<username>')
def profile(username):
    user = User.query.filter_by(username=username).first_or_404()
    posts = Post.query.filter_by(user_id=user.id).order_by(Post.created_at.desc()).limit(20).all()
    return render_template('profile.html', user=user, posts=posts, title=f'{user.username} 的主页')


@auth.route('/profile/edit', methods=['GET', 'POST'])
@login_required
def edit_profile():
    form = ProfileForm()
    
    if form.validate_on_submit():
        current_user.school = form.school.data
        current_user.major = form.major.data
        current_user.bio = form.bio.data
        
        # 处理头像上传
        if form.avatar.data:
            filename = form.avatar.data.filename
            ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
            if ext in ['jpg', 'jpeg', 'png', 'gif']:
                # 生成唯一文件名
                new_filename = f"{uuid.uuid4().hex}.{ext}"
                upload_path = os.path.join(current_app.root_path, 'static', 'avatars', new_filename)
                
                # 确保目录存在
                os.makedirs(os.path.dirname(upload_path), exist_ok=True)
                
                # 保存文件
                form.avatar.data.save(upload_path)
                current_user.avatar = f'/static/avatars/{new_filename}'
        
        db.session.commit()
        flash('个人资料已更新', 'success')
        return redirect(url_for('auth.profile', username=current_user.username))
    
    # 预填充表单
    form.school.data = current_user.school
    form.major.data = current_user.major
    form.bio.data = current_user.bio
    
    return render_template('edit_profile.html', form=form, title='编辑个人资料')
