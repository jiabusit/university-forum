from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from app import db
from app.models import User, Board, BoardModerator, Post
from app.forms import BoardForm

admin = Blueprint('admin', __name__, url_prefix='/admin')


@admin.route('/')
@login_required
def index():
    if not current_user.is_admin():
        abort(403)
    return render_template('admin/index.html', title='管理后台')


@admin.route('/users')
@login_required
def users():
    if not current_user.is_admin():
        abort(403)
    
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
@login_required
def toggle_user_active(user_id):
    if not current_user.is_admin():
        abort(403)
    
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('不能禁用自己的账号', 'danger')
        return redirect(url_for('admin.users'))
    
    user.is_active = not user.is_active
    db.session.commit()
    
    status = '启用' if user.is_active else '禁用'
    flash(f'用户 {user.username} 已{status}', 'success')
    return redirect(url_for('admin.users'))


@admin.route('/user/<int:user_id>/set-role', methods=['POST'])
@login_required
def set_user_role(user_id):
    if not current_user.is_admin():
        abort(403)
    
    user = User.query.get_or_404(user_id)
    role = request.form.get('role')
    
    if role not in ['user', 'moderator', 'admin']:
        flash('无效的角色', 'danger')
        return redirect(url_for('admin.users'))
    
    # 禁止修改自己的角色
    if user.id == current_user.id:
        flash('不能修改自己的角色', 'danger')
        return redirect(url_for('admin.users'))
    
    user.role = role
    db.session.commit()
    
    flash(f'用户 {user.username} 角色已设置为 {role}', 'success')
    return redirect(url_for('admin.users'))


@admin.route('/boards')
@login_required
def boards():
    if not current_user.is_admin():
        abort(403)
    
    from app.models import BoardModerator
    
    boards_list = Board.query.all()
    
    # 为每个板块计算帖子数量和版主数量
    for board in boards_list:
        board.posts_count = Post.query.filter_by(board_id=board.id).count()
        board.moderators_count = BoardModerator.query.filter_by(board_id=board.id).count()
    
    # 获取所有版主及他们的板块
    all_moderators_data = {}
    moderators = BoardModerator.query.all()
    for m in moderators:
        if m.user_id not in all_moderators_data:
            all_moderators_data[m.user_id] = {'user': m.user, 'boards': []}
        board = Board.query.get(m.board_id)
        if board:
            all_moderators_data[m.user_id]['boards'].append(board)
    
    return render_template('admin/boards.html', boards=boards_list, all_moderators=all_moderators_data.values(), title='论坛设置')


@admin.route('/board/new', methods=['GET', 'POST'])
@login_required
def new_board():
    if not current_user.is_admin():
        abort(403)
    
    form = BoardForm()
    
    if form.validate_on_submit():
        board = Board(
            name=form.name.data,
            description=form.description.data
        )
        db.session.add(board)
        db.session.commit()
        
        flash(f'板块 {board.name} 创建成功', 'success')
        return redirect(url_for('admin.boards'))
    
    return render_template('admin/board_form.html', form=form, title='创建板块')


@admin.route('/board/<int:board_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_board(board_id):
    if not current_user.is_admin():
        abort(403)
    
    board = Board.query.get_or_404(board_id)
    form = BoardForm(obj=board)
    
    if form.validate_on_submit():
        board.name = form.name.data
        board.description = form.description.data
        db.session.commit()
        
        flash(f'板块 {board.name} 已更新', 'success')
        return redirect(url_for('admin.boards'))
    
    return render_template('admin/board_form.html', form=form, title='编辑板块')


@admin.route('/board/<int:board_id>/delete', methods=['POST'])
@login_required
def delete_board(board_id):
    if not current_user.is_admin():
        abort(403)
    
    board = Board.query.get_or_404(board_id)
    
    # 检查是否有帖子
    if board.posts.count() > 0:
        flash('该板块下有帖子，无法删除', 'danger')
        return redirect(url_for('admin.boards'))
    
    # 删除该板块的所有版主权限
    affected_users = BoardModerator.query.filter_by(board_id=board_id).all()
    user_ids = [u.user_id for u in affected_users]
    BoardModerator.query.filter_by(board_id=board_id).delete()
    
    # 检查这些用户是否还有其他板块权限，如果没有则变为普通用户
    for uid in user_ids:
        remaining = BoardModerator.query.filter_by(user_id=uid).count()
        if remaining == 0:
            user = User.query.get(uid)
            if user and user.role != 'admin':
                user.role = 'user'
    
    db.session.delete(board)
    db.session.commit()
    
    flash(f'板块 {board.name} 已删除', 'success')
    return redirect(url_for('admin.boards'))


@admin.route('/user/<int:user_id>/permissions', methods=['GET', 'POST'])
@login_required
def user_permissions(user_id):
    if not current_user.is_admin():
        abort(403)
    
    user = User.query.get_or_404(user_id)
    all_boards = Board.query.all()
    
    # 获取用户已有的板块权限
    user_board_ids = [bm.board_id for bm in user.managed_boards]
    
    if request.method == 'POST':
        selected_boards = request.form.getlist('board_ids')
        
        # 先删除用户所有现有板块权限
        BoardModerator.query.filter_by(user_id=user_id).delete()
        
        # 添加新的板块权限
        for board_id in selected_boards:
            bm = BoardModerator(user_id=user_id, board_id=int(board_id))
            db.session.add(bm)
        
        # 如果用户有板块权限但之前不是版主，设置为版主
        if selected_boards and user.role != 'admin':
            user.role = 'moderator'
        
        # 如果用户没有板块权限且不是管理员，设置为普通用户
        if not selected_boards and user.role != 'admin':
            user.role = 'user'
        
        db.session.commit()
        flash(f'用户 {user.username} 的板块权限已更新', 'success')
        return redirect(url_for('admin.boards'))
    
    return render_template('admin/user_permissions.html', user=user, all_boards=all_boards, user_board_ids=user_board_ids, title='用户权限')


@admin.route('/board/<int:board_id>/moderators', methods=['GET', 'POST'])
@login_required
def board_moderators(board_id):
    if not current_user.is_admin():
        abort(403)
    
    board = Board.query.get_or_404(board_id)
    
    if request.method == 'POST':
        user_id = request.form.get('user_id', type=int)
        action = request.form.get('action')
        
        if action == 'add':
            # 检查用户是否存在
            user = User.query.get(user_id)
            if not user:
                flash('用户不存在', 'danger')
            else:
                # 检查是否已是版主
                existing = BoardModerator.query.filter_by(user_id=user_id, board_id=board_id).first()
                if existing:
                    flash(f'{user.username} 已经是该板块版主', 'warning')
                else:
                    moderator = BoardModerator(user_id=user_id, board_id=board_id)
                    db.session.add(moderator)
                    db.session.commit()
                    flash(f'{user.username} 已设置为版主', 'success')
        
        elif action == 'remove':
            moderator = BoardModerator.query.filter_by(user_id=user_id, board_id=board_id).first()
            if moderator:
                user = User.query.get(user_id)
                db.session.delete(moderator)
                db.session.commit()
                flash(f'{user.username} 已从版主中移除', 'success')
    
    moderators = BoardModerator.query.filter_by(board_id=board_id).all()
    all_users = User.query.filter(User.role != 'admin').all()
    
    return render_template('admin/board_moderators.html', 
                         board=board, 
                         moderators=moderators, 
                         all_users=all_users,
                         title=f'板块版主 - {board.name}')


@admin.route('/logs')
@admin.route('/logs/<log_type>')
@login_required
def logs(log_type='all'):
    if not current_user.is_admin():
        abort(403)
    
    page = request.args.get('page', 1, type=int)
    
    if log_type == 'login':
        from app.models import LoginLog
        logs_paginated = LoginLog.query.order_by(LoginLog.created_at.desc()).paginate(page=page, per_page=50, error_out=False)
    elif log_type == 'view':
        from app.models import PostView, Post
        from sqlalchemy.orm import joinedload
        
        # 获取所有浏览记录
        view_logs_list = PostView.query.order_by(PostView.viewed_at.desc()).all()
        
        # 构建包含帖子标题的数据
        view_data = []
        for v in view_logs_list:
            post = Post.query.get(v.post_id)
            view_data.append({
                'log': v,
                'post_title': post.title if post else '未知帖子'
            })
        
        # 分页
        per_page = 50
        total = len(view_data)
        start = (page - 1) * per_page
        end = start + per_page
        page_items = view_data[start:end]
        
        class FakePaginate:
            def __init__(self, items, page, per_page, total):
                self.items = items
                self.page = page
                self.per_page = per_page
                self.total = total
                self.pages = (total + per_page - 1) // per_page if total > 0 else 1
            def has_prev(self): return self.page > 1
            def has_next(self): return self.page < self.pages
            def prev_num(self): return self.page - 1
            def next_num(self): return self.page + 1
            def iter_pages(self):
                for i in range(1, self.pages + 1):
                    yield i
        
        logs_paginated = FakePaginate(page_items, page, per_page, total)
    elif log_type == 'all':
        from app.models import LoginLog, PostView, AuditLog, Post, PostLike
        import datetime
        
        all_logs = []
        login_logs = LoginLog.query.all()
        view_logs = PostView.query.all()
        audit_logs = AuditLog.query.all()
        like_logs = PostLike.query.all()
        
        for l in login_logs:
            all_logs.append({'type': 'login', 'id': l.id, 'username': l.username, 'action': l.action, 'ip': l.ip_address, 'time': l.created_at, 'details': ''})
        for l in view_logs:
            user = User.query.get(l.user_id) if l.user_id else None
            post = Post.query.get(l.post_id)
            post_title = post.title if post else '未知帖子'
            all_logs.append({'type': 'view', 'id': l.id, 'username': user.username if user else '游客', 'action': '浏览', 'ip': l.ip_address, 'time': l.viewed_at, 'details': post_title})
        for l in audit_logs:
            user = User.query.get(l.user_id) if l.user_id else None
            all_logs.append({'type': 'audit', 'id': l.id, 'username': user.username if user else '-', 'action': l.action, 'ip': '', 'time': l.created_at, 'details': l.details})
        for l in like_logs:
            user = User.query.get(l.user_id) if l.user_id else None
            post = Post.query.get(l.post_id)
            post_title = post.title if post else '未知帖子'
            all_logs.append({'type': 'like', 'id': l.id, 'username': user.username if user else '-', 'action': '点赞', 'ip': '', 'time': l.created_at, 'details': post_title})
        
        all_logs.sort(key=lambda x: x['time'] if x['time'] else datetime.datetime.min, reverse=True)
        
        per_page = 50
        total = len(all_logs)
        start = (page - 1) * per_page
        end = start + per_page
        page_items = all_logs[start:end]
        
        class FakePaginate:
            def __init__(self, items, page, per_page, total):
                self.items = items
                self.page = page
                self.per_page = per_page
                self.total = total
                self.pages = (total + per_page - 1) // per_page if total > 0 else 1
            def has_prev(self): return self.page > 1
            def has_next(self): return self.page < self.pages
            def prev_num(self): return self.page - 1
            def next_num(self): return self.page + 1
            def iter_pages(self):
                for i in range(1, self.pages + 1):
                    yield i
        
        logs_paginated = FakePaginate(page_items, page, per_page, total)
    else:
        from app.models import LoginLog
        logs_paginated = LoginLog.query.order_by(LoginLog.created_at.desc()).paginate(page=page, per_page=50, error_out=False)
    
    return render_template('admin/logs.html', logs=logs_paginated, log_type=log_type, title='日志管理')
