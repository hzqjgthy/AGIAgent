"""
用户相关的Pydantic模式
"""

from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


class UserBase(BaseModel):
    """用户基础模式"""
    username: str = Field(..., min_length=3, max_length=50, description='用户名')
    email: EmailStr = Field(..., description='邮箱')
    full_name: Optional[str] = Field(None, max_length=100, description='全名')
    bio: Optional[str] = Field(None, description='个人简介')


class UserCreate(UserBase):
    """用户创建模式"""
    password: str = Field(..., min_length=6, max_length=50, description='密码')


class UserUpdate(BaseModel):
    """用户更新模式"""
    full_name: Optional[str] = None
    bio: Optional[str] = None
    avatar: Optional[str] = None


class UserInDB(UserBase):
    """数据库中的用户模式"""
    id: int
    is_active: bool
    is_superuser: bool
    role: str
    avatar: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]
    last_login: Optional[datetime]
    
    class Config:
        from_attributes = True


class User(UserInDB):
    """返回给客户端的用户模式"""
    pass


class UserLogin(BaseModel):
    """用户登录模式"""
    username: str = Field(..., description='用户名或邮箱')
    password: str = Field(..., description='密码')


class Token(BaseModel):
    """JWT令牌模式"""
    access_token: str
    token_type: str = 'bearer'
    user: User


class TokenData(BaseModel):
    """令牌数据模式"""
    username: Optional[str] = None
    user_id: Optional[int] = None