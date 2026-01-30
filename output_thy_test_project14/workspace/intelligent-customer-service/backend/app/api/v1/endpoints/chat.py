"""
智能问答API端点 - 核心对话接口
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from typing import Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field
import json
from loguru import logger

from app.db.database import get_db
from app.models.user import User
from app.models.conversation import Conversation, Message
from app.api.v1.endpoints.auth import get_current_user
from app.services.rag.rag_service import rag_service
from app.core.config import settings

router = APIRouter()


# ==================== 请求/响应模型 ====================

class ChatRequest(BaseModel):
    """聊天请求模型"""
    message: str = Field(..., description="用户消息", min_length=1, max_length=5000)
    conversation_id: Optional[int] = Field(None, description="会话ID，首次对话可不传")
    session_id: Optional[str] = Field(None, description="会话标识符")
    use_rag: bool = Field(True, description="是否使用向量检索")
    use_graph_rag: bool = Field(True, description="是否使用图谱检索")
    stream: bool = Field(False, description="是否使用流式响应")
    model: Optional[str] = Field(None, description="指定使用的模型")


class ChatResponse(BaseModel):
    """聊天响应模型"""
    id: int
    conversation_id: int
    session_id: str
    message: str
    role: str = "assistant"
    sources: list = []
    graph_info: Optional[Dict[str, Any]] = None
    rag_used: bool = False
    graph_rag_used: bool = False
    relevance_score: Optional[float] = None
    confidence_score: Optional[float] = None
    created_at: datetime


class ChatMessage(BaseModel):
    """聊天消息模型"""
    role: str
    content: str


# ==================== 辅助函数 ====================

async def get_or_create_conversation(
    db: AsyncSession,
    user: User,
    conversation_id: Optional[int] = None,
    session_id: Optional[str] = None
) -> Conversation:
    """获取或创建对话会话"""
    if conversation_id:
        # 验证会话是否属于当前用户
        result = await db.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == user.id
            )
        )
        conversation = result.scalar_one_or_none()
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="会话不存在"
            )
        return conversation
    
    elif session_id:
        # 通过session_id查找
        result = await db.execute(
            select(Conversation).where(
                Conversation.session_id == session_id,
                Conversation.user_id == user.id
            )
        )
        conversation = result.scalar_one_or_none()
        if conversation:
            return conversation
    
    # 创建新会话
    import uuid
    conversation = Conversation(
        user_id=user.id,
        session_id=session_id or str(uuid.uuid4()),
        title=f"对话 {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    )
    db.add(conversation)
    await db.commit()
    await db.refresh(conversation)
    
    return conversation


async def save_message(
    db: AsyncSession,
    conversation_id: int,
    role: str,
    content: str,
    rag_result: Optional[Dict[str, Any]] = None
) -> Message:
    """保存消息到数据库"""
    message = Message(
        conversation_id=conversation_id,
        role=role,
        content=content
    )
    
    # 保存RAG相关信息
    if rag_result:
        # 保存检索到的文档信息
        if rag_result.get('sources'):
            message.retrieved_documents = json.dumps(
                rag_result['sources'],
                ensure_ascii=False
            )
        
        # 保存图谱信息
        if rag_result.get('graph_info'):
            message.graph_entities = json.dumps(
                rag_result['graph_info'].get('entities', []),
                ensure_ascii=False
            )
            message.graph_relations = json.dumps(
                rag_result['graph_info'].get('graph_data', {}).get('relationships', []),
                ensure_ascii=False
            )
        
        # 保存质量指标
        message.rag_used = rag_result.get('rag_used', False)
        message.graph_rag_used = rag_result.get('graph_rag_used', False)
    
    db.add(message)
    await db.commit()
    await db.refresh(message)
    
    return message


async def update_conversation_stats(
    db: AsyncSession,
    conversation: Conversation
):
    """更新会话统计信息"""
    from sqlalchemy import func
    
    # 更新消息数量
    result = await db.execute(
        select(func.count(Message.id))
        .where(Message.conversation_id == conversation.id)
    )
    count = result.scalar() or 0
    
    await db.execute(
        update(Conversation)
        .where(Conversation.id == conversation.id)
        .values(message_count=count)
    )
    await db.commit()


# ==================== 核心接口 ====================

@router.post('/message', response_model=ChatResponse, status_code=status.HTTP_200_OK)
async def chat_message(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    智能问答主接口
    
    功能：
    - 支持RAG（向量检索）和GraphRAG（图谱检索）
    - 自动管理对话会话
    - 保存完整的对话历史
    - 返回答案和来源信息
    """
    try:
        # 1. 获取或创建会话
        conversation = await get_or_create_conversation(
            db=db,
            user=current_user,
            conversation_id=request.conversation_id,
            session_id=request.session_id
        )
        
        # 2. 保存用户消息
        await save_message(
            db=db,
            conversation_id=conversation.id,
            role='user',
            content=request.message
        )
        
        # 3. 执行RAG查询
        logger.info(f'🔍 用户 {current_user.username} 提问: {request.message[:100]}...')
        
        rag_result = await rag_service.query(
            question=request.message,
            use_rag=request.use_rag,
            use_graph_rag=request.use_graph_rag,
            top_k=settings.TOP_K_RESULTS
        )
        
        # 4. 保存助手回复
        assistant_message = await save_message(
            db=db,
            conversation_id=conversation.id,
            role='assistant',
            content=rag_result['answer'],
            rag_result=rag_result
        )
        
        # 5. 更新会话统计
        await update_conversation_stats(db, conversation)
        
        # 6. 构建响应
        response = ChatResponse(
            id=assistant_message.id,
            conversation_id=conversation.id,
            session_id=conversation.session_id,
            message=rag_result['answer'],
            role='assistant',
            sources=rag_result.get('sources', []),
            graph_info=rag_result.get('graph_info'),
            rag_used=rag_result.get('rag_used', False),
            graph_rag_used=rag_result.get('graph_rag_used', False),
            relevance_score=assistant_message.relevance_score,
            confidence_score=assistant_message.confidence_score,
            created_at=assistant_message.created_at
        )
        
        logger.info(f'✅ 回答生成完成，会话ID: {conversation.session_id}')
        return response
        
    except Exception as e:
        logger.error(f'❌ 聊天处理失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'聊天处理失败: {str(e)}'
        )


