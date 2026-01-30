from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Float
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base

class Conversation(Base):
    """对话模型"""
    __tablename__ = 'conversations'
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200))
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    session_id = Column(String(100), unique=True, index=True)
    knowledge_base_id = Column(Integer, ForeignKey('knowledge_bases.id'))
    settings = Column(JSON, default={})  # 对话设置，如temperature、max_tokens等
    metadata = Column(JSON, default={})  # 额外元数据
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 关系
    user = relationship('User', back_populates='conversations')
    messages = relationship('Message', back_populates='conversation', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Conversation {self.session_id}>'

class Message(Base):
    """消息模型"""
    __tablename__ = 'messages'
    
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey('conversations.id'), nullable=False)
    role = Column(String(20), nullable=False)  # 'user', 'assistant', 'system'
    content = Column(Text, nullable=False)
    
    # RAG相关信息
    retrieval_context = Column(JSON)  # 检索到的上下文
    graph_context = Column(JSON)  # 图检索上下文
    sources = Column(JSON)  # 来源文档信息
    
    # 生成相关信息
    model_used = Column(String(50))
    tokens_used = Column(Integer)
    latency = Column(Float)  # 响应延迟（秒）
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关系
    conversation = relationship('Conversation', back_populates='messages')
    
    def __repr__(self):
        return f'<Message {self.role}: {self.content[:50]}>'

class Feedback(Base):
    """反馈模型"""
    __tablename__ = 'feedback'
    
    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(Integer, ForeignKey('messages.id'), nullable=False)
    rating = Column(Integer)  # 1-5星评分
    comment = Column(Text)
    is_helpful = Column(Integer)  # 1:有帮助, 0:无帮助, -1:未评价
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f'<Feedback {self.message_id}: {self.rating}>'