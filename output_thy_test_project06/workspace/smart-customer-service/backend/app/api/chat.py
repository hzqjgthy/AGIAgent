from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime
from app.core.config import settings
from app.db.database import get_db
from app.models.user import User
from app.models.conversation import Conversation, Message
from app.api.deps import get_current_active_user
from app.services.graphrag.graphrag_service import get_graphrag_service
from app.services.rag.rag_service import get_rag_service
from app.services.llm.llm_service import get_llm_service
from loguru import logger
import json

router = APIRouter(prefix='/chat', tags=['对话管理'])

class ChatRequest(BaseModel):
    """聊天请求"""
    query: str
    conversation_id: Optional[int] = None
    use_graph: bool = True
    stream: bool = False

class ChatResponse(BaseModel):
    """聊天响应"""
    conversation_id: int
    message_id: int
    answer: str
    sources: List[dict]
    confidence: float
    graph_enhanced: bool
    graph_stats: Optional[dict] = None
    created_at: datetime

class ConversationResponse(BaseModel):
    """对话响应"""
    id: int
    status: str
    message_count: int
    rating: Optional[float]
    created_at: datetime
    updated_at: Optional[datetime]

class MessageResponse(BaseModel):
    """消息响应"""
    id: int
    role: str
    content: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class ConversationListResponse(BaseModel):
    """对话列表响应"""
    total: int
    conversations: List[ConversationResponse]

class RatingRequest(BaseModel):
    """评分请求"""
    rating: float
    feedback: Optional[str] = None

graphrag_service = get_graphrag_service()
rag_service = get_rag_service()
llm_service = get_llm_service()

def get_conversation_history(db: Session, conversation_id: int, limit: int = 10) -> List[dict]:
    """
    获取对话历史
    
    Args:
        db: 数据库会话
        conversation_id: 对话ID
        limit: 历史记录数量
        
    Returns:
        对话历史列表
    """
    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(
        Message.created_at.desc()
    ).limit(limit).all()
    
    # 反转顺序，从最早到最新
    messages = reversed(messages)
    
    return [
        {
            'role': msg.role,
            'content': msg.content
        }
        for msg in messages
    ]

