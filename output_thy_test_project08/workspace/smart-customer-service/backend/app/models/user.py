"""
用户模型
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from sqlalchemy.sql import func
from ..core.database import Base


class User(Base):
    """用户表"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True, comment='用户ID')
    username = Column(String(50), unique=True, index=True, nullable=False, comment='用户名')
    email = Column(String(100), unique=True, index=True, nullable=True, comment='邮箱')
    hashed_password = Column(String(200), nullable=False, comment='哈希密码')
    full_name = Column(String(100), nullable=True, comment='全名')
    is_active = Column(Boolean, default=True, comment='是否激活')
    is_superuser = Column(Boolean, default=False, comment='是否超级管理员')
    phone = Column(String(20), nullable=True, comment='手机号')
    avatar = Column(String(500), nullable=True, comment='头像URL')
    bio = Column(Text, nullable=True, comment='个人简介')
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment='创建时间')
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment='更新时间')
    last_login = Column(DateTime(timezone=True), nullable=True, comment='最后登录时间')
    
    def __repr__(self):
        return f'<User {self.username}>'