from fastapi import APIRouter, HTTPException
from typing import List, Dict
from datetime import datetime, timedelta
from loguru import logger

router = APIRouter()

@router.get('/dashboard')
async def get_dashboard_stats():
    '''获取仪表板统计数据'''
    try:
        return {
            'total_conversations': 156,
            'active_users': 45,
            'avg_response_time': 2.3,
            'satisfaction_rate': 0.89,
            'rag_usage': 0.75,
            'graphrag_usage': 0.45,
            'daily_stats': {
                'today': 34,
                'yesterday': 28,
                'last_week': 198
            }
        }
    except Exception as e:
        logger.error(f'获取统计失败: {e}')
        raise HTTPException(status_code=500, detail=str(e))

@router.get('/conversations/trend')
async def get_conversation_trend():
    '''获取对话趋势'''
    try:
        return {
            'dates': ['2025-01-15', '2025-01-16', '2025-01-17', '2025-01-18', '2025-01-19', '2025-01-20', '2025-01-21'],
            'counts': [23, 31, 28, 35, 42, 38, 45],
            'rag_used': [18, 25, 22, 29, 35, 30, 38],
            'graphrag_used': [10, 15, 12, 18, 22, 20, 25]
        }
    except Exception as e:
        logger.error(f'获取趋势失败: {e}')
        raise HTTPException(status_code=500, detail=str(e))

@router.get('/intents/distribution')
async def get_intent_distribution():
    '''获取意图分布'''
    try:
        return {
            'product_inquiry': 35,
            'technical_support': 28,
            'billing_question': 18,
            'complaint': 8,
            'feedback': 6,
            'other': 5
        }
    except Exception as e:
        logger.error(f'获取意图分布失败: {e}')
        raise HTTPException(status_code=500, detail=str(e))

@router.get('/satisfaction/scores')
async def get_satisfaction_scores():
    '''获取满意度评分'''
    try:
        return {
            'average_score': 4.3,
            'distribution': {
                '5_stars': 89,
                '4_stars': 45,
                '3_stars': 12,
                '2_stars': 6,
                '1_star': 4
            },
            'recent_feedback': [
                {'score': 5, 'comment': '回复非常准确！'},
                {'score': 4, 'comment': '解决了我的问题'},
                {'score': 5, 'comment': '速度快，答案专业'}
            ]
        }
    except Exception as e:
        logger.error(f'获取满意度失败: {e}')
        raise HTTPException(status_code=500, detail=str(e))

@router.get('/performance/metrics')
async def get_performance_metrics():
    '''获取性能指标'''
    try:
        return {
            'avg_response_time': 2.3,
            'resolution_rate': 0.87,
            'escalation_rate': 0.08,
            'first_contact_resolution': 0.72,
            'system_health': 'healthy',
            'uptime_percentage': 99.8
        }
    except Exception as e:
        logger.error(f'获取性能指标失败: {e}')
        raise HTTPException(status_code=500, detail=str(e))
