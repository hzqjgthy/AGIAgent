"""
聊天API路由
提供智能对话接口
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel, Field
from datetime import datetime

from app.core.database import get_db
from app.models.database import Message, Conversation
from app.services.llm_service import llm_service


router = APIRouter(prefix="/chat", tags=["聊天"])


class ChatRequest(BaseModel):
    """聊天请求模型"""
    message: str = Field(..., description="用户消息", min_length=1, max_length=5000)
    conversation_id: Optional[int] = Field(None, description="会话ID")
    use_rag: bool = Field(True, description="是否使用RAG")
    use_graphrag: bool = Field(True, description="是否使用GraphRAG")
    rag_only: bool = Field(False, description="仅使用RAG")
    graphrag_only: bool = Field(False, description="仅使用GraphRAG")
    user_id: Optional[int] = Field(None, description="用户ID")


class ChatResponse(BaseModel):
    """聊天响应模型"""
    answer: str = Field(..., description="AI回答")
    conversation_id: int = Field(..., description="会话ID")
    message_id: int = Field(..., description="消息ID")
    sources: List[dict] = Field(default_factory=list, description="来源信息")
    confidence: float = Field(..., description="置信度")
    method: str = Field(..., description="使用的方法")


class MessageHistory(BaseModel):
    """消息历史"""
    role: str = Field(..., description="角色：user/assistant/system")
    content: str = Field(..., description="消息内容")


class ConversationCreate(BaseModel):
    """创建会话请求"""
    title: Optional[str] = Field(None, description="会话标题")
    user_id: Optional[int] = Field(None, description="用户ID")


class ConversationResponse(BaseModel):
    """会话响应"""
    id: int
    title: Optional[str]
    is_active: bool
    created_at: datetime
    message_count: int = 0


@router.post("/send", response_model=ChatResponse)
async def send_message(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """
    发送消息并获取AI回复
    
    支持多种检索模式：
    - RAG：基于向量检索的增强生成
    - GraphRAG：基于知识图谱的增强生成
    - 混合模式：结合RAG和GraphRAG
    """
    try:
        # 1. 获取或创建会话
        conversation = None
        if request.conversation_id:
            conversation = db.query(Conversation).filter(
                Conversation.id == request.conversation_id
            ).first()
        
        if not conversation:
            conversation = Conversation(
                user_id=request.user_id or 1,
                title=request.message[:50] + "..." if len(request.message) > 50 else request.message
            )
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
        
        # 2. 获取对话历史
        history_messages = db.query(Message).filter(
            Message.conversation_id == conversation.id
        ).order_by(Message.created_at).limit(10).all()
        
        history = [
            {"role": msg.role, "content": msg.content}
            for msg in history_messages
        ]
        
        # 3. 保存用户消息
        user_message = Message(
            conversation_id=conversation.id,
            role="user",
            content=request.message
        )
        db.add(user_message)
        
        # 4. 调用LLM服务生成回复
        response = await llm_service.chat(
            message=request.message,
            conversation_id=str(conversation.id),
            history=history,
            use_rag=request.use_rag,
            use_graphrag=request.use_graphrag,
            rag_only=request.rag_only,
            graphrag_only=request.graphrag_only
        )
        
        # 5. 保存AI回复
        assistant_message = Message(
            conversation_id=conversation.id,
            role="assistant",
            content=response["answer"],
            sources=response.get("sources", []),
            confidence=response.get("confidence", 0.5)
        )
        db.add(assistant_message)
        
        # 6. 更新会话时间
        conversation.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(assistant_message)
        
        # 7. 返回响应
        return ChatResponse(
            answer=response["answer"],
            conversation_id=conversation.id,
            message_id=assistant_message.id,
            sources=response.get("sources", []),
            confidence=response.get("confidence", 0.5),
            method=response.get("method", "unknown")
        )
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"发送消息失败: {str(e)}"
        )


@router.get("/conversations", response_model=List[ConversationResponse])
async def get_conversations(
    user_id: Optional[int] = None,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """
    获取会话列表
    """
    try:
        query = db.query(Conversation)
        
        if user_id:
            query = query.filter(Conversation.user_id == user_id)
        
        conversations = query.order_by(
            Conversation.updated_at.desc()
        ).limit(limit).all()
        
        # 获取每个会话的消息数量
        result = []
        for conv in conversations:
            message_count = db.query(Message).filter(
                Message.conversation_id == conv.id
            ).count()
            
            result.append(ConversationResponse(
                id=conv.id,
                title=conv.title,
                is_active=conv.is_active,
                created_at=conv.created_at,
                message_count=message_count
            ))
        
        return result
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取会话列表失败: {str(e)}"
        )


@router.get("/conversations/{conversation_id}/messages")
async def get_conversation_messages(
    conversation_id: int,
    db: Session = Depends(get_db)
):
    """
    获取会话的消息历史
    """
    try:
        messages = db.query(Message).filter(
            Message.conversation_id == conversation_id
        ).order_by(Message.created_at).all()
        
        return {
            "conversation_id": conversation_id,
            "messages": [
                {
                    "id": msg.id,
                    "role": msg.role,
                    "content": msg.content,
                    "sources": msg.sources,
                    "confidence": msg.confidence,
                    "created_at": msg.created_at
                }
                for msg in messages
            ]
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取消息历史失败: {str(e)}"
        )


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: int,
    db: Session = Depends(get_db)
):
    """
    删除会话
    """
    try:
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id
        ).first()
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="会话不存在"
            )
        
        db.delete(conversation)
        db.commit()
        
        return {"message": "会话已删除"}
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除会话失败: {str(e)}"
        )


@router.post("/analyze")
async def analyze_message(request: ChatRequest):
    """
    分析消息（意图识别、情感分析）
    """
    try:
        # 并行执行意图识别和情感分析
        intent_result = await llm_service.analyze_intent(request.message)
        sentiment_result = await llm_service.analyze_sentiment(request.message)
        
        return {
            "message": request.message,
            "intent": intent_result.get("intent", "unknown"),
            "intent_confidence": intent_result.get("confidence", 0.5),
            "sentiment": sentiment_result.get("sentiment", "neutral"),
            "sentiment_score": sentiment_result.get("score", 0.5)
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"分析消息失败: {str(e)}"
        )


@router.get("/health")
async def health_check():
    """
    健康检查
    """
    return {
        "status": "healthy",
        "service": "chat",
        "timestamp": datetime.utcnow()
    }