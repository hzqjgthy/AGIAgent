from typing import Generator, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from app.core.config import settings
from app.db.database import get_db
from app.models.user import User
from loguru import logger

# OAuth2密码模式
oauth2_scheme = OAuth2PasswordBearer(tokenUrl='/api/auth/login')

def get_current_user(
    db: Session = Depends(get_db),
    token: str = Depends(oauth2_scheme)
) -> User:
    """
    获取当前登录用户
    
    Args:
        db: 数据库会话
        token: JWT token
        
    Returns:
        当前用户对象
        
    Raises:
        HTTPException: 认证失败时抛出401错误
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail='无法验证凭据',
        headers={'WWW-Authenticate': 'Bearer'},
    )
    
    try:
        # 解码JWT token
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        user_id: int = payload.get('sub')
        
        if user_id is None:
            raise credentials_exception
    except JWTError as e:
        logger.error(f'JWT decode error: {str(e)}')
        raise credentials_exception
    
    # 从数据库查询用户
    user = db.query(User).filter(User.id == user_id).first()
    
    if user is None:
        raise credentials_exception
    
    return user

def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    获取当前活跃用户
    
    Args:
        current_user: 当前用户
        
    Returns:
        活跃用户对象
        
    Raises:
        HTTPException: 用户被禁用时抛出400错误
    """
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='用户已被禁用'
        )
    return current_user

def get_current_admin_user(
    current_user: User = Depends(get_current_active_user)
) -> User:
    """
    获取当前管理员用户
    
    Args:
        current_user: 当前用户
        
    Returns:
        管理员用户对象
        
    Raises:
        HTTPException: 非管理员用户抛出403错误
    """
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='权限不足，需要管理员权限'
        )
    return current_user

class OptionalAuth:
    """可选认证依赖"""
    
    async def __call__(
        self,
        db: Session = Depends(get_db),
        token: Optional[str] = Depends(oauth2_scheme)
    ) -> Optional[User]:
        """
        可选的用户认证
        
        Args:
            db: 数据库会话
            token: JWT token（可选）
            
        Returns:
            用户对象或None
        """
        if token is None:
            return None
        
        try:
            payload = jwt.decode(
                token,
                settings.SECRET_KEY,
                algorithms=[settings.ALGORITHM]
            )
            user_id: int = payload.get('sub')
            
            if user_id is None:
                return None
            
            user = db.query(User).filter(User.id == user_id).first()
            return user
        except JWTError:
            return None

optional_auth = OptionalAuth()
async def get_current_user_from_token(token: str) -> Optional[User]:
    """
    从Token获取用户（用于WebSocket认证）
    
    Args:
        token: JWT Token
        
    Returns:
        用户对象或None
    """
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        user_id: int = payload.get('sub')
        if user_id is None:
            return None
        
        from app.db.database import SessionLocal
        db = SessionLocal()
        try:
            user = db.query(User).filter(User.id == user_id).first()
            return user
        finally:
            db.close()
    except JWTError:
        return None