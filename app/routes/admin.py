"""
管理后台路由模块

提供用户管理、板块管理、日志查看等功能
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from app import db
from app.models import User, Board, BoardModerator, Post
from app.forms import BoardForm

admin = Blueprint('admin', __name__, url_prefix='/admin')


# ==================== 权限装饰器 ====================

def admin_required(f):
    """管理员权限检查装饰器"""
    @login_required
    def wrapper(*args, **kwargs):
        if not current_user.is_admin():
            abort(403)
        return f(*args, **kwargs)
    wrapper.__name__ = f.__name__
    return wrapper


# ==================== 公共类 ====================

class FakePaginate:
    """
    模拟 Flask-SQLAlchemy 分页对象
    用于不支持直接分页的查询
    """
    
    def __init__(self, items, page, per_page, total):
        self.items = items
        self.page = page
        self.per_page = per_page
        self.total = total
        self.pages = (total + per_page - 1) // per_page
        self.has_prev = page > 1
        self.has_next = page < self.pages
    
    def iter_pages(self, left_edge=2, right_edge=2, left_current=2, right_current=2):
        """生成分页页码"""
        for i in range(1, self.pages + 1):
            yield i


# ==================== 主页 ====================

@admin.route('/')
@admin_required
def index():
    """管理后台首页"""
    return render_template('admin/index.html', title='管理后台')


# ==================== 用户管理 ====================

@admin.route('/users')
@admin_required
def users():
    """用户列表"""
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    
    query = User.query
    if search:
        query = query.filter(
            (User.username.contains(search)) | 
            (User.email.contains(search))
        )
    
    users_list = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('admin/users.html', users=users_list, search=search, title='用户管理')


@admin.route('/user/<int:user_id>/toggle-active', methods=['POST'])
@admin_required
def toggle_user_active(user_id):
    """切换用户启用/禁用状态"""
    user = User.query.get_or_404(user_id)
    
    # 禁止禁用自己
    if user.id == current_user.id:
        flash('不能禁用自己的账号', 'danger')
        return redirect(url_for('admin.users'))
    
    user.is_active = not user.is_active
    db.session.commit()
    
    status = '启用' if user.is_active else '禁用'
    flash(f'用户 {user.username} 已{status}', 'success')
    
    return redirect(url_for('admin.users'))


@admin.route('/user/<int:user_id>/set-role', methods=['POST'])
@admin_required
def set_user_role(user_id):
    """设置用户角色"""
    user = User.query.get_or_404(user_id)
    
    # 禁止修改自己的角色
    if user.id == current_user.id:
        flash('不能修改自己的角色', 'danger')
        return redirect(url_for('admin.users'))
    
    new_role = request.form.get('role')
    if new_role in ['user', 'moderator', 'admin']:
        user.role = new_role
        db.session.commit()
        flash(f'用户 {user.username} 角色已设置为 {new_role}', 'success')
    
    return redirect(url_for('admin.users'))


@admin.route('/user/<int:user_id>/permissions', methods=['GET', 'POST'])
@admin_required
def user_permissions(user_id):
    """用户权限管理"""
    user = User.query.get_or_404(user_id)
    
    if request.method == 'POST':
        permissions = request.form.getlist('permissions')
        user.permissions = ','.join(permissions) if permissions else ''
        db.session.commit()
        flash(f'用户 {user.username} 权限已更新', 'success')
        return redirect(url_for('admin.users'))
    
    return render_template('admin/user_permissions.html', user=user, title='权限管理')


# ==================== 板块管理 ====================

@admin.route('/boards')
@admin_required
def boards():
    """板块列表"""
    boards_list = Board.query.order_by(Board.created_at.desc()).all()
    return render_template('admin/boards.html', boards=boards_list, title='板块管理')


@admin.route('/board/new', methods=['GET', 'POST'])
@admin_required
def new_board():
    """创建板块"""
    form = BoardForm()
    
    if form.validate_on_submit():
        board = Board(
            name=form.name.data,
            description=form.description.data,
            created_by=current_user.id
        )
        db.session.add(board)
        db.session.commit()
        flash(f'板块 {board.name} 创建成功', 'success')
        return redirect(url_for('admin.boards'))
    
    return render_template('admin/board_form.html', form=form, title='创建板块')


@admin.route('/board/<int:board_id>/edit', methods=['GET', 'POST'])
@admin_required
def edit_board(board_id):
    """编辑板块"""
    board = Board.query.get_or_404(board_id)
    form = BoardForm(obj=board)
    
    if form.validate_on_submit():
        board.name = form.name.data
        board.description = form.description.data
        db.session.commit()
        flash(f'板块 {board.name} 已更新', 'success')
        return redirect(url_for('admin.boards'))
    
    return render_template('admin/board_form.html', form=form, board=board, title='编辑板块')


@admin.route('/board/<int:board_id>/delete', methods=['POST'])
@admin_required
def delete_board(board_id):
    """删除板块"""
    board = Board.query.get_or_404(board_id)
    
    # 检查板块是否有帖子
    if Post.query.filter_by(board_id=board_id).first():
        flash('板块下存在帖子，无法删除', 'danger')
        return redirect(url_for('admin.boards'))
    
    db.session.delete(board)
    db.session.commit()
    flash(f'板块 {board.name} 已删除', 'success')
    
    return redirect(url_for('admin.boards'))


@admin.route('/board/<int:board_id>/moderators', methods=['GET', 'POST'])
@admin_required
def board_moderators(board_id):
    """板块版主管理"""
    board = Board.query.get_or_404(board_id)
    
    if request.method == 'POST':
        user_id = request.form.get('user_id', type=int)
        action = request.form.get('action')
        
        if action == 'add':
            # 检查用户是否已是版主
            existing = BoardModerator.query.filter_by(
                board_id=board_id, user_id=user_id
            ).first()
            
            if not existing:
                moderator = BoardModerator(board_id=board_id, user_id=user_id)
                db.session.add(moderator)
                db.session.commit()
                flash('版主添加成功', 'success')
        
        elif action == 'remove':
            BoardModerator.query.filter_by(
                board_id=board_id, user_id=user_id
            ).delete()
            db.session.commit()
            flash('版主已移除', 'success')
    
    # 获取当前版主
    moderators = BoardModerator.query.filter_by(board_id=board_id).all()
    moderator_ids = [m.user_id for m in moderators]
    
    # 获取可选用户（排除已有版主身份的用户）
    available_users = User.query.filter(
        User.id.notin_(moderator_ids) if moderator_ids else True,
        User.is_active == True
    ).all()
    
    return render_template('admin/board_moderators.html', 
                         board=board, 
                         moderators=moderators,
                         available_users=available_users,
                         title='版主管理')


# ==================== 日志查看 ====================

@admin.route('/view-logs')
@admin_required
def view_logs():
    """浏览记录"""
    from app.models import PostView, Post
    
    page = request.args.get('page', 1, type=int)
    per_page = 50
    
    # 获取分页后的浏览记录
    view_query = PostView.query.order_by(PostView.viewed_at.desc())
    view_logs_list = view_query.paginate(page=page, per_page=per_page, error_out=False)
    
    # 构建包含帖子标题的数据
    view_data = []
    for v in view_logs_list.items:
        post = Post.query.get(v.post_id)
        view_data.append({
            'log': v,
            'post_title': post.title if post else '未知帖子'
        })
    
    # 重新计算分页
    total = view_logs_list.total
    start = (page - 1) * per_page
    end = start + per_page
    page_items = view_data[start:end]
    
    logs_paginated = FakePaginate(page_items, page, per_page, total)
    
    return render_template('admin/view_logs.html', logs=logs_paginated, title='浏览记录')


@admin.route('/logs')
@admin.route('/logs/<log_type>')
@admin_required
def logs(log_type='all'):
    """
    系统日志
    
    Args:
        log_type: 日志类型 (login/view/like/comment/audit/all)
    """
    from app.models import LoginLog, PostView, AuditLog, Post, PostLike
    import datetime
    
    page = request.args.get('page', 1, type=int)
    per_page = 50
    
    # 根据类型获取日志
    if log_type == 'login':
        # 登录日志
        logs_paginated = LoginLog.query.order_by(
            LoginLog.created_at.desc()
        ).paginate(page=page, per_page=per_page, error_out=False)
        
    elif log_type == 'view':
        # 浏览记录 - 重定向到独立页面
        return redirect(url_for('admin.view_logs', page=page))
        
    elif log_type == 'like':
        # 点赞日志
        like_logs = PostLike.query.order_by(
            PostLike.created_at.desc()
        ).paginate(page=page, per_page=per_page, error_out=False)
        
        # 构建数据
        logs_data = []
        for l in like_logs.items:
            post = Post.query.get(l.post_id)
            logs_data.append({
                'type': 'like',
                'id': l.id,
                'username': l.user.username if l.user else '-',
                'action': '点赞',
                'ip': '',
                'time': l.created_at,
                'details': post.title if post else '-'
            })
        
        logs_paginated = FakePaginate(logs_data, page, per_page, like_logs.total)
        
    elif log_type == 'comment':
        # 评论日志 - 需要 Comment 模型支持
        logs_data = []
        total = 0
        
        logs_paginated = FakePaginate(logs_data, page, per_page, total)
        
    else:
        # 全部日志
        all_logs = []
        
        # 获取各类日志
        login_logs = LoginLog.query.all()
        like_logs = PostLike.query.all()
        audit_logs = AuditLog.query.all()
        
        # 登录日志
        for l in login_logs:
            all_logs.append({
                'type': 'login',
                'id': l.id,
                'username': l.username,
                'action': l.action,
                'ip': l.ip_address,
                'time': l.created_at,
                'details': ''
            })
        
        # 点赞日志
        for l in like_logs:
            user = User.query.get(l.user_id) if l.user_id else None
            post = Post.query.get(l.post_id)
            all_logs.append({
                'type': 'like',
                'id': l.id,
                'username': user.username if user else '游客',
                'action': '点赞',
                'ip': '',
                'time': l.created_at,
                'details': post.title if post else '-'
            })
        
        # 审核日志
        for l in audit_logs:
            user = User.query.get(l.user_id) if l.user_id else None
            all_logs.append({
                'type': 'audit',
                'id': l.id,
                'username': user.username if user else '-',
                'action': l.action,
                'ip': '',
                'time': l.created_at,
                'details': l.details
            })
        
        # 按时间排序
        all_logs.sort(key=lambda x: x['time'] if x['time'] else datetime.datetime.min, reverse=True)
        
        # 分页
        total = len(all_logs)
        start = (page - 1) * per_page
        end = start + per_page
        page_items = all_logs[start:end]
        
        logs_paginated = FakePaginate(page_items, page, per_page, total)
    
    return render_template('admin/logs.html', logs=logs_paginated, log_type=log_type, title='系统日志')
