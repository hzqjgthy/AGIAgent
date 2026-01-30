"""
对话模型
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum
from ..core.database import Base


class ConversationStatus(enum.Enum):
    """对话状态"""
    ACTIVE = "active"
    CLOSED = "closed"
    ARCHIVED = "archived"


class Conversation(Base):
    """对话表"""
    __tablename__ = "conversations"
    
    id = Column(Integer, primary_key=True, index=True, comment='对话ID')
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True, comment='用户ID')
    title = Column(String(200), nullable=True, comment='对话标题')
    status = Column(Enum(ConversationStatus), default=ConversationStatus.ACTIVE, comment='对话状态')
    session_id = Column(String(100), unique=True, index=True, nullable=False, comment='会话ID')
    
    # 元数据
    meta_data = Column(Text, nullable=True, comment='元数据JSON')
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment='创建时间')
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment='更新时间')
    
    # 关系
    user = relationship("User", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f'<Conversation {self.session_id}>'


class MessageRole(enum.Enum):
    """消息角色"""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class Message(Base):
    """消息表"""
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, index=True, comment='消息ID')
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False, index=True, comment='对话ID')
    role = Column(Enum(MessageRole), nullable=False, comment='消息角色')
    content = Column(Text, nullable=False, comment='消息内容')
    
    # RAG相关
    source_documents = Column(Text, nullable=True, comment='引用的文档ID列表JSON')
    retrieval_score = Column(String(50), nullable=True, comment='检索分数')
    
    # 用户反馈
    feedback = Column(Integer, nullable=True, comment='用户反馈评分1-5')
    
    # 元数据
    tokens_used = Column(Integer, nullable=True, comment='使用的token数')
    meta_data = Column(Text, nullable=True, comment='元数据JSON')
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment='创建时间')
    
    # 关系
    conversation = relationship("Conversation", back_populates="messages")
    
    def __repr__(self):
        return f'<Message {self.id} {self.role.value}>'