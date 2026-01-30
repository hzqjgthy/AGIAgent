"""
LLM（大语言模型）服务
处理与OpenAI API的交互
"""
import logging
from typing import List, Dict, Any, Optional
import json
from datetime import datetime

from app.core.config import settings

logger = logging.getLogger(__name__)

class LLMService:
    """LLM服务类"""
    
    def __init__(self):
        """初始化LLM服务"""
        self.api_key = settings.OPENAI_API_KEY
        self.api_base = settings.OPENAI_API_BASE
        self.model = settings.LLM_MODEL
        self.temperature = settings.LLM_TEMPERATURE
        self.max_tokens = settings.LLM_MAX_TOKENS
    
    async def generate_response(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> str:
        """
        生成LLM响应
        
        Args:
            messages: 消息列表 [{role: 'user', content: '...'}]
            temperature: 温度参数
            max_tokens: 最大token数
            
        Returns:
            生成的响应文本
        """
        if not self.api_key:
            logger.warning('未配置OPENAI_API_KEY，返回模拟响应')
            return self._get_mock_response(messages[-1].get('content', ''))
        
        try:
            import openai
            
            # 设置API配置
            openai.api_key = self.api_key
            if self.api_base:
                openai.api_base = self.api_base
            
            # 调用OpenAI API
            response = await openai.ChatCompletion.acreate(
                model=self.model,
                messages=messages,
                temperature=temperature or self.temperature,
                max_tokens=max_tokens or self.max_tokens
            )
            
            result = response.choices[0].message.content
            logger.info(f'✅ LLM响应生成成功 (tokens: {response.usage.total_tokens})')
            return result
            
        except Exception as e:
            logger.error(f'❌ LLM响应生成失败: {str(e)}')
            return '抱歉，我遇到了一些问题，请稍后再试。'
    
    def _get_mock_response(self, query: str) -> str:
        """
        获取模拟响应（用于没有API key的情况）
        
        Args:
            query: 用户查询
            
        Returns:
            模拟响应
        """
        mock_responses = {
            '你好': '您好！我是智能客服助手，很高兴为您服务。请问有什么可以帮助您的？',
            '产品': '我们提供多种产品和服务，包括企业解决方案、云服务、AI应用等。您想了解哪方面的产品？',
            '价格': '我们的产品价格根据不同的套餐和配置有所不同。您可以访问官网查看详细价格表，或联系销售团队获取定制报价。',
            '帮助': '我可以帮您解答产品相关的问题、提供技术支持、处理订单查询等。请告诉我您的具体需求。',
            '联系': '您可以通过以下方式联系我们：\n1. 客服热线：400-123-4567\n2. 邮箱：support@example.com\n3. 在线客服（就是我们！）',
            '问题': '我会尽力帮您解决问题。请详细描述您遇到的问题，我会为您提供专业的解答。',
        }
        
        # 简单匹配
        for key, value in mock_responses.items():
            if key in query:
                return value
        
        return '感谢您的提问。作为智能客服助手，我会尽力帮助您。您的问题已记录，如果需要更详细的解答，请联系我们的专业客服团队。'
    
    async def generate_rag_response(
        self,
        query: str,
        context_documents: List[Dict[str, Any]],
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """
        使用RAG生成响应
        
        Args:
            query: 用户查询
            context_documents: 检索到的相关文档
            conversation_history: 对话历史
            
        Returns:
            包含响应和元数据的字典
        """
        # 构建上下文
        context = self._build_rag_context(context_documents)
        
        # 构建消息列表
        messages = [
            {
                'role': 'system',
                'content': '''你是一个专业的智能客服助手。请根据以下知识库内容回答用户问题。

回答要求：
1. 基于提供的知识库内容回答
2. 如果知识库中没有相关信息，诚实地告知用户
3. 保持友好、专业的语气
4. 回答要准确、简洁、有用'''
            }
        ]
        
        # 添加对话历史
        if conversation_history:
            messages.extend(conversation_history[-6:])  # 限制历史长度
        
        # 添加当前查询和上下文
        user_message = f'知识库内容：\n{context}\n\n用户问题：{query}'
        messages.append({'role': 'user', 'content': user_message})
        
        # 生成响应
        response = await self.generate_response(messages)
        
        return {
            'response': response,
            'sources': [doc.get('metadata', {}).get('source', '') for doc in context_documents],
            'context_used': len(context_documents),
            'model': self.model
        }
    
    async def generate_graphrag_response(
        self,
        query: str,
        graph_context: List[Dict[str, Any]],
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """
        使用GraphRAG生成响应
        
        Args:
            query: 用户查询
            graph_context: 从知识图谱检索到的上下文
            conversation_history: 对话历史
            
        Returns:
            包含响应和元数据的字典
        """
        # 构建图上下文
        context = self._build_graph_context(graph_context)
        
        # 构建消息列表
        messages = [
            {
                'role': 'system',
                'content': '''你是一个专业的智能客服助手，具有知识图谱推理能力。

请根据以下知识图谱信息回答用户问题：
- 图谱包含实体及其关系
- 利用实体间的关系进行推理
- 提供结构化、有深度的回答

回答要求：
1. 基于知识图谱的实体和关系
2. 展示推理过程
3. 保持准确性和专业性'''
            }
        ]
        
        # 添加对话历史
        if conversation_history:
            messages.extend(conversation_history[-6:])
        
        # 添加当前查询和上下文
        user_message = f'知识图谱信息：\n{context}\n\n用户问题：{query}'
        messages.append({'role': 'user', 'content': user_message})
        
        # 生成响应
        response = await self.generate_response(messages)
        
        return {
            'response': response,
            'entities_found': len(graph_context),
            'reasoning': '基于知识图谱推理',
            'model': self.model
        }
    
    async def generate_hybrid_response(
        self,
        query: str,
        rag_context: List[Dict[str, Any]],
        graph_context: List[Dict[str, Any]],
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """
        使用混合RAG+GraphRAG生成响应
        
        Args:
            query: 用户查询
            rag_context: RAG检索到的文档
            graph_context: GraphRAG检索到的图谱信息
            conversation_history: 对话历史
            
        Returns:
            包含响应和元数据的字典
        """
        # 构建混合上下文
        context = f'''=== 向量检索内容 ===
{self._build_rag_context(rag_context)}

=== 知识图谱信息 ===
{self._build_graph_context(graph_context)}'''
        
        # 构建消息列表
        messages = [
            {
                'role': 'system',
                'content': '''你是一个专业的智能客服助手，结合向量检索和知识图谱两种技术。

请综合以下信息回答用户问题：
1. 向量检索提供的相关文档内容
2. 知识图谱提供的实体关系和推理

回答要求：
- 综合两种信息源的优势
- 提供准确、全面、有深度的回答
- 展示清晰的推理过程'''
            }
        ]
        
        # 添加对话历史
        if conversation_history:
            messages.extend(conversation_history[-6:])
        
        # 添加当前查询和上下文
        user_message = f'{context}\n\n用户问题：{query}'
        messages.append({'role': 'user', 'content': user_message})
        
        # 生成响应
        response = await self.generate_response(messages)
        
        return {
            'response': response,
            'rag_sources': [doc.get('metadata', {}).get('source', '') for doc in rag_context],
            'graph_entities': len(graph_context),
            'approach': 'hybrid_rag_graphrag',
            'model': self.model
        }
    
    def _build_rag_context(self, documents: List[Dict[str, Any]]) -> str:
        """构建RAG上下文字符串"""
        if not documents:
            return '暂无相关文档。'
        
        context_parts = []
        for i, doc in enumerate(documents[:5], 1):
            content = doc.get('content', '')
            metadata = doc.get('metadata', {})
            source = metadata.get('source', '未知来源')
            context_parts.append(f'[文档{i}] 来源: {source}\n内容: {content[:500]}')
        
        return '\n\n'.join(context_parts)
    
    def _build_graph_context(self, graph_data: List[Dict[str, Any]]) -> str:
        """构建图谱上下文字符串"""
        if not graph_data:
            return '暂无相关图谱信息。'
        
        context_parts = []
        for i, entity in enumerate(graph_data[:5], 1):
            name = entity.get('name', '未知')
            desc = entity.get('description', '')
            related = entity.get('related_entities', [])
            
            part = f'[实体{i}] {name}\n描述: {desc}'
            if related:
                part += f'\n相关实体: {", ".join([r.get("entity", "") for r in related[:3]])}'
            
            context_parts.append(part)
        
        return '\n\n'.join(context_parts)

# 全局LLM服务实例
llm_service = LLMService()