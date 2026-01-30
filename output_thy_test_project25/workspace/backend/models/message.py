from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum
from database import Base

class MessageRole(str, enum.Enum):
    '''消息角色枚举'''
    USER = 'user'
    ASSISTANT = 'assistant'
    SYSTEM = 'system'

class Message(Base):
    '''消息模型'''
    __tablename__ = 'messages'
    
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey('conversations.id'), nullable=False, comment='会话ID')
    role = Column(Enum(MessageRole), nullable=False, comment='角色')
    content = Column(Text, nullable=False, comment='消息内容')
    sources = Column(Text, comment='来源信息(JSON格式)')
    tokens_used = Column(Integer, comment='使用的token数')
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment='创建时间')
    
    # 关联会话
    conversation = relationship('Conversation', back_populates='messages')
    
    def __repr__(self):
        return f'<Message {self.role}: {self.content[:50]}>'