@router.post('/stream')
async def chat_message_stream(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    流式聊天接口（简化版）
    
    注意：完整实现需要使用Server-Sent Events (SSE)或WebSocket
    这里提供基础框架
    """
    if not request.stream:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='请设置stream=true以使用流式接口'
        )
    
    # 流式响应的实现需要额外配置
    # 这里暂时返回普通响应
    return await chat_message(request, current_user, db)


@router.get('/history/{conversation_id}')
async def get_chat_history(
    conversation_id: int,
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    获取对话历史
    
    返回指定会话的所有消息记录
    """
    # 验证会话权限
    result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id
        )
    )
    conversation = result.scalar_one_or_none()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='会话不存在或无权访问'
        )
    
    # 获取消息历史
    result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
        .offset(skip)
        .limit(limit)
    )
    messages = result.scalars().all()
    
    # 格式化响应
    history = []
    for msg in messages:
        message_data = {
            'id': msg.id,
            'role': msg.role,
            'content': msg.content,
            'created_at': msg.created_at.isoformat()
        }
        
        # 添加RAG相关信息（仅助手消息）
        if msg.role == 'assistant':
            if msg.retrieved_documents:
                try:
                    message_data['sources'] = json.loads(msg.retrieved_documents)
                except:
                    message_data['sources'] = []
            
            if msg.graph_entities:
                try:
                    message_data['graph_entities'] = json.loads(msg.graph_entities)
                except:
                    message_data['graph_entities'] = []
        
        history.append(message_data)
    
    return {
        'conversation_id': conversation_id,
        'session_id': conversation.session_id,
        'title': conversation.title,
        'message_count': len(messages),
        'messages': history
    }


@router.post('/feedback/{message_id}')
async def submit_feedback(
    message_id: int,
    rating: int = Field(..., ge=1, le=5, description="评分1-5"),
    comment: Optional[str] = Field(None, description="评论"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    提交反馈
    
    对AI回答进行评分和评论，用于改进系统
    """
    # 查找消息
    result = await db.execute(
        select(Message)
        .join(Conversation)
        .join(User)
        .where(
            Message.id == message_id,
            User.id == current_user.id
        )
    )
    message = result.scalar_one_or_none()
    
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='消息不存在或无权访问'
        )
    
    # 保存反馈（可以扩展专门的反馈表）
    feedback_data = {
        'rating': rating,
        'comment': comment,
        'user_id': current_user.id,
        'created_at': datetime.now().isoformat()
    }
    
    logger.info(f'📝 用户 {current_user.username} 对消息 {message_id} 提交反馈: {rating}星')
    
    return {
        'message': '反馈已提交，感谢您的意见！',
        'feedback': feedback_data
    }


@router.get('/suggestions')
async def get_suggestions(
    conversation_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    获取建议问题
    
    基于对话历史或知识库推荐相关问题
    """
    # 这里可以实现智能推荐逻辑
    # 简化版：返回预设的常见问题
    
    suggestions = [
        '如何使用智能客服系统？',
        '支持哪些文档格式？',
        '什么是RAG技术？',
        '如何上传知识库文档？',
        '系统能回答哪些类型的问题？'
    ]
    
    return {
        'suggestions': suggestions[:5]
    }