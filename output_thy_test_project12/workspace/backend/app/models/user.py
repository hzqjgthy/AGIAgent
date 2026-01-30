from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..core.database import Base

class User(Base):
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100))
    role = Column(String(20), default='user')  # admin, support, user
    is_active = Column(Boolean, default=True)
    avatar_url = Column(String(255))
    phone = Column(String(20))
    bio = Column(Text)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_login = Column(DateTime(timezone=True))
    
    # 关系
    conversations = relationship('Conversation', back_populates='user', cascade='all, delete-orphan')
    knowledge_bases = relationship('KnowledgeBase', back_populates='owner', cascade='all, delete-orphan')
    documents = relationship('Document', back_populates='uploader', cascade='all, delete-orphan')
    feedbacks = relationship('Feedback', back_populates='user', cascade='all, delete-orphan')