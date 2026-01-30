"""
聊天相关API路由
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional, Dict
from datetime import datetime
import logging

from app.services.chat_service import chat_service

logger = logging.getLogger(__name__)

router = APIRouter()

class MessageRequest(BaseModel):
    """消息请求模型"""
    message: str
    use_graphrag: bool = False
    conversation_id: Optional[str] = None

class MessageResponse(BaseModel):
    """消息响应模型"""
    response: str
    approach: str
    sources: List[str] = []
    entities_found: int = 0
    processing_time: float = 0.0
    timestamp: str

class ConversationHistory(BaseModel):
    """对话历史模型"""
    messages: List[Dict[str, str]]

@router.post('/send', response_model=MessageResponse)
async def send_message(request: MessageRequest) -> MessageResponse:
    """
    发送消息并获取响应
    
    Args:
        request: 消息请求对象
        
    Returns:
        响应消息
    """
    try:
        logger.info(f'收到消息请求: {request.message[:100]}')
        
        # 处理消息
        response = await chat_service.process_message(
            client_id=request.conversation_id or 'api_user',
            message=request.message,
            use_graphrag=request.use_graphrag
        )
        
        # 构建返回数据
        return MessageResponse(
            response=response.get('response', ''),
            approach=response.get('approach', 'Unknown'),
            sources=response.get('sources', []) or response.get('rag_sources', []),
            entities_found=response.get('entities_found', 0) or response.get('graph_entities', 0),
            processing_time=response.get('processing_time', 0.0),
            timestamp=response.get('timestamp', datetime.utcnow().isoformat())
        )
        
    except Exception as e:
        logger.error(f'处理消息失败: {str(e)}')
        raise HTTPException(status_code=500, detail=f'处理消息失败: {str(e)}')

@router.post('/hybrid', response_model=MessageResponse)
async def send_hybrid_message(request: MessageRequest) -> MessageResponse:
    """
    使用混合RAG+GraphRAG模式发送消息
    
    Args:
        request: 消息请求对象
        
    Returns:
        响应消息
    """
    try:
        logger.info(f'收到混合模式消息请求: {request.message[:100]}')
        
        # 处理消息
        response = await chat_service.process_with_hybrid(
            client_id=request.conversation_id or 'api_user',
            message=request.message
        )
        
        # 构建返回数据
        return MessageResponse(
            response=response.get('response', ''),
            approach=response.get('approach', 'Hybrid'),
            sources=response.get('rag_sources', []),
            entities_found=response.get('graph_entities', 0),
            processing_time=response.get('processing_time', 0.0),
            timestamp=response.get('timestamp', datetime.utcnow().isoformat())
        )
        
    except Exception as e:
        logger.error(f'混合模式处理失败: {str(e)}')
        raise HTTPException(status_code=500, detail=f'处理消息失败: {str(e)}')

@router.post('/stream')
async def send_message_stream(request: MessageRequest):
    """
    流式发送消息（SSE实现）
    
    Args:
        request: 消息请求对象
        
    Returns:
        流式响应
    """
    try:
        from fastapi.responses import StreamingResponse
        
        async def generate():
            """生成流式响应"""
            try:
                # 发送开始事件
                yield f'event: start\ndata: {{"status": "processing"}}\n\n'
                
                # 处理消息
                response = await chat_service.process_message(
                    client_id=request.conversation_id or 'api_user',
                    message=request.message,
                    use_graphrag=request.use_graphrag
                )
                
                # 发送响应片段
                content = response.get('response', '')
                for i, char in enumerate(content):
                    if i % 10 == 0:  # 每10个字符发送一次
                        yield f'event: chunk\ndata: {{"content": "{char}"}}\n\n'
                
                # 发送完成事件
                yield f'event: end\ndata: {{"approach": "{response.get("approach", "")}", "processing_time": {response.get("processing_time", 0)}}}\n\n'
                
            except Exception as e:
                logger.error(f'流式生成失败: {str(e)}')
                yield f'event: error\ndata: {{"error": "{str(e)}"}}\n\n'
        
        return StreamingResponse(
            generate(),
            media_type='text/event-stream',
            headers={
                'Cache-Control': 'no-cache',
                'Connection': 'keep-alive',
            }
        )
        
    except Exception as e:
        logger.error(f'流式消息失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))

@router.get('/history/{conversation_id}')
async def get_conversation_history(conversation_id: str, limit: int = 20) -> Dict:
    """
    获取对话历史
    
    Args:
        conversation_id: 对话ID
        limit: 返回消息数量限制
        
    Returns:
        对话历史
    """
    try:
        # 这里可以从数据库获取历史记录
        # 简化实现：返回空列表
        return {
            'conversation_id': conversation_id,
            'messages': [],
            'total_count': 0
        }
    except Exception as e:
        logger.error(f'获取对话历史失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))