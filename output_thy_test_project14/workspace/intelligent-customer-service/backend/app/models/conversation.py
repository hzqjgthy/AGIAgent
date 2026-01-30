"""
对话模型
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.db.database import Base


class Conversation(Base):
    """对话会话表"""
    __tablename__ = 'conversations'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    title = Column(String(255))  # 会话标题（可选）
    session_id = Column(String(100), unique=True, index=True)  # 唯一会话ID
    
    # 会话状态
    status = Column(String(20), default='active')  # active, archived, deleted
    
    # 统计信息
    message_count = Column(Integer, default=0)
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 关系
    user = relationship('User', backref='conversations')
    messages = relationship('Message', backref='conversation', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Conversation {self.session_id}>'


class Message(Base):
    """消息表"""
    __tablename__ = 'messages'
    
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey('conversations.id'), nullable=False)
    
    # 消息内容
    role = Column(String(20), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    
    # RAG相关信息
    retrieved_documents = Column(Text)  # JSON格式，存储检索到的文档ID
    retrieved_chunks = Column(Text)  # JSON格式，存储检索到的文本块
    
    # GraphRAG相关信息
    graph_entities = Column(Text)  # JSON格式，存储图中的实体
    graph_relations = Column(Text)  # JSON格式，存储图中的关系
    
    # 质量指标
    relevance_score = Column(Float)  # 相关性得分
    confidence_score = Column(Float)  # 置信度
    sentiment = Column(String(20))  # 情感分析结果
    
    # Token使用情况
    prompt_tokens = Column(Integer)
    completion_tokens = Column(Integer)
    total_tokens = Column(Integer)
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f'<Message {self.role}:{self.id}>'