from typing import Optional
from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from ..models.models import User
from ..core.config import settings
from loguru import logger

# 密码加密上下文
pwd_context = CryptContext(schemes=['bcrypt'], deprecated='auto')

class AuthService:
    """用户认证服务"""
    
    def __init__(self):
        self.secret_key = settings.SECRET_KEY
        self.algorithm = settings.ALGORITHM
        self.access_token_expire_minutes = settings.ACCESS_TOKEN_EXPIRE_MINUTES
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """验证密码"""
        return pwd_context.verify(plain_password, hashed_password)
    
    def get_password_hash(self, password: str) -> str:
        """密码哈希"""
        return pwd_context.hash(password)
    
    def create_access_token(self, data: dict, expires_delta: Optional[timedelta] = None) -> str:
        """创建访问令牌"""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=self.access_token_expire_minutes)
        
        to_encode.update({'exp': expire})
        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt
    
    def verify_token(self, token: str) -> Optional[dict]:
        """验证令牌"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except JWTError as e:
            logger.error(f'令牌验证失败: {str(e)}')
            return None
    
    def authenticate_user(self, db: Session, username: str, password: str) -> Optional[User]:
        """验证用户"""
        try:
            user = db.query(User).filter(User.username == username).first()
            if not user:
                return None
            if not self.verify_password(password, user.hashed_password):
                return None
            return user
        except Exception as e:
            logger.error(f'用户认证失败: {str(e)}')
            return None
    
    def create_user(
        self, 
        db: Session, 
        username: str, 
        email: str, 
        password: str,
        full_name: Optional[str] = None
    ) -> Optional[User]:
        """创建新用户"""
        try:
            # 检查用户名是否已存在
            existing_user = db.query(User).filter(User.username == username).first()
            if existing_user:
                raise ValueError('用户名已存在')
            
            # 检查邮箱是否已存在
            existing_email = db.query(User).filter(User.email == email).first()
            if existing_email:
                raise ValueError('邮箱已被使用')
            
            # 创建新用户
            hashed_password = self.get_password_hash(password)
            user = User(
                username=username,
                email=email,
                hashed_password=hashed_password,
                full_name=full_name,
                is_active=True
            )
            
            db.add(user)
            db.commit()
            db.refresh(user)
            
            logger.info(f'创建新用户: {username}')
            return user
            
        except Exception as e:
            logger.error(f'创建用户失败: {str(e)}')
            db.rollback()
            raise
    
    def get_user_by_username(self, db: Session, username: str) -> Optional[User]:
        """通过用户名获取用户"""
        try:
            user = db.query(User).filter(User.username == username).first()
            return user
        except Exception as e:
            logger.error(f'获取用户失败: {str(e)}')
            return None
    
    def get_user_by_id(self, db: Session, user_id: int) -> Optional[User]:
        """通过ID获取用户"""
        try:
            user = db.query(User).filter(User.id == user_id).first()
            return user
        except Exception as e:
            logger.error(f'获取用户失败: {str(e)}')
            return None
    
    def update_user(
        self, 
        db: Session, 
        user_id: int,
        email: Optional[str] = None,
        full_name: Optional[str] = None,
        password: Optional[str] = None
    ) -> Optional[User]:
        """更新用户信息"""
        try:
            user = self.get_user_by_id(db, user_id)
            if not user:
                return None
            
            if email:
                # 检查邮箱是否被其他用户使用
                existing = db.query(User).filter(
                    User.email == email,
                    User.id != user_id
                ).first()
                if existing:
                    raise ValueError('邮箱已被使用')
                user.email = email
            
            if full_name:
                user.full_name = full_name
            
            if password:
                user.hashed_password = self.get_password_hash(password)
            
            user.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(user)
            
            logger.info(f'更新用户信息: ID={user_id}')
            return user
            
        except Exception as e:
            logger.error(f'更新用户失败: {str(e)}')
            db.rollback()
            raise
    
    def delete_user(self, db: Session, user_id: int) -> bool:
        """删除用户"""
        try:
            user = self.get_user_by_id(db, user_id)
            if not user:
                return False
            
            db.delete(user)
            db.commit()
            
            logger.info(f'删除用户: ID={user_id}')
            return True
            
        except Exception as e:
            logger.error(f'删除用户失败: {str(e)}')
            db.rollback()
            return False

# 全局认证服务实例
auth_service = AuthService()