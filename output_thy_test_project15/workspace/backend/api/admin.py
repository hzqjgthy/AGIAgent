'''
管理员API路由
'''
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from loguru import logger
from datetime import datetime, timedelta

from database import get_db
from models import User, Conversation, Message, KnowledgeBase, Document, SystemLog, Analytics
from schemas import UserResponse, ConversationResponse, KnowledgeBaseResponse, ResponseModel
from api.auth import get_current_active_user

router = APIRouter()

async def get_admin_user(current_user: User = Depends(get_current_active_user)) -> User:
    '''验证管理员权限'''
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='需要管理员权限'
        )
    return current_user

@router.get('/users', response_model=List[UserResponse])
async def get_all_users(
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    '''获取所有用户'''
    users = db.query(User).offset(skip).limit(limit).all()
    return users

@router.put('/users/{user_id}/status')
async def toggle_user_status(
    user_id: int,
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    '''切换用户状态'''
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='用户不存在'
        )
    
    user.is_active = not user.is_active
    db.commit()
    
    logger.info(f'管理员 {current_user.username} 修改用户 {user_id} 状态为 {user.is_active}')
    return {'message': '用户状态已更新', 'is_active': user.is_active}

@router.get('/statistics')
async def get_system_statistics(
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    '''获取系统统计信息'''
    # 统计各种数据
    total_users = db.query(User).count()
    active_users = db.query(User).filter(User.is_active == True).count()
    
    total_conversations = db.query(Conversation).count()
    active_conversations = db.query(Conversation).filter(Conversation.is_active == True).count()
    
    total_messages = db.query(Message).count()
    
    total_knowledge_bases = db.query(KnowledgeBase).filter(KnowledgeBase.is_active == True).count()
    total_documents = db.query(Document).filter(Document.is_active == True).count()
    
    # 今日新增
    today = datetime.now().date()
    today_users = db.query(User).filter(
        db.func.date(User.created_at) == today
    ).count()
    
    today_conversations = db.query(Conversation).filter(
        db.func.date(Conversation.created_at) == today
    ).count()
    
    today_messages = db.query(Message).filter(
        db.func.date(Message.created_at) == today
    ).count()
    
    return {
        'users': {
            'total': total_users,
            'active': active_users,
            'today_new': today_users
        },
        'conversations': {
            'total': total_conversations,
            'active': active_conversations,
            'today_new': today_conversations
        },
        'messages': {
            'total': total_messages,
            'today_new': today_messages
        },
        'knowledge': {
            'knowledge_bases': total_knowledge_bases,
            'documents': total_documents
        }
    }

@router.get('/conversations', response_model=List[ConversationResponse])
async def get_all_conversations(
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    '''获取所有对话'''
    conversations = db.query(Conversation).order_by(
        Conversation.created_at.desc()
    ).offset(skip).limit(limit).all()
    
    # 添加消息计数
    for conv in conversations:
        conv.message_count = db.query(Message).filter(
            Message.conversation_id == conv.id
        ).count()
    
    return conversations

@router.delete('/conversations/{conversation_id}')
async def delete_conversation_admin(
    conversation_id: int,
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    '''管理员删除对话'''
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='对话不存在'
        )
    
    db.delete(conversation)
    db.commit()
    
    logger.info(f'管理员 {current_user.username} 删除对话 {conversation_id}')
    return {'message': '对话已删除'}

@router.get('/logs')
async def get_system_logs(
    skip: int = 0,
    limit: int = 100,
    level: str = None,
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    '''获取系统日志'''
    query = db.query(SystemLog)
    
    if level:
        query = query.filter(SystemLog.level == level.upper())
    
    logs = query.order_by(SystemLog.created_at.desc()).offset(skip).limit(limit).all()
    
    return [
        {
            'id': log.id,
            'level': log.level,
            'module': log.module,
            'message': log.message,
            'details': log.details,
            'created_at': log.created_at
        }
        for log in logs
    ]

@router.post('/logs')
async def create_log(
    level: str,
    module: str,
    message: str,
    details: dict = None,
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    '''创建系统日志'''
    log = SystemLog(
        level=level.upper(),
        module=module,
        message=message,
        details=details
    )
    
    db.add(log)
    db.commit()
    
    return {'message': '日志已记录'}