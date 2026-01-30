from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from database import get_db
from models import User
from config import settings

# 密码加密上下文
pwd_context = CryptContext(schemes=['bcrypt'], deprecated='auto')

# OAuth2密码模式
oauth2_scheme = OAuth2PasswordBearer(tokenUrl='/api/v1/auth/login')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """获取密码哈希"""
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """创建访问令牌"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({'exp': expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    """获取当前用户"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail='无法验证凭据',
        headers={'WWW-Authenticate': 'Bearer'},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username: str = payload.get('sub')
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        raise credentials_exception
    
    return user


async def get_current_active_user(current_user: User = Depends(get_current_user)):
    """获取当前活跃用户"""
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail='用户账号未激活')
    return current_user


def generate_session_id() -> str:
    """生成会话ID"""
    import uuid
    return str(uuid.uuid4())


def calculate_confidence_score(retrieval_results: list) -> float:
    """计算置信度分数"""
    if not retrieval_results:
        return 0.0
    
    # 基于检索结果的相关性分数计算置信度
    scores = [result.get('score', 0) for result in retrieval_results]
    if not scores:
        return 0.0
    
    avg_score = sum(scores) / len(scores)
    return min(avg_score, 1.0)


def format_sources(retrieval_results: list) -> list:
    """格式化检索结果为源引用"""
    sources = []
    seen = set()
    
    for result in retrieval_results:
        source_id = result.get('id', '')
        if source_id not in seen:
            sources.append({
                'id': source_id,
                'title': result.get('title', '未知'),
                'content': result.get('content', '')[:200] + '...' if len(result.get('content', '')) > 200 else result.get('content', ''),
                'score': result.get('score', 0),
                'metadata': result.get('metadata', {})
            })
            seen.add(source_id)
    
    return sources