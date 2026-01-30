"""
LLM (Large Language Model) 服务
集成OpenAI GPT模型，实现对话生成和RAG增强
"""

from typing import List, Dict, Any, Optional
from openai import OpenAI
from app.core.config import settings
from loguru import logger
import json


class LLMService:
    """LLM服务类"""
    
    def __init__(self):
        """初始化LLM服务"""
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL
        self.embedding_model = settings.OPENAI_EMBEDDING_MODEL
        logger.info('LLM服务初始化完成')
    
    def generate_response(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1000,
        stream: bool = False
    ) -> str:
        """
        生成对话响应
        
        Args:
            messages: 消息列表，格式为 [{role: 'user', content: '...'}, ...]
            temperature: 温度参数，控制随机性
            max_tokens: 最大生成token数
            stream: 是否使用流式输出
            
        Returns:
            生成的响应文本
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=stream
            )
            
            if stream:
                return response  # 返回流对象
            else:
                return response.choices[0].message.content
                
        except Exception as e:
            logger.error(f'LLM生成失败: {str(e)}')
            raise
    
    def generate_rag_response(
        self,
        query: str,
        context_docs: List[Dict[str, Any]],
        conversation_history: List[Dict[str, str]],
        system_prompt: Optional[str] = None
    ) -> str:
        """
        基于RAG的响应生成
        
        Args:
            query: 用户查询
            context_docs: 检索到的上下文文档
            conversation_history: 对话历史
            system_prompt: 系统提示词（可选）
            
        Returns:
            生成的响应
        """
        # 构建上下文
        context = self._build_context(context_docs)
        
        # 构建系统提示
        if not system_prompt:
            system_prompt = '''你是一个专业的智能客服助手。请基于提供的知识库内容回答用户问题。

回答要求：
1. 仅基于提供的上下文信息回答，不要编造信息
2. 如果上下文中没有相关信息，明确告知用户
3. 保持回答准确、简洁、专业
4. 使用清晰的格式和结构
5. 必要时引用来源'''
        
        # 构建消息列表
        messages = [
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': f'参考以下上下文信息：\n\n{context}\n\n用户问题：{query}'}
        ]
        
        # 添加对话历史（最近5轮）
        recent_history = conversation_history[-10:] if conversation_history else []
        messages.extend(recent_history)
        
        try:
            response = self.generate_response(messages, temperature=0.5)
            logger.info(f'成功生成RAG响应，使用了 {len(context_docs)} 个上下文文档')
            return response
        except Exception as e:
            logger.error(f'RAG响应生成失败: {str(e)}')
            return '抱歉，生成回答时遇到了问题，请稍后重试。'
    
    def _build_context(self, docs: List[Dict[str, Any]]) -> str:
        """
        构建上下文字符串
        
        Args:
            docs: 文档列表
            
        Returns:
            上下文字符串
        """
        if not docs:
            return '未找到相关上下文信息。'
        
        context_parts = []
        for i, doc in enumerate(docs, 1):
            content = doc.get('content', '')
            metadata = doc.get('metadata', {})
            source = metadata.get('source', '未知来源')
            score = doc.get('score', 0)
            
            context_parts.append(
                f'[文档 {i}] (相关度: {1-score:.2f}, 来源: {source})\n{content}\n'
            )
        
        return '\n'.join(context_parts)
    
    def generate_hybrid_response(
        self,
        query: str,
        rag_docs: List[Dict[str, Any]],
        graph_data: Optional[Dict[str, Any]],
        conversation_history: List[Dict[str, str]]
    ) -> str:
        """
        混合RAG+GraphRAG的响应生成
        
        Args:
            query: 用户查询
            rag_docs: RAG检索的文档
            graph_data: GraphRAG检索的数据
            conversation_history: 对话历史
            
        Returns:
            生成的响应
        """
        # 构建上下文
        rag_context = self._build_context(rag_docs)
        graph_context = self._format_graph_context(graph_data) if graph_data else ''
        
        # 组合上下文
        combined_context = f'''向量检索结果：
{rag_context}

知识图谱信息：
{graph_context}
'''
        
        # 构建系统提示
        system_prompt = '''你是一个专业的智能客服助手，同时具备向量检索和知识图谱检索能力。

回答策略：
1. 优先使用知识图谱中的实体和关系信息
2. 结合向量检索的详细文档内容
3. 如果两种检索结果不一致，优先采用知识图谱的结构化信息
4. 在回答中明确区分事实性信息和解释性信息
5. 使用清晰的格式展示实体关系'''
        
        # 构建消息
        messages = [
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': f'基于以下信息回答问题：\n\n{combined_context}\n\n问题：{query}'}
        ]
        
        # 添加对话历史
        recent_history = conversation_history[-10:] if conversation_history else []
        messages.extend(recent_history)
        
        try:
            response = self.generate_response(messages, temperature=0.5)
            logger.info(f'成功生成混合响应，RAG文档: {len(rag_docs)}, 图谱数据: {"是" if graph_data else "否"}')
            return response
        except Exception as e:
            logger.error(f'混合响应生成失败: {str(e)}')
            return '抱歉，生成回答时遇到了问题，请稍后重试。'
    
    def _format_graph_context(self, graph_data: Dict[str, Any]) -> str:
        """
        格式化图谱上下文
        
        Args:
            graph_data: 图谱数据
            
        Returns:
            格式化的上下文字符串
        """
        if not graph_data:
            return ''
        
        parts = []
        
        # 格式化实体
        if 'entities' in graph_data:
            parts.append('相关实体：')
            for entity in graph_data['entities'][:5]:
                parts.append(f"- {entity.get('name')} ({entity.get('type', 'N/A')})")
        
        # 格式化关系
        if 'relations' in graph_data:
            parts.append('\n实体关系：')
            for rel in graph_data['relations'][:5]:
                parts.append(f"- {rel.get('source')} --[{rel.get('relation_type')}]--> {rel.get('target')}")
        
        return '\n'.join(parts)
    
    def extract_keywords(self, text: str, top_k: int = 5) -> List[str]:
        """
        提取关键词
        
        Args:
            text: 输入文本
            top_k: 返回关键词数量
            
        Returns:
            关键词列表
        """
        messages = [
            {
                'role': 'system',
                'content': '请从文本中提取5个最重要的关键词，用JSON数组格式返回，如["关键词1", "关键词2", ...]'
            },
            {
                'role': 'user',
                'content': f'提取关键词：{text}'
            }
        ]
        
        try:
            response = self.generate_response(messages, temperature=0.3)
            # 尝试解析JSON
            keywords = json.loads(response)
            return keywords[:top_k] if isinstance(keywords, list) else []
        except:
            logger.warning('关键词提取失败，使用简单分词')
            # 简单的后备方案
            words = text.split()
            return [w for w in words if len(w) > 2][:top_k]
    
    def classify_intent(self, query: str) -> Dict[str, Any]:
        """
        意图分类
        
        Args:
            query: 用户查询
            
        Returns:
            分类结果字典
        """
        messages = [
            {
                'role': 'system',
                'content': '''你是意图分类器。请将用户查询分类为以下类型之一：
- 问答：用户询问具体问题
- 投诉：用户表达不满或投诉
- 咨询：用户需要咨询或建议
- 故障：用户报告系统故障
- 其他：其他类型

返回JSON格式：{"intent": "类型", "confidence": 0.9, "entities": ["实体1", "实体2"]}'''
            },
            {
                'role': 'user',
                'content': query
            }
        ]
        
        try:
            response = self.generate_response(messages, temperature=0.2)
            result = json.loads(response)
            return result
        except Exception as e:
            logger.error(f'意图分类失败: {str(e)}')
            return {'intent': '其他', 'confidence': 0.5, 'entities': []}
    
    def summarize_conversation(
        self,
        messages: List[Dict[str, str]]
    ) -> str:
        """
        总结对话
        
        Args:
            messages: 对话消息列表
            
        Returns:
            对话摘要
        """
        summary_prompt = '''请将以下对话总结为一段简洁的文字（不超过100字）：
重点包括：
1. 用户的主要问题或需求
2. 提供的解决方案或信息
3. 用户的反馈或满意度'''
        
        messages_text = '\n'.join([
            f"{msg['role']}: {msg['content']}" 
            for msg in messages
        ])
        
        try:
            summary = self.generate_response(
                [
                    {'role': 'system', 'content': summary_prompt},
                    {'role': 'user', 'content': messages_text}
                ],
                temperature=0.3
            )
            return summary
        except Exception as e:
            logger.error(f'对话总结失败: {str(e)}')
            return '对话总结生成失败'
    
    def generate_embedding(self, text: str) -> List[float]:
        """
        生成文本嵌入向量
        
        Args:
            text: 输入文本
            
        Returns:
            嵌入向量
        """
        try:
            response = self.client.embeddings.create(
                model=self.embedding_model,
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f'嵌入生成失败: {str(e)}')
            raise


# 全局LLM服务实例
llm_service = LLMService()