from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from app import db
from app.models import User, Post, Comment, Board, AuditLog
from app.forms import PostForm, CommentForm, BoardForm, ReviewForm

posts = Blueprint('posts', __name__)


@posts.route('/')
def index():
    page = request.args.get('page', 1, type=int)
    board_id = request.args.get('board', type=int)
    
    query = Post.query
    
    # 作者可以看到自己的所有帖子（包括待审核的、已撤回的）
    # 管理员和版主可以看到所有待审核的帖子
    # 普通用户只能看到已审核通过的帖子
    if current_user.is_authenticated:
        if current_user.is_admin():
            pass  # 管理员可以看到所有
        elif current_user.is_moderator():
            # 版主可以看到自己板块的待审核 + 所有已通过的
            managed_board_ids = [bm.board_id for bm in current_user.managed_boards]
            if managed_board_ids:
                query = query.filter(
                    (Post.status == 'approved') | 
                    ((Post.status == 'pending') & (Post.board_id.in_(managed_board_ids)))
                )
            else:
                query = query.filter_by(status='approved')
        else:
            # 普通用户可以看到已通过的 + 自己发布的待审核/已撤回
            query = query.filter(
                (Post.status == 'approved') | 
                (Post.user_id == current_user.id)
            )
    else:
        query = query.filter_by(status='approved')
    
    if board_id:
        query = query.filter_by(board_id=board_id)
    
    if board_id:
        query = query.filter_by(board_id=board_id)
    
    posts_list = query.order_by(Post.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    boards = Board.query.all()
    
    return render_template('index.html', 
                           posts=posts_list, 
                           boards=boards,
                           current_board=board_id,
                           title='首页')


@posts.route('/post/<int:post_id>', methods=['GET', 'POST'])
def view_post(post_id):
    post = Post.query.get_or_404(post_id)
    
    # 检查帖子是否可见
    # 作者可以看到自己的帖子，管理员/版主可以看到所有待审核帖子
    can_view = False
    if post.status == 'approved':
        can_view = True
    elif current_user.is_authenticated:
        if current_user.id == post.user_id:
            can_view = True  # 作者可以看到自己的帖子
        elif current_user.is_moderator():
            if current_user.is_admin() or current_user.can_moderate(post.board_id):
                can_view = True  # 版主可以看到自己板块的待审核帖子
    
    if not can_view:
        abort(404)
    
    # 记录浏览（不重复增加views计数，只记录浏览者）
    from app.models import PostView
    from flask import request
    
    # 检查今天是否已经记录过浏览
    today_views = PostView.query.filter(
        PostView.post_id == post_id,
        PostView.viewed_at >= datetime.utcnow().replace(hour=0, minute=0, second=0)
    ).count()
    
    # 只有当今天还没有浏览记录时才增加views计数
    if today_views == 0:
        post.views += 1
    
    # 记录浏览者
    if current_user.is_authenticated:
        view_record = PostView(post_id=post_id, user_id=current_user.id)
    else:
        view_record = PostView(post_id=post_id, ip_address=request.remote_addr)
    
    # 避免重复记录（同一用户/IP一天内只记录一次）
    existing = PostView.query.filter(
        PostView.post_id == post_id,
        PostView.user_id == (current_user.id if current_user.is_authenticated else None),
        PostView.ip_address == (request.remote_addr if not current_user.is_authenticated else None),
        PostView.viewed_at >= datetime.utcnow().replace(hour=0, minute=0, second=0)
    ).first()
    
    if not existing:
        db.session.add(view_record)
    
    db.session.commit()
    
    from app.forms import CommentForm
    form = CommentForm()
    
    if form.validate_on_submit():
        comment = Comment(
            content=form.content.data,
            user_id=current_user.id,
            post_id=post.id,
            status='approved'  # 评论直接通过
        )
        db.session.add(comment)
        db.session.commit()
        flash('评论成功！', 'success')
        return redirect(url_for('posts.view_post', post_id=post.id))
    
    # 只显示已通过的评论
    comments = Comment.query.filter_by(post_id=post_id, status='approved').order_by(Comment.created_at.desc()).all()
    boards = Board.query.all()
    
    # 获取浏览记录（只显示登录用户，IP太敏感不显示）
    viewers = PostView.query.filter_by(post_id=post_id).order_by(PostView.viewed_at.desc()).limit(20).all()
    viewer_names = []
    for v in viewers:
        if v.user_id:
            u = User.query.get(v.user_id)
            if u:
                viewer_names.append(u.username)
    
    # 获取点赞用户列表
    from app.models import PostLike
    likes = PostLike.query.filter_by(post_id=post_id).all()
    liker_names = []
    user_has_liked = False
    for l in likes:
        u = User.query.get(l.user_id)
        if u:
            liker_names.append(u.username)
            if current_user.is_authenticated and l.user_id == current_user.id:
                user_has_liked = True
    
    return render_template('post.html', post=post, comments=comments, form=form, boards=boards, viewers=viewer_names, likers=liker_names, user_has_liked=user_has_liked, title=post.title)


@posts.route('/post/new', methods=['GET', 'POST'])
@login_required
def new_post():
    if not current_user.is_active:
        flash('您的账号已被禁用，无法发布内容', 'danger')
        return redirect(url_for('posts.index'))
    
    form = PostForm()
    
    # 填充板块选择
    form.board_id.choices = [(b.id, b.name) for b in Board.query.all()]
    if not form.board_id.choices:
        flash('暂无板块，请联系管理员创建', 'warning')
        return redirect(url_for('posts.index'))
    
    if form.validate_on_submit():
        post = Post(
            title=form.title.data,
            content=form.content.data,
            board_id=form.board_id.data,
            user_id=current_user.id,
            status='pending'  # 默认待审核
        )
        db.session.add(post)
        db.session.commit()
        
        flash('帖子已提交，等待审核通过后显示', 'success')
        return redirect(url_for('posts.index'))
    
    boards = Board.query.all()
    return render_template('create_post.html', form=form, boards=boards, title='发布帖子')


@posts.route('/post/<int:post_id>/unlike', methods=['POST'])
@login_required
def unlike_post(post_id):
    from app.models import PostLike
    
    post = Post.query.get_or_404(post_id)
    if post.status != 'approved':
        flash('帖子不可用', 'warning')
        return redirect(url_for('posts.index'))
    
    # 检查是否已经点赞
    existing_like = PostLike.query.filter_by(post_id=post_id, user_id=current_user.id).first()
    if not existing_like:
        flash('您还没有点赞此帖子', 'info')
        return redirect(url_for('posts.view_post', post_id=post_id))
    
    # 删除点赞记录
    db.session.delete(existing_like)
    post.likes = max(0, post.likes - 1)
    db.session.commit()
    flash('已取消点赞', 'success')
    return redirect(url_for('posts.view_post', post_id=post_id))


@posts.route('/post/<int:post_id>/like', methods=['POST'])
@login_required
def like_post(post_id):
    from app.models import PostLike
    
    post = Post.query.get_or_404(post_id)
    if post.status != 'approved':
        flash('帖子不可用', 'warning')
        return redirect(url_for('posts.index'))
    
    # 检查是否已经点赞
    existing_like = PostLike.query.filter_by(post_id=post_id, user_id=current_user.id).first()
    if existing_like:
        flash('您已经点赞过此帖子', 'info')
        return redirect(url_for('posts.view_post', post_id=post_id))
    
    # 记录点赞
    like = PostLike(post_id=post_id, user_id=current_user.id)
    db.session.add(like)
    post.likes += 1
    db.session.commit()
    flash('点赞成功', 'success')
    return redirect(url_for('posts.view_post', post_id=post_id))


@posts.route('/post/<int:post_id>/delete', methods=['POST'])
@login_required
def delete_post(post_id):
    post = Post.query.get_or_404(post_id)
    if post.user_id != current_user.id and not current_user.is_moderator():
        abort(403)
    
    db.session.delete(post)
    db.session.commit()
    flash('帖子已删除', 'info')
    return redirect(url_for('posts.index'))


@posts.route('/post/<int:post_id>/withdraw', methods=['POST'])
@login_required
def withdraw_post(post_id):
    """撤回自己提交的帖子（待审核状态）"""
    post = Post.query.get_or_404(post_id)
    
    # 只有作者可以撤回自己的帖子，且只能是待审核状态
    if post.user_id != current_user.id:
        abort(403)
    
    if post.status != 'pending':
        flash('只能撤回待审核的帖子', 'warning')
        return redirect(url_for('posts.view_post', post_id=post_id))
    
    # 记录撤回日志
    audit = AuditLog(
        action='withdraw_post',
        target_type='post',
        target_id=post.id,
        user_id=current_user.id,
        details=f"撤回帖子: {post.title}"
    )
    db.session.add(audit)
    
    # 将帖子标记为已撤回（不真正删除）
    post.status = 'withdrawn'
    db.session.commit()
    
    # 同时删除草稿（如果有）
    from app.models import PostDraft
    draft = PostDraft.query.filter_by(user_id=current_user.id).first()
    if draft:
        db.session.delete(draft)
        db.session.commit()
    
    flash('帖子已撤回', 'info')
    return redirect(url_for('posts.index'))


# ==================== 草稿箱 ====================

@posts.route('/draft/save', methods=['POST'])
@login_required
def save_draft():
    """保存草稿"""
    from app.models import PostDraft
    
    title = request.form.get('title', '')
    content = request.form.get('content', '')
    board_id = request.form.get('board_id', type=int) or 1
    
    # 查找现有草稿
    draft = PostDraft.query.filter_by(user_id=current_user.id).first()
    
    if draft:
        draft.title = title
        draft.content = content
        draft.board_id = board_id
        draft.updated_at = datetime.utcnow()
    else:
        draft = PostDraft(
            user_id=current_user.id,
            title=title,
            content=content,
            board_id=board_id
        )
        db.session.add(draft)
    
    db.session.commit()
    return {'success': True, 'message': '草稿已保存', 'saved_at': draft.updated_at.strftime('%H:%M:%S')}


@posts.route('/draft/load')
@login_required
def load_draft():
    """加载草稿"""
    from app.models import PostDraft
    
    draft = PostDraft.query.filter_by(user_id=current_user.id).first()
    if draft:
        return {
            'success': True,
            'title': draft.title or '',
            'content': draft.content or '',
            'board_id': draft.board_id,
            'saved_at': draft.updated_at.strftime('%Y-%m-%d %H:%M:%S') if draft.updated_at else ''
        }
    return {'success': False}


@posts.route('/draft/delete', methods=['POST'])
@login_required
def delete_draft():
    """删除草稿"""
    from app.models import PostDraft
    
    draft = PostDraft.query.filter_by(user_id=current_user.id).first()
    if draft:
        db.session.delete(draft)
        db.session.commit()
        return {'success': True}
    return {'success': False}


@posts.route('/draft/has')
@login_required
def has_draft():
    """检查是否有草稿"""
    from app.models import PostDraft
    
    draft = PostDraft.query.filter_by(user_id=current_user.id).first()
    return {'has_draft': draft is not None}


# ==================== 审核相关路由 ====================

@posts.route('/pending')
@login_required
def pending_posts():
    if not current_user.is_moderator():
        abort(403)
    
    page = request.args.get('page', 1, type=int)
    board_id = request.args.get('board', type=int)
    status_filter = request.args.get('status', 'all')
    
    # 默认显示所有状态的帖子，管理员可以看到所有，版主只能看自己板块的
    if current_user.is_admin():
        query = Post.query
    else:
        managed_board_ids = [bm.board_id for bm in current_user.managed_boards]
        if not managed_board_ids:
            query = Post.query.filter_by(id=-1)  # 空结果
        else:
            query = Post.query.filter(Post.board_id.in_(managed_board_ids))
    
    # 按板块筛选
    if board_id:
        query = query.filter_by(board_id=board_id)
    
    # 按状态筛选
    if status_filter != 'all':
        query = query.filter_by(status=status_filter)
    
    posts_list = query.order_by(Post.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    boards = Board.query.all()
    
    return render_template('pending.html', posts=posts_list, boards=boards, current_board=board_id, current_status=status_filter, active_tab='manage', title='审核管理')


@posts.route('/post/<int:post_id>/review', methods=['GET', 'POST'])
@login_required
def review_post(post_id):
    if not current_user.is_moderator():
        abort(403)
    
    post = Post.query.get_or_404(post_id)
    
    # 版主只能审核自己板块的帖子
    if not current_user.is_admin() and not current_user.can_moderate(post.board_id):
        abort(403)
    
    form = ReviewForm()
    
    if form.validate_on_submit():
        action = form.action.data
        
        # 记录审核日志
        if action == 'approve':
            post.status = 'approved'
            post.reviewed_by = current_user.id
            post.reviewed_at = db.func.now()
            flash('帖子已通过审核', 'success')
            action_type = 'approve_post'
        else:
            post.status = 'rejected'
            post.reviewed_by = current_user.id
            post.reviewed_at = db.func.now()
            post.reject_reason = form.reason.data
            flash('帖子已拒绝', 'info')
            action_type = 'reject_post'
        
        # 创建审核日志
        audit = AuditLog(
            action=action_type,
            target_type='post',
            target_id=post.id,
            user_id=current_user.id,
            details=f"标题: {post.title}"
        )
        db.session.add(audit)
        db.session.commit()
        
        return redirect(url_for('posts.pending_posts'))
    
    boards = Board.query.all()
    return render_template('review.html', form=form, post=post, boards=boards, title='审核帖子')


@posts.route('/post/<int:post_id>/rollback', methods=['POST'])
@login_required
def rollback_post(post_id):
    """撤回审核操作"""
    if not current_user.is_moderator():
        abort(403)
    
    post = Post.query.get_or_404(post_id)
    
    # 记录撤回操作
    audit = AuditLog(
        action='rollback',
        target_type='post',
        target_id=post.id,
        user_id=current_user.id,
        details=f"从 {post.status} 状态撤回"
    )
    
    # 将帖子重置为待审核
    old_status = post.status
    post.status = 'pending'
    post.reviewed_by = None
    post.reviewed_at = None
    post.reject_reason = None
    
    db.session.add(audit)
    db.session.commit()
    
    flash(f'已撤回审核操作（原状态: {old_status}），帖子重置为待审核', 'info')
    return redirect(url_for('posts.pending_posts'))


@posts.route('/audit-logs')
@login_required
def audit_logs():
    if not current_user.is_moderator():
        abort(403)
    
    page = request.args.get('page', 1, type=int)
    board_id = request.args.get('board', type=int)
    target_type = request.args.get('type')
    
    # 版主只能看到自己板块的审核日志，管理员可以看到全部
    query = AuditLog.query.filter_by(target_type='post')
    
    if not current_user.is_admin():
        # 获取管理的板块ID
        managed_board_ids = [bm.board_id for bm in current_user.managed_boards]
        if managed_board_ids:
            # 获取这些板块的帖子ID
            board_posts = Post.query.filter(Post.board_id.in_(managed_board_ids)).with_entities(Post.id).all()
            post_ids = [p.id for p in board_posts]
            query = query.filter(AuditLog.target_id.in_(post_ids))
        else:
            query = query.filter(AuditLog.id == -1)  # 空结果
    
    # 按板块筛选
    if board_id:
        board_posts = Post.query.filter_by(board_id=board_id).with_entities(Post.id).all()
        post_ids = [p.id for p in board_posts]
        query = query.filter(AuditLog.target_id.in_(post_ids))
    
    logs = query.order_by(AuditLog.created_at.desc()).paginate(
        page=page, per_page=50, error_out=False
    )
    
    boards = Board.query.all()
    
    return render_template('audit_logs.html', logs=logs, boards=boards, current_board=board_id, active_tab='logs', title='审核日志')
