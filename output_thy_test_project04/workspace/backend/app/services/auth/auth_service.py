"""
认证服务
处理用户认证、授权和令牌管理
"""
from typing import Optional, Dict
from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from ...models.user import User, UserRole
from ...core.config import settings
import logging

logger = logging.getLogger(__name__)


class AuthService:
    """认证服务类"""
    
    def __init__(self):
        """初始化认证服务"""
        self.pwd_context = CryptContext(schemes=['bcrypt'], deprecated='auto')
        self.secret_key = settings.SECRET_KEY
        self.algorithm = settings.ALGORITHM
        self.access_token_expire_minutes = settings.ACCESS_TOKEN_EXPIRE_MINUTES
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """
        验证密码
        Args:
            plain_password: 明文密码
            hashed_password: 哈希密码
        Returns:
            是否匹配
        """
        return self.pwd_context.verify(plain_password, hashed_password)
    
    def get_password_hash(self, password: str) -> str:
        """
        生成密码哈希
        Args:
            password: 明文密码
        Returns:
            哈希密码
        """
        return self.pwd_context.hash(password)
    
    def create_access_token(
        self,
        data: Dict,
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """
        创建访问令牌
        Args:
            data: 要编码的数据
            expires_delta: 过期时间增量
        Returns:
            JWT令牌
        """
        to_encode = data.copy()
        
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=self.access_token_expire_minutes)
        
        to_encode.update({'exp': expire})
        
        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt
    
    def decode_token(self, token: str) -> Optional[Dict]:
        """
        解码令牌
        Args:
            token: JWT令牌
        Returns:
            解码后的数据
        """
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except JWTError as e:
            logger.error(f'令牌解码失败: {e}')
            return None
    
    def authenticate_user(
        self,
        db: Session,
        username: str,
        password: str
    ) -> Optional[User]:
        """
        认证用户
        Args:
            db: 数据库会话
            username: 用户名
            password: 密码
        Returns:
            用户对象或None
        """
        user = db.query(User).filter(User.username == username).first()
        
        if not user:
            return None
        
        if not self.verify_password(password, user.hashed_password):
            return None
        
        return user
    
    def create_user(
        self,
        db: Session,
        username: str,
        email: str,
        password: str,
        full_name: Optional[str] = None,
        role: UserRole = UserRole.USER
    ) -> User:
        """
        创建新用户
        Args:
            db: 数据库会话
            username: 用户名
            email: 邮箱
            password: 密码
            full_name: 全名
            role: 角色
        Returns:
            创建的用户对象
        """
        hashed_password = self.get_password_hash(password)
        
        user = User(
            username=username,
            email=email,
            hashed_password=hashed_password,
            full_name=full_name,
            role=role
        )
        
        db.add(user)
        db.commit()
        db.refresh(user)
        
        logger.info(f'创建新用户: {username}')
        return user
    
    def get_current_user(
        self,
        db: Session,
        token: str
    ) -> Optional[User]:
        """
        获取当前用户
        Args:
            db: 数据库会话
            token: JWT令牌
        Returns:
            用户对象或None
        """
        payload = self.decode_token(token)
        
        if payload is None:
            return None
        
        username: str = payload.get('sub')
        
        if username is None:
            return None
        
        user = db.query(User).filter(User.username == username).first()
        
        return user
    
    def is_admin(self, user: User) -> bool:
        """
        检查用户是否为管理员
        Args:
            user: 用户对象
        Returns:
            是否为管理员
        """
        return user.role == UserRole.ADMIN


# 全局单例
_auth_service: Optional[AuthService] = None


def get_auth_service() -> AuthService:
    """获取认证服务单例"""
    global _auth_service
    if _auth_service is None:
        _auth_service = AuthService()
    return _auth_service