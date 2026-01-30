from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..core.database import Base

class Conversation(Base):
    __tablename__ = 'conversations'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    title = Column(String(200))
    status = Column(String(20), default='active')  # active, archived, deleted
    
    # 会话元数据
    session_id = Column(String(100), unique=True, index=True)
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    ended_at = Column(DateTime(timezone=True))
    last_activity = Column(DateTime(timezone=True), server_default=func.now())
    
    # 统计信息
    message_count = Column(Integer, default=0)
    satisfaction_score = Column(Float)
    
    # 关系
    user = relationship('User', back_populates='conversations')
    messages = relationship('Message', back_populates='conversation', cascade='all, delete-orphan')

class Message(Base):
    __tablename__ = 'messages'
    
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey('conversations.id'), nullable=False)
    role = Column(String(20), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    
    # 消息元数据
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    tokens_used = Column(Integer)
    model_used = Column(String(50))
    
    # RAG相关信息
    retrieval_context = Column(Text)  # JSON字符串，存储检索到的上下文
    sources_used = Column(Text)  # JSON字符串，存储来源文档
    confidence_score = Column(Float)
    
    # 反馈
    feedback = Column(Integer)  # 1: 有帮助, -1: 无帮助, 0: 未评价
    feedback_comment = Column(Text)
    
    # 关系
    conversation = relationship('Conversation', back_populates='messages')