@router.post('/query', response_model=ChatResponse)
async def chat_query(
    request: ChatRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    智能问答查询
    
    Args:
        request: 聊天请求
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        聊天响应
    """
    try:
        # 查找或创建对话
        if request.conversation_id:
            conversation = db.query(Conversation).filter(
                Conversation.id == request.conversation_id,
                Conversation.user_id == current_user.id
            ).first()
            
            if not conversation:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail='对话不存在'
                )
        else:
            conversation = Conversation(
                user_id=current_user.id,
                status='active'
            )
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
        
        # 保存用户消息
        user_message = Message(
            conversation_id=conversation.id,
            role='user',
            content=request.query
        )
        db.add(user_message)
        db.commit()
        
        # 获取对话历史
        conversation_history = get_conversation_history(db, conversation.id)
        
        # 使用GraphRAG或RAG回答
        if request.use_graph and settings.GRAPHRAG_ENABLED:
            result = graphrag_service.answer_with_graph(
                query=request.query,
                conversation_history=conversation_history
            )
        else:
            result = rag_service.answer_question(
                query=request.query,
                conversation_history=conversation_history
            )
        
        # 生成最终答案（调用LLM）
        if result.get('confidence', 0) > 0.3:
            # 使用LLM生成回答
            prompt = result.get('answer', request.query)
            llm_result = llm_service.generate(
                prompt=prompt,
                temperature=0.7,
                max_tokens=1000
            )
            
            if llm_result.get('error'):
                answer = '抱歉，生成回答时出现问题。请稍后重试。'
            else:
                answer = llm_result.get('text', '').strip()
        else:
            # 置信度太低，返回默认回复
            answer = result.get('answer', '抱歉，我没有找到相关信息。您可以联系人工客服。')
        
        # 保存助手消息
        assistant_message = Message(
            conversation_id=conversation.id,
            role='assistant',
            content=answer,
            retrieved_docs=json.dumps(result.get('sources', [])),
            confidence=result.get('confidence', 0.0)
        )
        db.add(assistant_message)
        
        # 更新对话时间
        conversation.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(assistant_message)
        
        logger.info(f'✅ Chat response generated for conversation {conversation.id}')
        
        return ChatResponse(
            conversation_id=conversation.id,
            message_id=assistant_message.id,
            answer=answer,
            sources=result.get('sources', []),
            confidence=result.get('confidence', 0.0),
            graph_enhanced=result.get('graph_enhanced', False),
            graph_stats=result.get('graph_stats'),
            created_at=assistant_message.created_at
        )
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f'❌ Chat query failed: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail='查询失败，请稍后重试'
        )

@router.post('/query/stream')
async def chat_query_stream(
    request: ChatRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    流式智能问答
    
    Args:
        request: 聊天请求
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        流式响应
    """
    try:
        # 查找或创建对话
        if request.conversation_id:
            conversation = db.query(Conversation).filter(
                Conversation.id == request.conversation_id,
                Conversation.user_id == current_user.id
            ).first()
            
            if not conversation:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail='对话不存在'
                )
        else:
            conversation = Conversation(
                user_id=current_user.id,
                status='active'
            )
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
        
        # 保存用户消息
        user_message = Message(
            conversation_id=conversation.id,
            role='user',
            content=request.query
        )
        db.add(user_message)
        db.commit()
        
        # 获取对话历史
        conversation_history = get_conversation_history(db, conversation.id)
        
        # 检索相关文档
        if request.use_graph and settings.GRAPHRAG_ENABLED:
            result = graphrag_service.answer_with_graph(
                query=request.query,
                conversation_history=conversation_history
            )
        else:
            result = rag_service.answer_question(
                query=request.query,
                conversation_history=conversation_history
            )
        
        # 构建提示词
        prompt = result.get('answer', request.query)
        
        # 定义流式生成函数
        async def generate():
            full_answer = ''
            
            # 发送元数据
            metadata = {
                'type': 'metadata',
                'conversation_id': conversation.id,
                'sources': result.get('sources', []),
                'confidence': result.get('confidence', 0.0),
                'graph_enhanced': result.get('graph_enhanced', False)
            }
            yield f'data: {json.dumps(metadata)}\n\n'
            
            # 流式生成答案
            async for chunk in llm_service.generate_stream(prompt):
                full_answer += chunk
                yield f'data: {json.dumps({"type": "chunk", "content": chunk})}\n\n'
            
            # 发送完成信号
            completion = {
                'type': 'done',
                'message': '回答完成'
            }
            yield f'data: {json.dumps(completion)}\n\n'
            
            # 保存完整回答到数据库
            try:
                assistant_message = Message(
                    conversation_id=conversation.id,
                    role='assistant',
                    content=full_answer,
                    retrieved_docs=json.dumps(result.get('sources', [])),
                    confidence=result.get('confidence', 0.0)
                )
                db.add(assistant_message)
                conversation.updated_at = datetime.utcnow()
                db.commit()
            except Exception as e:
                logger.error(f'❌ Failed to save assistant message: {str(e)}')
        
        return StreamingResponse(
            generate(),
            media_type='text/event-stream',
            headers={
                'Cache-Control': 'no-cache',
                'Connection': 'keep-alive',
                'X-Accel-Buffering': 'no'
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'❌ Stream chat failed: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail='流式查询失败'
        )

@router.get('/conversations', response_model=ConversationListResponse)
async def list_conversations(
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    获取对话列表
    
    Args:
        skip: 跳过数量
        limit: 返回数量限制
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        对话列表
    """
    try:
        # 查询用户的对话
        total = db.query(Conversation).filter(
            Conversation.user_id == current_user.id
        ).count()
        
        conversations = db.query(Conversation).filter(
            Conversation.user_id == current_user.id
        ).order_by(
            Conversation.updated_at.desc()
        ).offset(skip).limit(limit).all()
        
        # 统计每个对话的消息数量
        result_conversations = []
        for conv in conversations:
            message_count = db.query(Message).filter(
                Message.conversation_id == conv.id
            ).count()
            
            result_conversations.append({
                'id': conv.id,
                'status': conv.status,
                'message_count': message_count,
                'rating': conv.rating,
                'created_at': conv.created_at,
                'updated_at': conv.updated_at
            })
        
        return ConversationListResponse(
            total=total,
            conversations=result_conversations
        )
    except Exception as e:
        logger.error(f'❌ Failed to list conversations: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail='获取对话列表失败'
        )

@router.get('/conversations/{conversation_id}', response_model=dict)
async def get_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    获取对话详情及消息历史
    
    Args:
        conversation_id: 对话ID
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        对话详情和消息列表
    """
    try:
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id
        ).first()
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='对话不存在'
            )
        
        # 获取消息列表
        messages = db.query(Message).filter(
            Message.conversation_id == conversation_id
        ).order_by(Message.created_at.asc()).all()
        
        message_list = [
            {
                'id': msg.id,
                'role': msg.role,
                'content': msg.content,
                'created_at': msg.created_at,
                'confidence': msg.confidence
            }
            for msg in messages
        ]
        
        return {
            'conversation': {
                'id': conversation.id,
                'status': conversation.status,
                'rating': conversation.rating,
                'feedback': conversation.feedback,
                'created_at': conversation.created_at,
                'updated_at': conversation.updated_at
            },
            'messages': message_list
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'❌ Failed to get conversation: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail='获取对话详情失败'
        )

@router.post('/conversations/{conversation_id}/rate')
async def rate_conversation(
    conversation_id: int,
    rating_data: RatingRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    评分对话
    
    Args:
        conversation_id: 对话ID
        rating_data: 评分数据
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        评分结果
    """
    try:
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id
        ).first()
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='对话不存在'
            )
        
        conversation.rating = rating_data.rating
        conversation.feedback = rating_data.feedback
        db.commit()
        
        logger.info(f'✅ Conversation {conversation_id} rated: {rating_data.rating}')
        
        return {
            'message': '评分成功',
            'rating': rating_data.rating
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f'❌ Failed to rate conversation: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail='评分失败'
        )

@router.delete('/conversations/{conversation_id}')
async def delete_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    删除对话
    
    Args:
        conversation_id: 对话ID
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        删除结果
    """
    try:
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id
        ).first()
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='对话不存在'
            )
        
        db.delete(conversation)
        db.commit()
        
        logger.info(f'✅ Conversation {conversation_id} deleted')
        
        return {'message': '对话删除成功'}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f'❌ Failed to delete conversation: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail='删除对话失败'
        )

@router.post('/conversations/{conversation_id}/close')
async def close_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    关闭对话
    
    Args:
        conversation_id: 对话ID
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        关闭结果
    """
    try:
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id
        ).first()
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='对话不存在'
            )
        
        conversation.status = 'closed'
        db.commit()
        
        logger.info(f'✅ Conversation {conversation_id} closed')
        
        return {'message': '对话已关闭'}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f'❌ Failed to close conversation: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail='关闭对话失败'
        )