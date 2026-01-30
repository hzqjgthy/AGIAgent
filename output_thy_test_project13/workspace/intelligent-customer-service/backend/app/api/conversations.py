"""
对话管理API路由
处理客服对话、消息发送、智能问答等核心功能
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import logging
import uuid

from app.database.database import get_db
from app.models.models import User, Conversation, Message
from app.models.schemas import (
    ConversationCreate, ConversationResponse, ConversationDetailResponse,
    MessageCreate, MessageResponse, ChatRequest, ChatResponse,
    PaginatedResponse
)
from app.core.security import get_current_active_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/conversations", tags=["Conversations"])


@router.post("/", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    conv_data: ConversationCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    创建新对话
    
    Args:
        conv_data: 对话创建数据
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        创建的对话信息
    """
    try:
        new_conv = Conversation(
            user_id=str(current_user.id),
            kb_id=conv_data.kb_id,
            title=conv_data.title,
            status="active",
            metadata={"created_via": "api"}
        )
        
        db.add(new_conv)
        db.commit()
        db.refresh(new_conv)
        
        logger.info(f"对话创建成功: {new_conv.id} by {current_user.username}")
        return new_conv
        
    except Exception as e:
        db.rollback()
        logger.error(f"对话创建失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="对话创建失败"
        )


@router.get("/", response_model=PaginatedResponse)
async def list_conversations(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    kb_id: Optional[str] = Query(None, description="知识库ID筛选"),
    status_filter: Optional[str] = Query(None, description="状态筛选"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    获取对话列表
    
    Args:
        page: 页码
        page_size: 每页数量
        kb_id: 知识库ID筛选
        status_filter: 状态筛选
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        对话分页列表
    """
    try:
        # 构建查询
        query = db.query(Conversation).filter(
            Conversation.user_id == str(current_user.id)
        )
        
        # 知识库筛选
        if kb_id:
            query = query.filter(Conversation.kb_id == kb_id)
        
        # 状态筛选
        if status_filter:
            query = query.filter(Conversation.status == status_filter)
        
        # 排序
        query = query.order_by(Conversation.updated_at.desc())
        
        # 计算总数
        total = query.count()
        
        # 分页
        offset = (page - 1) * page_size
        items = query.offset(offset).limit(page_size).all()
        
        return PaginatedResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            pages=(total + page_size - 1) // page_size
        )
        
    except Exception as e:
        logger.error(f"对话列表获取失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="对话列表获取失败"
        )


@router.get("/{conv_id}", response_model=ConversationDetailResponse)
async def get_conversation(
    conv_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    获取对话详情（包含消息列表）
    
    Args:
        conv_id: 对话ID
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        对话详情
    """
    try:
        conv = db.query(Conversation).filter(
            Conversation.id == conv_id,
            Conversation.user_id == str(current_user.id)
        ).first()
        
        if not conv:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="对话不存在"
            )
        
        # 获取消息列表
        messages = db.query(Message).filter(
            Message.conversation_id == conv_id
        ).order_by(Message.created_at.asc()).all()
        
        # 构建详情响应
        conv_detail = ConversationDetailResponse(
            **conv.__dict__,
            messages=messages
        )
        
        return conv_detail
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"对话详情获取失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="对话详情获取失败"
        )


@router.delete("/{conv_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conv_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    删除对话
    
    Args:
        conv_id: 对话ID
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        删除成功
    """
    try:
        conv = db.query(Conversation).filter(
            Conversation.id == conv_id,
            Conversation.user_id == str(current_user.id)
        ).first()
        
        if not conv:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="对话不存在"
            )
        
        # 级联删除消息（由数据库外键处理）
        db.delete(conv)
        db.commit()
        
        logger.info(f"对话删除成功: {conv_id} by {current_user.username}")
        return None
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"对话删除失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="对话删除失败"
        )


@router.post("/{conv_id}/messages", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def send_message(
    conv_id: str,
    msg_data: MessageCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    发送消息到对话
    
    Args:
        conv_id: 对话ID
        msg_data: 消息数据
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        创建的消息信息
    """
    try:
        # 验证对话
        conv = db.query(Conversation).filter(
            Conversation.id == conv_id,
            Conversation.user_id == str(current_user.id)
        ).first()
        
        if not conv:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="对话不存在"
            )
        
        # 创建用户消息
        new_msg = Message(
            conversation_id=conv_id,
            role="user",
            content=msg_data.content,
            metadata=msg_data.metadata or {}
        )
        
        db.add(new_msg)
        
        # 更新对话时间
        conv.updated_at = datetime.utcnow()
        conv.message_count += 1
        
        db.commit()
        db.refresh(new_msg)
        
        logger.info(f"消息发送成功: {new_msg.id} in conversation {conv_id}")
        return new_msg
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"消息发送失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="消息发送失败"
        )


