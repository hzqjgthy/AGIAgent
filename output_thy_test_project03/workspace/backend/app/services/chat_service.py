"""
聊天服务 - 整合RAG和GraphRAG
"""
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

from app.services.rag.rag_service import rag_service
from app.services.graphrag.graphrag_service import graphrag_service
from app.services.llm.llm_service import llm_service

logger = logging.getLogger(__name__)

class ChatService:
    """聊天服务类"""
    
    def __init__(self):
        """初始化聊天服务"""
        self.rag_service = rag_service
        self.graphrag_service = graphrag_service
        self.llm_service = llm_service
    
    async def process_message(
        self,
        client_id: str,
        message: str,
        use_graphrag: bool = False,
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """
        处理用户消息
        
        Args:
            client_id: 客户端ID
            message: 用户消息
            use_graphrag: 是否使用GraphRAG
            conversation_history: 对话历史
            
        Returns:
            响应结果
        """
        start_time = datetime.utcnow()
        
        try:
            logger.info(f'处理消息 - 客户端: {client_id}, 消息: {message[:100]}')
            
            # 1. 根据策略选择检索方法
            if use_graphrag:
                # 使用GraphRAG
                response = await self._process_with_graphrag(
                    message, 
                    conversation_history
                )
            else:
                # 使用RAG（默认）
                response = await self._process_with_rag(
                    message, 
                    conversation_history
                )
            
            # 2. 添加元数据
            response['client_id'] = client_id
            response['timestamp'] = datetime.utcnow().isoformat()
            response['processing_time'] = (
                datetime.utcnow() - start_time
            ).total_seconds()
            
            logger.info(f'响应生成成功 - 客户端: {client_id}')
            return response
            
        except Exception as e:
            logger.error(f'处理消息失败 - 客户端: {client_id}, 错误: {str(e)}')
            return {
                'response': '抱歉，处理您的请求时出现了错误。',
                'error': str(e),
                'client_id': client_id,
                'timestamp': datetime.utcnow().isoformat()
            }
    
    async def _process_with_rag(
        self,
        message: str,
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """使用RAG处理消息"""
        try:
            # 1. 向量检索
            rag_results = self.rag_service.similarity_search(
                query=message,
                n_results=5
            )
            
            # 2. 使用LLM生成响应
            llm_response = await self.llm_service.generate_rag_response(
                query=message,
                context_documents=rag_results,
                conversation_history=conversation_history
            )
            
            return {
                'approach': 'RAG',
                'response': llm_response['response'],
                'sources': llm_response.get('sources', []),
                'context_docs': llm_response.get('context_used', 0),
                'model': llm_response.get('model', '')
            }
            
        except Exception as e:
            logger.error(f'RAG处理失败: {str(e)}')
            raise
    
    async def _process_with_graphrag(
        self,
        message: str,
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """使用GraphRAG处理消息"""
        try:
            # 1. 图检索
            graph_results = self.graphrag_service.graph_search(
                query=message,
                max_depth=2,
                limit=10
            )
            
            # 2. 使用LLM生成响应
            llm_response = await self.llm_service.generate_graphrag_response(
                query=message,
                graph_context=graph_results,
                conversation_history=conversation_history
            )
            
            return {
                'approach': 'GraphRAG',
                'response': llm_response['response'],
                'entities_found': llm_response.get('entities_found', 0),
                'reasoning': llm_response.get('reasoning', ''),
                'model': llm_response.get('model', '')
            }
            
        except Exception as e:
            logger.error(f'GraphRAG处理失败: {str(e)}')
            # 如果GraphRAG失败，回退到RAG
            logger.info('回退到RAG模式')
            return await self._process_with_rag(message, conversation_history)
    
    async def process_with_hybrid(
        self,
        client_id: str,
        message: str,
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """
        使用混合RAG+GraphRAG处理消息
        
        Args:
            client_id: 客户端ID
            message: 用户消息
            conversation_history: 对话历史
            
        Returns:
            响应结果
        """
        start_time = datetime.utcnow()
        
        try:
            logger.info(f'混合模式处理消息 - 客户端: {client_id}')
            
            # 1. 同时进行向量检索和图检索
            rag_results = self.rag_service.similarity_search(
                query=message,
                n_results=3
            )
            
            graph_results = self.graphrag_service.graph_search(
                query=message,
                max_depth=2,
                limit=5
            )
            
            # 2. 使用LLM生成混合响应
            llm_response = await self.llm_service.generate_hybrid_response(
                query=message,
                rag_context=rag_results,
                graph_context=graph_results,
                conversation_history=conversation_history
            )
            
            response = {
                'approach': 'Hybrid (RAG + GraphRAG)',
                'response': llm_response['response'],
                'rag_sources': llm_response.get('rag_sources', []),
                'graph_entities': llm_response.get('graph_entities', 0),
                'model': llm_response.get('model', ''),
                'client_id': client_id,
                'timestamp': datetime.utcnow().isoformat(),
                'processing_time': (
                    datetime.utcnow() - start_time
                ).total_seconds()
            }
            
            logger.info(f'混合模式响应生成成功 - 客户端: {client_id}')
            return response
            
        except Exception as e:
            logger.error(f'混合模式处理失败: {str(e)}')
            return {
                'response': '抱歉，处理您的请求时出现了错误。',
                'error': str(e),
                'client_id': client_id,
                'timestamp': datetime.utcnow().isoformat()
            }

# 全局聊天服务实例
chat_service = ChatService()