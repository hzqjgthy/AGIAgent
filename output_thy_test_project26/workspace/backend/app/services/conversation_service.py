from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime
from ..models.models import Conversation, Message, User
from ..rag.rag_service import rag_service
from ..graphrag.graphrag_service import graphrag_service
from loguru import logger
import json

class ConversationService:
    """对话管理服务"""
    
    def __init__(self):
        self.rag_service = rag_service
        self.graphrag_service = graphrag_service
    
    def create_conversation(self, db: Session, user_id: int, title: str = None) -> Conversation:
        """创建新对话"""
        try:
            conversation = Conversation(
                user_id=user_id,
                title=title or f'新对话 - {datetime.now().strftime("%Y-%m-%d %H:%M")}'
            )
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
            logger.info(f'创建新对话: ID={conversation.id}, 用户={user_id}')
            return conversation
        except Exception as e:
            logger.error(f'创建对话失败: {str(e)}')
            db.rollback()
            raise
    
    def get_conversation(self, db: Session, conversation_id: int, user_id: int) -> Optional[Conversation]:
        """获取对话信息"""
        try:
            conversation = db.query(Conversation).filter(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id
            ).first()
            return conversation
        except Exception as e:
            logger.error(f'获取对话失败: {str(e)}')
            return None
    
    def get_user_conversations(self, db: Session, user_id: int, limit: int = 20) -> List[Conversation]:
        """获取用户的对话列表"""
        try:
            conversations = db.query(Conversation).filter(
                Conversation.user_id == user_id
            ).order_by(Conversation.updated_at.desc()).limit(limit).all()
            return conversations
        except Exception as e:
            logger.error(f'获取用户对话列表失败: {str(e)}')
            return []
    
    async def send_message(
        self,
        db: Session,
        conversation_id: int,
        user_id: int,
        content: str,
        use_rag: bool = True,
        use_graphrag: bool = True
    ) -> Dict[str, Any]:
        """发送消息并获取AI回复"""
        try:
            # 验证对话归属
            conversation = self.get_conversation(db, conversation_id, user_id)
            if not conversation:
                raise ValueError('对话不存在或无权访问')
            
            # 保存用户消息
            user_message = Message(
                conversation_id=conversation_id,
                role='user',
                content=content,
                metadata={}
            )
            db.add(user_message)
            
            # 获取对话历史
            history = self._get_conversation_history(db, conversation_id, limit=5)
            
            # 使用RAG和GraphRAG增强回答
            rag_context = None
            graph_context = None
            
            if use_rag:
                logger.info('使用RAG检索相关信息')
                rag_result = await self.rag_service.answer_question(content, history)
                rag_context = rag_result.get('answer', '')
            
            if use_graphrag:
                logger.info('使用GraphRAG检索相关知识图谱')
                graph_contexts = self.graphrag_service.graph_rag_search(content)
                graph_context = '\n'.join(graph_contexts) if graph_contexts else None
            
            # 构建增强后的上下文
            enhanced_context = self._build_enhanced_context(
                content, 
                rag_context, 
                graph_context
            )
            
            # 生成AI回复
            ai_response = await self._generate_ai_response(enhanced_context, history)
            
            # 保存AI回复
            assistant_message = Message(
                conversation_id=conversation_id,
                role='assistant',
                content=ai_response,
                metadata={
                    'used_rag': use_rag,
                    'used_graphrag': use_graphrag,
                    'rag_context': rag_context,
                    'graph_context': graph_context
                }
            )
            db.add(assistant_message)
            
            # 更新对话时间
            conversation.updated_at = datetime.utcnow()
            
            db.commit()
            db.refresh(assistant_message)
            
            logger.info(f'消息处理完成: 对话={conversation_id}')
            
            return {
                'user_message': {
                    'id': user_message.id,
                    'content': user_message.content,
                    'created_at': user_message.created_at.isoformat()
                },
                'assistant_message': {
                    'id': assistant_message.id,
                    'content': assistant_message.content,
                    'created_at': assistant_message.created_at.isoformat(),
                    'metadata': assistant_message.metadata
                }
            }
            
        except Exception as e:
            logger.error(f'发送消息失败: {str(e)}')
            db.rollback()
            raise
    
    def _get_conversation_history(self, db: Session, conversation_id: int, limit: int = 10) -> List[Dict]:
        """获取对话历史"""
        try:
            messages = db.query(Message).filter(
                Message.conversation_id == conversation_id
            ).order_by(Message.created_at.asc()).limit(limit).all()
            
            return [
                {
                    'role': msg.role,
                    'content': msg.content
                }
                for msg in messages
            ]
        except Exception as e:
            logger.error(f'获取对话历史失败: {str(e)}')
            return []
    
    def _build_enhanced_context(
        self, 
        query: str, 
        rag_context: Optional[str], 
        graph_context: Optional[str]
    ) -> str:
        """构建增强的上下文"""
        context_parts = [f'用户问题: {query}']
        
        if rag_context:
            context_parts.append(f'\nRAG检索结果:\n{rag_context}')
        
        if graph_context:
            context_parts.append(f'\n知识图谱信息:\n{graph_context}')
        
        return '\n'.join(context_parts)
    
    async def _generate_ai_response(self, context: str, history: List[Dict]) -> str:
        """生成AI回复"""
        try:
            from langchain_openai import ChatOpenAI
            from langchain.prompts import ChatPromptTemplate
            
            llm = ChatOpenAI(
                openai_api_key=self.rag_service.llm.openai_api_key,
                model=self.rag_service.llm.model_name,
                temperature=0.7
            )
            
            # 构建消息历史
            messages = [
                {'role': 'system', 'content': '你是一个专业的客服助手。请基于提供的信息回答用户问题，回答要准确、友好、有帮助。'}
            ]
            
            if history:
                # 只保留历史对话的最后几轮
                messages.extend(history[-4:])
            
            messages.append({
                'role': 'user',
                'content': context
            })
            
            # 调用LLM
            from langchain.schema import HumanMessage, SystemMessage, AIMessage
            
            langchain_messages = []
            for msg in messages:
                if msg['role'] == 'system':
                    langchain_messages.append(SystemMessage(content=msg['content']))
                elif msg['role'] == 'user':
                    langchain_messages.append(HumanMessage(content=msg['content']))
                elif msg['role'] == 'assistant':
                    langchain_messages.append(AIMessage(content=msg['content']))
            
            response = await llm.ainvoke(langchain_messages)
            return response.content
            
        except Exception as e:
            logger.error(f'生成AI回复失败: {str(e)}')
            return '抱歉，处理您的请求时出现了错误。'
    
    def get_conversation_messages(self, db: Session, conversation_id: int, user_id: int) -> List[Message]:
        """获取对话的所有消息"""
        try:
            # 验证对话归属
            conversation = self.get_conversation(db, conversation_id, user_id)
            if not conversation:
                raise ValueError('对话不存在或无权访问')
            
            messages = db.query(Message).filter(
                Message.conversation_id == conversation_id
            ).order_by(Message.created_at.asc()).all()
            
            return messages
        except Exception as e:
            logger.error(f'获取对话消息失败: {str(e)}')
            raise
    
    def delete_conversation(self, db: Session, conversation_id: int, user_id: int) -> bool:
        """删除对话"""
        try:
            conversation = self.get_conversation(db, conversation_id, user_id)
            if not conversation:
                return False
            
            db.delete(conversation)
            db.commit()
            logger.info(f'删除对话: ID={conversation_id}')
            return True
        except Exception as e:
            logger.error(f'删除对话失败: {str(e)}')
            db.rollback()
            return False
    
    def update_conversation_title(self, db: Session, conversation_id: int, user_id: int, title: str) -> bool:
        """更新对话标题"""
        try:
            conversation = self.get_conversation(db, conversation_id, user_id)
            if not conversation:
                return False
            
            conversation.title = title
            db.commit()
            logger.info(f'更新对话标题: ID={conversation_id}, 标题={title}')
            return True
        except Exception as e:
            logger.error(f'更新对话标题失败: {str(e)}')
            db.rollback()
            return False

# 全局对话服务实例
conversation_service = ConversationService()