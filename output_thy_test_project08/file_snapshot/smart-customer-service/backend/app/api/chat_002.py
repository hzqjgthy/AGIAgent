"""
聊天API - 智能对话接口
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel, Field
from datetime import datetime

from ..core.database import get_db
from ..models.conversation import Conversation, Message, MessageRole, ConversationStatus
from ..models.user import User
from ..services.rag.base import rag_service
from ..services.graphrag.base import graphrag_service

router = APIRouter(prefix="/chat", tags=["chat"])


class ChatRequest(BaseModel):
    """聊天请求"""
    session_id: Optional[str] = None
    message: str = Field(..., min_length=1, max_length=5000)
    use_graphrag: bool = False
    top_k: int = Field(default=5, ge=1, le=20)


class ChatResponse(BaseModel):
    """聊天响应"""
    message_id: int
    session_id: str
    content: str
    sources: List[dict] = []
    graph_context: Optional[str] = None
    created_at: datetime


class MessageHistory(BaseModel):
    """消息历史"""
    id: int
    role: str
    content: str
    created_at: datetime


class ConversationInfo(BaseModel):
    """对话信息"""
    id: int
    session_id: str
    title: str
    status: str
    created_at: datetime
    message_count: int


class FeedbackRequest(BaseModel):
    """反馈请求"""
    message_id: int
    rating: int = Field(..., ge=1, le=5)


@router.post("/send", response_model=ChatResponse)
async def send_message(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """
    发送消息并获取AI回复
    """
    # 获取或创建会话
    if request.session_id:
        conversation = db.query(Conversation).filter(
            Conversation.session_id == request.session_id
        ).first()
        if not conversation:
            raise HTTPException(status_code=404, detail="会话不存在")
    else:
        import uuid
        session_id = str(uuid.uuid4())
        conversation = Conversation(
            session_id=session_id,
            title=request.message[:50] + "..." if len(request.message) > 50 else request.message,
            status=ConversationStatus.ACTIVE
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
    
    # 保存用户消息
    user_message = Message(
        conversation_id=conversation.id,
        role=MessageRole.USER,
        content=request.message
    )
    db.add(user_message)
    db.commit()
    db.refresh(user_message)
    
    # 执行检索和生成
    sources = []
    graph_context = None
    answer = ""
    
    try:
        # RAG检索
        rag_result = await rag_service.query(
            query_text=request.message,
            top_k=request.top_k
        )
        
        answer = rag_result['answer']
        sources = rag_result.get('source_nodes', [])
        
        # 如果启用GraphRAG，进行图检索
        if request.use_graphrag:
            graph_result = graphrag_service.graph_rag_query(
                query=request.message,
                top_k=3
            )
            graph_context = graph_result.get('graph_context', '')
            
            # 结合图上下文重新生成回答
            if graph_context:
                enhanced_query = f"""
                基于以下知识图谱信息回答问题：
                
                知识图谱关系：
                {graph_context}
                
                用户问题：{request.message}
                
                原始检索结果：{answer}
                
                请结合图谱信息和检索结果给出更准确的回答。
                """
                final_result = await rag_service.query(
                    query_text=enhanced_query,
                    top_k=1
                )
                answer = final_result['answer']
    
    except Exception as e:
        answer = f"抱歉，处理您的请求时出现错误：{str(e)}"
    
    # 保存助手回复
    assistant_message = Message(
        conversation_id=conversation.id,
        role=MessageRole.ASSISTANT,
        content=answer,
        source_documents=str(len(sources)) if sources else None
    )
    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)
    
    return ChatResponse(
        message_id=assistant_message.id,
        session_id=conversation.session_id,
        content=answer,
        sources=sources,
        graph_context=graph_context,
        created_at=assistant_message.created_at
    )


@router.get("/conversations", response_model=List[ConversationInfo])
async def get_conversations(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """
    获取对话列表
    """
    conversations = db.query(Conversation).order_by(
        Conversation.updated_at.desc()
    ).offset(skip).limit(limit).all()
    
    return [
        ConversationInfo(
            id=c.id,
            session_id=c.session_id,
            title=c.title or "新对话",
            status=c.status.value,
            created_at=c.created_at,
            message_count=len(c.messages)
        )
        for c in conversations
    ]


@router.get("/conversations/{session_id}/messages", response_model=List[MessageHistory])
async def get_conversation_messages(
    session_id: str,
    db: Session = Depends(get_db)
):
    """
    获取对话历史
    """
    conversation = db.query(Conversation).filter(
        Conversation.session_id == session_id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    messages = db.query(Message).filter(
        Message.conversation_id == conversation.id
    ).order_by(Message.created_at.asc()).all()
    
    return [
        MessageHistory(
            id=m.id,
            role=m.role.value,
            content=m.content,
            created_at=m.created_at
        )
        for m in messages
    ]


@router.post("/conversations/{session_id}/feedback")
async def submit_feedback(
    session_id: int,
    message_id: int,
    rating: int = Field(..., ge=1, le=5),
    db: Session = Depends(get_db)
):
    """
    提交消息反馈
    """
    message = db.query(Message).filter(
        Message.id == message_id
    ).first()
    
    if not message:
        raise HTTPException(status_code=404, detail="消息不存在")
    
    message.feedback = rating
    db.commit()
    
    return {"message": "反馈已提交", "rating": rating}


@router.delete("/conversations/{session_id}")
async def delete_conversation(
    session_id: str,
    db: Session = Depends(get_db)
):
    """
    删除对话
    """
    conversation = db.query(Conversation).filter(
        Conversation.session_id == session_id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    db.delete(conversation)
    db.commit()
    
    return {"message": "对话已删除"}