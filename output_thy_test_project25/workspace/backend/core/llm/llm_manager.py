from langchain.llms import OpenAI
from langchain.chat_models import ChatOpenAI
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.chains import ConversationChain
from langchain.memory import ConversationBufferMemory
from typing import List, Dict, Any, Optional
from loguru import logger
from config import settings
import json

class LLMManager:
    '''大语言模型管理器'''
    
    def __init__(self):
        '''初始化LLM管理器'''
        self.llm = None
        self.chat_model = None
        self._init_model()
    
    def _init_model(self):
        '''初始化模型'''
        try:
            # 初始化聊天模型
            self.chat_model = ChatOpenAI(
                model=settings.OPENAI_MODEL,
                openai_api_key=settings.OPENAI_API_KEY,
                openai_api_base=settings.OPENAI_BASE_URL,
                temperature=0.7,
                max_tokens=2000,
                streaming=True
            )
            logger.info(f'LLM模型初始化成功: {settings.OPENAI_MODEL}')
        except Exception as e:
            logger.error(f'LLM模型初始化失败: {str(e)}')
    
    async def generate_response(
        self,
        query: str,
        context: Optional[str] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        '''生成回复
        
        Args:
            query: 用户查询
            context: 上下文信息
            conversation_history: 对话历史
            
        Returns:
            生成的回复
        '''
        try:
            # 构建提示词
            if context:
                system_prompt = f'''你是一个专业的智能客服助手。请根据以下知识库内容回答用户问题。

知识库内容：
{context}

请基于以上信息回答，如果知识库中没有相关信息，请礼貌地告知用户。'''
            else:
                system_prompt = '你是一个专业的智能客服助手，请耐心回答用户的问题。'
            
            messages = [
                {'role': 'system', 'content': system_prompt}
            ]
            
            # 添加对话历史
            if conversation_history:
                for msg in conversation_history[-5:]:  # 只保留最近5轮对话
                    messages.append(msg)
            
            # 添加当前查询
            messages.append({'role': 'user', 'content': query})
            
            # 生成回复
            response = await self.chat_model.agenerate([messages])
            answer = response.generations[0][0].text
            
            logger.info(f'生成回复成功，长度: {len(answer)}')
            return answer
            
        except Exception as e:
            logger.error(f'生成回复失败: {str(e)}')
            return '抱歉，我遇到了一些问题，请稍后再试。'
    
    async def generate_stream_response(
        self,
        query: str,
        context: Optional[str] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None
    ):
        '''生成流式回复
        
        Args:
            query: 用户查询
            context: 上下文信息
            conversation_history: 对话历史
            
        Yields:
            生成的文本片段
        '''
        try:
            system_prompt = f'''你是一个专业的智能客服助手。请根据以下知识库内容回答用户问题。

知识库内容：
{context if context else '暂无相关知识'}

请基于以上信息回答，如果知识库中没有相关信息，请礼貌地告知用户。'''
            
            messages = [
                {'role': 'system', 'content': system_prompt}
            ]
            
            if conversation_history:
                for msg in conversation_history[-5:]:
                    messages.append(msg)
            
            messages.append({'role': 'user', 'content': query})
            
            # 流式生成
            async for chunk in self.chat_model.astream(messages):
                if chunk.content:
                    yield chunk.content
                    
        except Exception as e:
            logger.error(f'流式生成失败: {str(e)}')
            yield '抱歉，我遇到了一些问题。'
    
    async def extract_entities_from_text(self, text: str) -> List[Dict[str, Any]]:
        '''从文本中提取实体（使用LLM）
        
        Args:
            text: 输入文本
            
        Returns:
            实体列表
        '''
        try:
            prompt = f'''请从以下文本中提取关键实体，包括人名、地名、组织、产品、技术等。
返回JSON格式，包含实体名称和类型。

文本：{text}

返回格式示例：
{{
    "entities": [
        {{"name": "实体名", "type": "类型"}},
        ...
    ]
}}'''
            
            response = await self.chat_model.ainvoke([
                {'role': 'system', 'content': '你是一个专业的实体提取助手。'},
                {'role': 'user', 'content': prompt}
            ])
            
            # 解析JSON响应
            try:
                result = json.loads(response.content)
                return result.get('entities', [])
            except:
                logger.warning('LLM实体提取返回的不是有效JSON')
                return []
                
        except Exception as e:
            logger.error(f'LLM实体提取失败: {str(e)}')
            return []

# 创建全局实例
llm_manager = LLMManager()