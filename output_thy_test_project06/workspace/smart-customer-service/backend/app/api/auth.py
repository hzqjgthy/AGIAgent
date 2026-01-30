from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from jose import jwt
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr
from app.core.config import settings
from app.db.database import get_db
from app.models.user import User
from loguru import logger

router = APIRouter(prefix='/auth', tags=['认证'])

# 密码加密上下文
pwd_context = CryptContext(schemes=['bcrypt'], deprecated='auto')

class UserRegister(BaseModel):
    """用户注册请求"""
    username: str
    email: EmailStr
    password: str
    full_name: Optional[str] = None

class UserLogin(BaseModel):
    """用户登录请求"""
    username: str
    password: str

class Token(BaseModel):
    """Token响应"""
    access_token: str
    token_type: str = 'bearer'
    user: dict

class UserResponse(BaseModel):
    """用户信息响应"""
    id: int
    username: str
    email: str
    full_name: Optional[str]
    is_admin: bool
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    """生成密码哈希"""
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """创建访问令牌"""
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({'exp': expire})
    encoded_jwt = jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )
    
    return encoded_jwt

@router.post('/register', response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserRegister, db: Session = Depends(get_db)):
    """
    用户注册
    
    Args:
        user_data: 注册信息
        db: 数据库会话
        
    Returns:
        创建的用户信息
        
    Raises:
        HTTPException: 用户名或邮箱已存在时抛出400错误
    """
    try:
        # 检查用户名是否存在
        existing_user = db.query(User).filter(
            User.username == user_data.username
        ).first()
        
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='用户名已存在'
            )
        
        # 检查邮箱是否存在
        existing_email = db.query(User).filter(
            User.email == user_data.email
        ).first()
        
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='邮箱已被注册'
            )
        
        # 创建新用户
        hashed_password = get_password_hash(user_data.password)
        
        new_user = User(
            username=user_data.username,
            email=user_data.email,
            hashed_password=hashed_password,
            full_name=user_data.full_name
        )
        
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        logger.info(f'✅ New user registered: {new_user.username}')
        
        return new_user
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f'❌ Registration failed: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail='注册失败，请稍后重试'
        )

@router.post('/login', response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """
    用户登录（OAuth2表单）
    
    Args:
        form_data: OAuth2表单数据（username和password）
        db: 数据库会话
        
    Returns:
        访问令牌和用户信息
        
    Raises:
        HTTPException: 用户名或密码错误时抛出401错误
    """
    try:
        # 查找用户
        user = db.query(User).filter(User.username == form_data.username).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail='用户名或密码错误',
                headers={'WWW-Authenticate': 'Bearer'},
            )
        
        # 验证密码
        if not verify_password(form_data.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail='用户名或密码错误',
                headers={'WWW-Authenticate': 'Bearer'},
            )
        
        # 检查用户是否被禁用
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail='账户已被禁用'
            )
        
        # 更新最后登录时间
        user.last_login = datetime.utcnow()
        db.commit()
        
        # 创建访问令牌
        access_token = create_access_token(
            data={'sub': str(user.id)},
            expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        
        logger.info(f'✅ User logged in: {user.username}')
        
        return {
            'access_token': access_token,
            'token_type': 'bearer',
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'full_name': user.full_name,
                'is_admin': user.is_admin,
                'is_active': user.is_active
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'❌ Login failed: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail='登录失败，请稍后重试'
        )

@router.get('/me', response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_db)):
    """
    获取当前用户信息
    
    Args:
        current_user: 当前用户（从token中解析）
        
    Returns:
        用户信息
    """
    return current_user

@router.post('/logout')
async def logout():
    """
    用户登出
    
    Note:
        由于使用JWT无状态认证，登出主要在客户端删除token
        服务端可以添加token黑名单机制（如果需要）
    """
    return {'message': '登出成功'}