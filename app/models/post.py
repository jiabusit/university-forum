# Post and Comment models are now in user.py
# This file is kept for backward compatibility
from app.models.user import Post, Comment, Board, BoardModerator, AuditLog

__all__ = ['Post', 'Comment', 'Board', 'BoardModerator', 'AuditLog']
