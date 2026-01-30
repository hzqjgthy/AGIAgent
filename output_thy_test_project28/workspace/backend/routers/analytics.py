from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from datetime import datetime, timedelta

from database import get_db
from models import User, ChatSession, Message, SystemMetrics, ChatLog
from schemas import AnalyticsMetrics, ChatAnalytics, SystemMetrics as SystemMetricsSchema
from utils import get_current_active_user

router = APIRouter()


@router.get('/dashboard', response_model=AnalyticsMetrics)
async def get_dashboard_metrics(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取仪表盘指标"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='权限不足'
        )
    
    # 总用户数
    total_users = db.query(func.count(User.id)).scalar()
    
    # 活跃会话数（最近24小时）
    active_sessions = db.query(func.count(ChatSession.id)).filter(
        ChatSession.updated_at >= datetime.utcnow() - timedelta(days=1)
    ).scalar()
    
    # 总消息数
    total_messages = db.query(func.count(Message.id)).scalar()
    
    # 平均响应时间（模拟数据）
    avg_response_time = 1.5  # 秒
    
    # 满意度率（模拟数据）
    satisfaction_rate = 0.85
    
    return AnalyticsMetrics(
        total_users=total_users,
        active_sessions=active_sessions,
        total_messages=total_messages,
        avg_response_time=avg_response_time,
        satisfaction_rate=satisfaction_rate
    )


@router.get('/chat-sessions/analytics', response_model=List[ChatAnalytics])
async def get_chat_analytics(
    skip: int = 0,
    limit: int = 50,
    days: int = 7,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取聊天会话分析数据"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='权限不足'
        )
    
    start_date = datetime.utcnow() - timedelta(days=days)
    
    sessions = db.query(ChatSession).filter(
        ChatSession.created_at >= start_date
    ).order_by(ChatSession.created_at.desc()).offset(skip).limit(limit).all()
    
    analytics_list = []
    for session in sessions:
        message_count = db.query(func.count(Message.id)).filter(
            Message.session_id == session.session_id
        ).scalar()
        
        analytics = ChatAnalytics(
            session_id=session.session_id,
            message_count=message_count,
            start_time=session.created_at,
            end_time=session.updated_at,
            satisfaction_score=None,  # 可以从ChatLog表获取
            sentiment=None,
            resolved=message_count > 2  # 简单的判断逻辑
        )
        analytics_list.append(analytics)
    
    return analytics_list


@router.get('/metrics/timeline')
async def get_metrics_timeline(
    metric_name: str = 'active_users',
    days: int = 7,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取指标时间线数据"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='权限不足'
        )
    
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # 从系统指标表获取数据
    metrics = db.query(SystemMetrics).filter(
        SystemMetrics.metric_name == metric_name,
        SystemMetrics.timestamp >= start_date
    ).order_by(SystemMetrics.timestamp.asc()).all()
    
    timeline_data = []
    for metric in metrics:
        timeline_data.append({
            'timestamp': metric.timestamp.isoformat(),
            'value': metric.metric_value,
            'metadata': metric.metadata
        })
    
    return {
        'metric_name': metric_name,
        'timeline': timeline_data,
        'total_points': len(timeline_data)
    }


@router.post('/metrics/record')
async def record_metric(
    metric_name: str,
    metric_value: float,
    metadata: Optional[dict] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """记录系统指标"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='权限不足'
        )
    
    metric = SystemMetrics(
        metric_name=metric_name,
        metric_value=metric_value,
        metadata=metadata or {}
    )
    
    db.add(metric)
    db.commit()
    
    return {'message': '指标已记录', 'metric_id': metric.id}


@router.get('/popular-topics')
async def get_popular_topics(
    days: int = 7,
    limit: int = 10,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取热门话题（基于用户消息）"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='权限不足'
        )
    
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # 获取最近的消息
    messages = db.query(Message).filter(
        Message.role == 'user',
        Message.created_at >= start_date
    ).all()
    
    # 简单的关键词提取（实际应该使用更复杂的NLP）
    from collections import Counter
    import re
    
    words = []
    for message in messages:
        # 提取中文和英文单词
        tokens = re.findall(r'[\u4e00-\u9fff]+|[a-zA-Z]+', message.content)
        words.extend([token.lower() for token in tokens if len(token) > 1])
    
    word_freq = Counter(words)
    popular_topics = word_freq.most_common(limit)
    
    return {
        'topics': [{'word': word, 'count': count} for word, count in popular_topics],
        'period_days': days
    }


@router.get('/user-activity')
async def get_user_activity(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取当前用户的活动统计"""
    # 用户会话数
    session_count = db.query(func.count(ChatSession.id)).filter(
        ChatSession.user_id == current_user.id
    ).scalar()
    
    # 用户消息数
    message_count = db.query(func.count(Message.id)).filter(
        Message.user_id == current_user.id,
        Message.role == 'user'
    ).scalar()
    
    # 最近活动
    recent_sessions = db.query(ChatSession).filter(
        ChatSession.user_id == current_user.id
    ).order_by(ChatSession.updated_at.desc()).limit(5).all()
    
    recent_activity = []
    for session in recent_sessions:
        msg_count = db.query(func.count(Message.id)).filter(
            Message.session_id == session.session_id
        ).scalar()
        
        recent_activity.append({
            'session_id': session.session_id,
            'title': session.title,
            'message_count': msg_count,
            'last_activity': session.updated_at.isoformat()
        })
    
    return {
        'total_sessions': session_count,
        'total_messages': message_count,
        'recent_activity': recent_activity
    }