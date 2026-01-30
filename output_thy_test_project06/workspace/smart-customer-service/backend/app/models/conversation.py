from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.database import Base
import enum

class ConversationStatus(str, enum.Enum):
    """对话状态枚举"""
    ACTIVE = 'active'
    CLOSED = 'closed'
    TRANSFERRED = 'transferred'

class Conversation(Base):
    """对话模型"""
    __tablename__ = 'conversations'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    title = Column(String(200))
    status = Column(SQLEnum(ConversationStatus), default=ConversationStatus.ACTIVE)
    session_id = Column(String(100), unique=True, index=True)
    
    # 评价和反馈
    rating = Column(Integer)  # 1-5星评分
    feedback = Column(Text)
    is_resolved = Column(Boolean, default=False)
    
    # 元数据
    metadata = Column(Text)  # JSON格式的额外信息
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    closed_at = Column(DateTime(timezone=True))
    
    # 关系
    user = relationship('User', back_populates='conversations')
    messages = relationship('Message', back_populates='conversation', cascade='all, delete-orphan')

class Message(Base):
    """消息模型"""
    __tablename__ = 'messages'
    
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey('conversations.id'), nullable=False)
    role = Column(String(20), nullable=False)  # 'user' 或 'assistant'
    content = Column(Text, nullable=False)
    
    # RAG相关信息
    retrieved_docs = Column(Text)  # JSON格式，存储检索到的文档ID
    confidence_score = Column(Float)  # 置信度分数
    
    # 意图和情感
    intent = Column(String(100))
    sentiment = Column(String(50))  # 'positive', 'neutral', 'negative'
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关系
    conversation = relationship('Conversation', back_populates='messages')