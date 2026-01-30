from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base

class Conversation(Base):
    '''会话模型'''
    __tablename__ = 'conversations'
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), unique=True, index=True, nullable=False, comment='会话ID')
    user_id = Column(String(100), comment='用户ID')
    title = Column(String(255), comment='会话标题')
    status = Column(String(50), default='active', comment='会话状态')
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment='创建时间')
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), comment='更新时间')
    
    # 关联消息
    messages = relationship('Message', back_populates='conversation', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Conversation {self.session_id}>'