@router.get("/{conv_id}/messages", response_model=List[MessageResponse])
async def get_messages(
    conv_id: str,
    limit: int = Query(50, ge=1, le=200, description="消息数量限制"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    获取对话的消息历史
    
    Args:
        conv_id: 对话ID
        limit: 消息数量限制
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        消息列表
    """
    try:
        # 验证对话
        conv = db.query(Conversation).filter(
            Conversation.id == conv_id,
            Conversation.user_id == str(current_user.id)
        ).first()
        
        if not conv:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="对话不存在"
            )
        
        # 获取消息
        messages = db.query(Message).filter(
            Message.conversation_id == conv_id
        ).order_by(Message.created_at.desc()).limit(limit).all()
        
        # 反转顺序（最早的在前）
        messages.reverse()
        
        return messages
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"消息历史获取失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="消息历史获取失败"
        )


@router.post("/chat", response_model=ChatResponse)
async def chat(
    chat_request: ChatRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    智能对话接口
    
    Args:
        chat_request: 聊天请求
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        聊天响应（包含AI回复）
    """
    try:
        from app.main import app
        
        # 确定对话ID
        conv_id = chat_request.conversation_id
        
        if not conv_id:
            # 创建新对话
            new_conv = Conversation(
                user_id=str(current_user.id),
                kb_id=chat_request.kb_id,
                title=chat_request.message[:50] + "...",
                status="active"
            )
            db.add(new_conv)
            db.commit()
            db.refresh(new_conv)
            conv_id = new_conv.id
        else:
            # 验证对话
            conv = db.query(Conversation).filter(
                Conversation.id == conv_id,
                Conversation.user_id == str(current_user.id)
            ).first()
            
            if not conv:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="对话不存在"
                )
        
        # 保存用户消息
        user_msg = Message(
            conversation_id=conv_id,
            role="user",
            content=chat_request.message,
            metadata={"source": "chat_api"}
        )
        db.add(user_msg)
        
        # RAG检索上下文
        context = ""
        sources = []
        confidence = 0.0
        
        if chat_request.use_rag and hasattr(app.state, 'rag_engine'):
            try:
                search_results = await app.state.rag_engine.search(
                    query=chat_request.message,
                    kb_id=chat_request.kb_id,
                    top_k=chat_request.top_k or 5
                )
                
                if search_results:
                    context_parts = []
                    for result in search_results:
                        context_parts.append(result.get('content', ''))
                        sources.append({
                            'content': result.get('content', ''),
                            'metadata': result.get('metadata', {}),
                            'score': result.get('score', 0.0)
                        })
                    
                    context = "\n\n".join(context_parts)
                    confidence = sum([s.get('score', 0.0) for s in sources]) / len(sources) if sources else 0.0
            except Exception as e:
                logger.error(f"RAG检索失败: {str(e)}", exc_info=True)
        
        # GraphRAG增强
        if chat_request.use_graph and hasattr(app.state, 'graph_engine'):
            try:
                graph_result = await app.state.graph_engine.query_graph(
                    query_text=chat_request.message,
                    kb_id=chat_request.kb_id,
                    max_depth=2
                )
                
                if graph_result and graph_result.get('entities'):
                    graph_context = "相关知识图谱:\n"
                    for entity in graph_result['entities'][:3]:
                        graph_context += f"- {entity['name']}: {entity['description']}\n"
                    
                    context += "\n" + graph_context
            except Exception as e:
                logger.error(f"GraphRAG检索失败: {str(e)}", exc_info=True)
        
        # 生成AI回复（简化版，实际应调用LLM）
        ai_answer = await generate_ai_response(
            message=chat_request.message,
            context=context,
            conversation_history=[]
        )
        
        # 保存AI回复
        ai_msg = Message(
            conversation_id=conv_id,
            role="assistant",
            content=ai_answer,
            metadata={
                "source": "ai",
                "confidence": confidence,
                "sources_count": len(sources)
            }
        )
        db.add(ai_msg)
        
        # 更新对话
        conv = db.query(Conversation).filter(Conversation.id == conv_id).first()
        conv.updated_at = datetime.utcnow()
        conv.message_count += 2
        
        db.commit()
        db.refresh(ai_msg)
        
        return ChatResponse(
            conversation_id=conv_id,
            answer=ai_answer,
            sources=sources,
            confidence=confidence,
            message_id=str(ai_msg.id)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"智能对话失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"智能对话失败: {str(e)}"
        )


async def generate_ai_response(message: str, context: str, conversation_history: list) -> str:
    """
    生成AI回复（简化版实现）
    
    实际项目中应调用OpenAI API或其他LLM
    
    Args:
        message: 用户消息
        context: RAG检索的上下文
        conversation_history: 对话历史
        
    Returns:
        AI回复
    """
    # 简化版：基于模板生成回复
    # 实际应使用LLM API
    if context:
        response = f"根据知识库，我找到了以下相关信息：\n\n{context[:500]}...\n\n"
        response += f"关于您的问题「{message}」，建议您参考上述内容。"
    else:
        response = f"我收到了您的问题：「{message}」。"
        response += "\n\n这是一个简化的回复示例。在生产环境中，这里会调用大语言模型生成更智能的回答。"
        response += "\n\n如需进一步帮助，请联系人工客服。"
    
    return response