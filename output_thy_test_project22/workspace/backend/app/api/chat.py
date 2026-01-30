"""
聊天API路由
处理用户对话请求
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import List
import logging
from datetime import datetime

from app.models.schemas import (
    ChatRequest,
    ChatResponse,
    SessionInfo
)
from app.services.chat_service import ChatService
from app.services.session_service import SessionService

router = APIRouter()
logger = logging.getLogger(__name__)

# 服务依赖
def get_chat_service():
    return ChatService()

def get_session_service():
    return SessionService()


@router.post("/message", response_model=ChatResponse)
async def send_message(
    request: ChatRequest,
    chat_service: ChatService = Depends(get_chat_service),
    session_service: SessionService = Depends(get_session_service)
):
    """
    发送消息并获取回复
    
    支持RAG和GraphRAG检索增强
    """
    try:
        # 获取或创建会话
        if not request.session_id:
            session_info = session_service.create_session()
            session_id = session_info.session_id
        else:
            session_id = request.session_id
            session_service.update_session_activity(session_id)
        
        # 处理消息
        response = await chat_service.process_message(
            message=request.message,
            session_id=session_id,
            use_rag=request.use_rag,
            use_graph=request.use_graph
        )
        
        # 保存消息到会话历史
        session_service.add_message(session_id, {
            "role": "user",
            "content": request.message,
            "timestamp": datetime.now().isoformat()
        })
        
        session_service.add_message(session_id, {
            "role": "assistant",
            "content": response['answer'],
            "timestamp": datetime.now().isoformat(),
            "sources": response.get('sources', [])
        })
        
        return ChatResponse(
            message=response['answer'],
            session_id=session_id,
            sources=response.get('sources', []),
            confidence=response.get('confidence', 0.0),
            timestamp=datetime.now()
        )
        
    except Exception as e:
        logger.error(f"处理消息失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions", response_model=List[SessionInfo])
async def list_sessions(
    limit: int = 50,
    session_service: SessionService = Depends(get_session_service)
):
    """获取会话列表"""
    try:
        sessions = session_service.list_sessions(limit=limit)
        return sessions
    except Exception as e:
        logger.error(f"获取会话列表失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}", response_model=SessionInfo)
async def get_session(
    session_id: str,
    session_service: SessionService = Depends(get_session_service)
):
    """获取会话详情"""
    try:
        session = session_service.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在")
        return session
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取会话详情失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}/history")
async def get_session_history(
    session_id: str,
    session_service: SessionService = Depends(get_session_service)
):
    """获取会话历史记录"""
    try:
        history = session_service.get_session_history(session_id)
        return {"session_id": session_id, "messages": history}
    except Exception as e:
        logger.error(f"获取会话历史失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/sessions/{session_id}")
async def delete_session(
    session_id: str,
    session_service: SessionService = Depends(get_session_service)
):
    """删除会话"""
    try:
        success = session_service.delete_session(session_id)
        if not success:
            raise HTTPException(status_code=404, detail="会话不存在")
        return {"message": "会话已删除"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除会话失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/feedback")
async def submit_feedback(
    session_id: str,
    message_id: str,
    rating: int,
    comment: str = None,
    session_service: SessionService = Depends(get_session_service)
):
    """提交反馈"""
    try:
        # 简单的反馈处理逻辑
        logger.info(f"收到反馈: session={session_id}, message={message_id}, rating={rating}")
        
        # 在实际应用中，这里应该保存到数据库
        # 并用于改进系统
        
        return {"message": "感谢您的反馈！"}
    except Exception as e:
        logger.error(f"提交反馈失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))