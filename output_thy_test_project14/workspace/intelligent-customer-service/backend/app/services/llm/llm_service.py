"""
LLM服务 - OpenAI集成
"""

from typing import List, Dict, Any, Optional
from loguru import logger
import json
from openai import AsyncOpenAI
from app.core.config import settings


class LLMService:
    """大语言模型服务"""
    
    def __init__(self):
        self.client = None
        self.model = settings.OPENAI_MODEL
        self.embedding_model = settings.OPENAI_EMBEDDING_MODEL
        self.api_key = settings.OPENAI_API_KEY
    
    async def initialize(self):
        """初始化OpenAI客户端"""
        try:
            if not self.api_key:
                logger.warning('⚠️ 未设置OPENAI_API_KEY，将使用模拟模式')
                self.client = None
                return
            
            self.client = AsyncOpenAI(api_key=self.api_key)
            logger.info('✅ OpenAI客户端初始化完成')
            
        except Exception as e:
            logger.error(f'❌ OpenAI初始化失败: {str(e)}')
            self.client = None
    
    async def generate_answer(
        self,
        question: str,
        context: str,
        use_rag: bool = True,
        use_graph_rag: bool = True
    ) -> str:
        """生成答案"""
        try:
            if not self.client:
                return self._mock_answer(question, context)
            
            # 构建提示词
            system_prompt = self._build_system_prompt(use_rag, use_graph_rag)
            user_prompt = self._build_user_prompt(question, context)
            
            # 调用OpenAI API
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {'role': 'system', 'content': system_prompt},
                    {'role': 'user', 'content': user_prompt}
                ],
                temperature=0.7,
                max_tokens=2000
            )
            
            answer = response.choices[0].message.content.strip()
            logger.info(f'✅ 答案生成完成，长度: {len(answer)}')
            return answer
            
        except Exception as e:
            logger.error(f'❌ 生成答案失败: {str(e)}')
            return self._mock_answer(question, context)
    
    async def generate_embedding(self, text: str) -> List[float]:
        """生成文本向量"""
        try:
            if not self.client:
                # 返回随机向量作为模拟
                import random
                return [random.random() for _ in range(1536)]
            
            response = await self.client.embeddings.create(
                model=self.embedding_model,
                input=text
            )
            
            embedding = response.data[0].embedding
            return embedding
            
        except Exception as e:
            logger.error(f'❌ 生成向量失败: {str(e)}')
            import random
            return [random.random() for _ in range(1536)]
    
    async def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """批量生成文本向量"""
        try:
            if not self.client:
                import random
                return [[random.random() for _ in range(1536)] for _ in texts]
            
            response = await self.client.embeddings.create(
                model=self.embedding_model,
                input=texts
            )
            
            embeddings = [item.embedding for item in response.data]
            return embeddings
            
        except Exception as e:
            logger.error(f'❌ 批量生成向量失败: {str(e)}')
            import random
            return [[random.random() for _ in range(1536)] for _ in texts]
    
    async def rerank(
        self,
        query: str,
        results: List[Dict[str, Any]],
        top_n: int = 3
    ) -> List[Dict[str, Any]]:
        """重新排序结果"""
        try:
            if not results:
                return []
            
            # 使用简单的相似度排序（实际项目中可以使用专门的重排序模型）
            reranked = sorted(
                results,
                key=lambda x: x.get('score', 0),
                reverse=True
            )
            
            return reranked[:top_n]
            
        except Exception as e:
            logger.error(f'❌ 重排序失败: {str(e)}')
            return results[:top_n]
    
    def _build_system_prompt(self, use_rag: bool, use_graph_rag: bool) -> str:
        """构建系统提示词"""
        base_prompt = '''你是一个专业的智能客服助手。你的职责是：
1. 基于提供的知识库信息回答用户问题
2. 如果知识库中没有相关信息，诚实告知用户
3. 回答要准确、简洁、友好
4. 必要时可以询问更多细节以更好地帮助用户'''
        
        if use_rag and use_graph_rag:
            return base_prompt + '''
5. 综合使用文档知识和知识图谱信息
6. 引用相关的文档来源和实体关系'''
        
        return base_prompt
    
    def _build_user_prompt(self, question: str, context: str) -> str:
        """构建用户提示词"""
        if context:
            return f'''请基于以下上下文信息回答问题：

上下文信息：
{context}

用户问题：{question}

请提供准确、详细的回答。'''
        else:
            return f'用户问题：{question}\n\n请尽力回答这个问题。'
    
    def _mock_answer(self, question: str, context: str) -> str:
        """模拟答案（当API不可用时）"""
        return f'''感谢您的问题！由于系统配置原因，我正在使用模拟模式。

您的问题是：{question}

{'检索到的上下文：' + context[:500] + '...' if context else ''}

请配置OPENAI_API_KEY以启用真实的AI回答功能。


这是一个智能客服系统的演示回答。在实际部署时，这个系统会：
1. 使用RAG技术从文档知识库中检索相关信息
2. 使用GraphRAG技术从知识图谱中提取实体和关系
3. 结合两种上下文生成准确的答案

要使用真实功能，请设置OPENAI_API_KEY环境变量。'''
    
    async def extract_entities(self, text: str) -> List[str]:
        """从文本中提取实体（用于图检索）"""
        try:
            if not self.client:
                # 简单的关键词提取作为模拟
                import re
                words = re.findall(r'[\u4e00-\u9fa5]+|[a-zA-Z]+', text)
                return list(set([w for w in words if len(w) > 1]))[:5]
            
            # 使用LLM提取实体
            prompt = f'''从以下文本中提取关键实体（人名、地名、产品名、公司名等）：
文本：{text}

只返回实体列表，用逗号分隔。'''
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {'role': 'system', 'content': '你是一个实体提取专家'},
                    {'role': 'user', 'content': prompt}
                ],
                temperature=0.3,
                max_tokens=500
            )
            
            entities_text = response.choices[0].message.content.strip()
            entities = [e.strip() for e in entities_text.split(',')]
            return entities
            
        except Exception as e:
            logger.error(f'❌ 实体提取失败: {str(e)}')
            return []


# 单例实例
llm_service = LLMService()