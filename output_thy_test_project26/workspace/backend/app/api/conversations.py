from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional

from ..core.database import get_db
from ..core.security import get_current_active_user
from ..services.conversation_service import conversation_service
from ..models.models import User, Conversation, Message

router = APIRouter(prefix='/conversations', tags=['对话'])

# Pydantic模型
class ConversationCreate(BaseModel):
    title: Optional[str] = None

class ConversationResponse(BaseModel):
    id: int
    title: str
    is_active: bool
    created_at: str
    updated_at: str
    
    class Config:
        from_attributes = True

class MessageCreate(BaseModel):
    content: str
    use_rag: bool = True
    use_graphrag: bool = True

class MessageResponse(BaseModel):
    id: int
    role: str
    content: str
    created_at: str
    metadata: Optional[dict] = None
    
    class Config:
        from_attributes = True

class ConversationDetailResponse(ConversationResponse):
    messages: List[MessageResponse]

class SendMessageResponse(BaseModel):
    user_message: MessageResponse
    assistant_message: MessageResponse

@router.post('', response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    conversation_data: ConversationCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """创建新对话"""
    try:
        conversation = conversation_service.create_conversation(
            db=db,
            user_id=current_user.id,
            title=conversation_data.title
        )
        return ConversationResponse(
            id=conversation.id,
            title=conversation.title,
            is_active=conversation.is_active,
            created_at=conversation.created_at.isoformat(),
            updated_at=conversation.updated_at.isoformat()
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'创建对话失败: {str(e)}'
        )

@router.get('', response_model=List[ConversationResponse])
async def get_conversations(
    limit: int = 20,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取用户的对话列表"""
    try:
        conversations = conversation_service.get_user_conversations(
            db=db,
            user_id=current_user.id,
            limit=limit
        )
        return [
            ConversationResponse(
                id=c.id,
                title=c.title,
                is_active=c.is_active,
                created_at=c.created_at.isoformat(),
                updated_at=c.updated_at.isoformat()
            )
            for c in conversations
        ]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'获取对话列表失败: {str(e)}'
        )

@router.get('/{conversation_id}', response_model=ConversationDetailResponse)
async def get_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取对话详情"""
    try:
        conversation = conversation_service.get_conversation(
            db=db,
            conversation_id=conversation_id,
            user_id=current_user.id
        )
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='对话不存在'
            )
        
        messages = conversation_service.get_conversation_messages(
            db=db,
            conversation_id=conversation_id,
            user_id=current_user.id
        )
        
        return ConversationDetailResponse(
            id=conversation.id,
            title=conversation.title,
            is_active=conversation.is_active,
            created_at=conversation.created_at.isoformat(),
            updated_at=conversation.updated_at.isoformat(),
            messages=[
                MessageResponse(
                    id=m.id,
                    role=m.role,
                    content=m.content,
                    created_at=m.created_at.isoformat(),
                    metadata=m.metadata
                )
                for m in messages
            ]
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'获取对话详情失败: {str(e)}'
        )

@router.post('/{conversation_id}/messages', response_model=SendMessageResponse)
async def send_message(
    conversation_id: int,
    message_data: MessageCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """发送消息"""
    try:
        result = await conversation_service.send_message(
            db=db,
            conversation_id=conversation_id,
            user_id=current_user.id,
            content=message_data.content,
            use_rag=message_data.use_rag,
            use_graphrag=message_data.use_graphrag
        )
        
        return SendMessageResponse(
            user_message=MessageResponse(
                id=result['user_message']['id'],
                role='user',
                content=result['user_message']['content'],
                created_at=result['user_message']['created_at']
            ),
            assistant_message=MessageResponse(
                id=result['assistant_message']['id'],
                role='assistant',
                content=result['assistant_message']['content'],
                created_at=result['assistant_message']['created_at'],
                metadata=result['assistant_message']['metadata']
            )
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'发送消息失败: {str(e)}'
        )

@router.delete('/{conversation_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """删除对话"""
    try:
        success = conversation_service.delete_conversation(
            db=db,
            conversation_id=conversation_id,
            user_id=current_user.id
        )
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='对话不存在'
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'删除对话失败: {str(e)}'
        )

@router.put('/{conversation_id}/title', response_model=ConversationResponse)
async def update_conversation_title(
    conversation_id: int,
    title: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """更新对话标题"""
    try:
        success = conversation_service.update_conversation_title(
            db=db,
            conversation_id=conversation_id,
            user_id=current_user.id,
            title=title
        )
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='对话不存在'
            )
        
        conversation = conversation_service.get_conversation(
            db=db,
            conversation_id=conversation_id,
            user_id=current_user.id
        )
        
        return ConversationResponse(
            id=conversation.id,
            title=conversation.title,
            is_active=conversation.is_active,
            created_at=conversation.created_at.isoformat(),
            updated_at=conversation.updated_at.isoformat()
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'更新对话标题失败: {str(e)}'
        )