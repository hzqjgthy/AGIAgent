from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
from passlib.context import CryptContext
from jose import jwt, JWTError
from datetime import datetime, timedelta
from loguru import logger

router = APIRouter()
pwd_context = CryptContext(schemes=['bcrypt'], deprecated='auto')
SECRET_KEY = 'your-secret-key-change-in-production'
ALGORITHM = 'HS256'

class UserLogin(BaseModel):
    username: str
    password: str

class UserRegister(BaseModel):
    username: str
    email: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    user: dict

@router.post('/register')
async def register(user: UserRegister):
    '''用户注册'''
    try:
        hashed_password = pwd_context.hash(user.password)
        logger.info(f'新用户注册: {user.username}')
        return {
            'status': 'success',
            'message': '注册成功',
            'username': user.username
        }
    except Exception as e:
        logger.error(f'注册失败: {e}')
        raise HTTPException(status_code=500, detail=str(e))

@router.post('/login')
async def login(user: UserLogin):
    '''用户登录'''
    try:
        # 简化版验证 - 生产环境应查询数据库
        if user.username == 'admin' and user.password == 'admin123':
            access_token = create_access_token(data={'sub': user.username})
            return {
                'access_token': access_token,
                'token_type': 'bearer',
                'user': {
                    'username': user.username,
                    'role': 'admin',
                    'permissions': ['read', 'write', 'delete']
                }
            }
        elif user.username == 'user' and user.password == 'user123':
            access_token = create_access_token(data={'sub': user.username})
            return {
                'access_token': access_token,
                'token_type': 'bearer',
                'user': {
                    'username': user.username,
                    'role': 'user',
                    'permissions': ['read', 'write']
                }
            }
        else:
            raise HTTPException(status_code=401, detail='用户名或密码错误')
    except JWTError:
        raise HTTPException(status_code=401, detail='认证失败')
    except Exception as e:
        logger.error(f'登录失败: {e}')
        raise HTTPException(status_code=500, detail=str(e))

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(hours=24)
    to_encode.update({'exp': expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt
