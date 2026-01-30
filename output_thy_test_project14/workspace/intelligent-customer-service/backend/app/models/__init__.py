"""
数据库模型初始化
"""

from app.models.user import User
from app.models.document import Document, DocumentChunk, KnowledgeBase
from app.models.conversation import Conversation, Message
from app.models.knowledge import GraphEntity, GraphRelation

__all__ = [
    'User',
    'Document',
    'DocumentChunk',
    'KnowledgeBase',
    'Conversation',
    'Message',
    'GraphEntity',
    'GraphRelation',
]