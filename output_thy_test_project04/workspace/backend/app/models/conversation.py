"""
会话和消息模型
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..core.database import Base


class Conversation(Base):
    """会话表"""
    __tablename__ = 'conversations'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    title = Column(String(200), default='新对话')
    status = Column(String(20), default='active')  # active, closed, archived
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 关系
    user = relationship('User', back_populates='conversations')
    messages = relationship('Message', back_populates='conversation', cascade='all, delete-orphan')


class Message(Base):
    """消息表"""
    __tablename__ = 'messages'
    
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey('conversations.id'), nullable=False)
    role = Column(String(20), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    tokens_used = Column(Integer, default=0)
    response_time = Column(Float)  # 响应时间(秒)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # RAG相关
    retrieval_context = Column(Text)  # 检索到的上下文(JSON)
    confidence_score = Column(Float)  # 置信度
    
    # GraphRAG相关
    graph_entities = Column(Text)  # 涉及的实体(JSON)
    graph_relations = Column(Text)  # 涉及的关系(JSON)
    
    # 关系
    conversation = relationship('Conversation', back_populates='messages')


class Feedback(Base):
    """用户反馈表"""
    __tablename__ = 'feedbacks'
    
    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(Integer, ForeignKey('messages.id'))
    rating = Column(Integer)  # 1-5星评分
    comment = Column(Text)
    is_helpful = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())