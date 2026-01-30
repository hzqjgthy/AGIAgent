from typing import List, Dict, Any
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.memory import ConversationBufferMemory
from app.core.config import settings
from loguru import logger


class LLMService:
    def __init__(self):
        self.llm = ChatOpenAI(
            openai_api_key=settings.OPENAI_API_KEY,
            openai_api_base=settings.OPENAI_API_BASE,
            model=settings.OPENAI_MODEL,
            temperature=0.7
        )
        
        # 创建对话提示模板
        self.prompt = ChatPromptTemplate.from_messages([
            ('system', '你是一个专业、友好、乐于助人的客服助手。请用中文回答用户的问题，提供准确和有用的信息。'),
            MessagesPlaceholder(variable_name='history'),
            ('human', '{input}')
        ])
    
    async def generate_response(self, message: str, conversation_history: List[Dict[str, str]] = None) -> str:
        """生成回复"""
        try:
            if conversation_history is None:
                conversation_history = []
            
            # 构建历史消息
            history_messages = []
            for msg in conversation_history[-5:]:  # 只保留最近5轮对话
                role = msg.get('role', 'user')
                content = msg.get('content', '')
                if role == 'user':
                    history_messages.append(('human', content))
                else:
                    history_messages.append(('ai', content))
            
            # 使用简单的调用方式
            from langchain.schema import HumanMessage, AIMessage
            
            messages = []
            messages.append(('system', '你是一个专业、友好、乐于助人的客服助手。请用中文回答用户的问题，提供准确和有用的信息。'))
            
            for msg in conversation_history[-5:]:
                if msg['role'] == 'user':
                    messages.append(('human', msg['content']))
                else:
                    messages.append(('ai', msg['content']))
            
            messages.append(('human', message))
            
            # 创建新的prompt
            prompt = ChatPromptTemplate.from_messages(messages)
            
            chain = prompt | self.llm
            result = await chain.ainvoke({})
            
            return result.content
            
        except Exception as e:
            logger.error(f'LLM生成回复失败: {str(e)}')
            return '抱歉，我遇到了一些问题，请稍后再试。'
    
    async def generate_with_context(self, question: str, context: str) -> str:
        """基于上下文生成回复"""
        try:
            prompt = ChatPromptTemplate.from_messages([
                ('system', '你是一个专业的客服助手。请基于以下已知信息回答用户的问题。如果无法从已知信息中得到答案，请诚实地说不知道，不要试图编造答案。\n\n已知信息:\n{context}'),
                ('human', '{question}')
            ])
            
            chain = prompt | self.llm
            result = await chain.ainvoke({
                'context': context,
                'question': question
            })
            
            return result.content
            
        except Exception as e:
            logger.error(f'基于上下文生成回复失败: {str(e)}')
            return '抱歉，我遇到了一些问题，请稍后再试。'
    
    async def summarize_conversation(self, messages: List[Dict[str, str]]) -> str:
        """总结对话"""
        try:
            conversation_text = '\n'.join([
                f"{msg['role']}: {msg['content']}"
                for msg in messages
            ])
            
            prompt = ChatPromptTemplate.from_messages([
                ('system', '请将以下对话总结为一个简洁的标题（不超过50个字）。'),
                ('human', '{conversation}')
            ])
            
            chain = prompt | self.llm
            result = await chain.ainvoke({'conversation': conversation_text})
            
            return result.content.strip()
            
        except Exception as e:
            logger.error(f'对话总结失败: {str(e)}')
            return '新对话'


# 全局LLM服务实例
llm_service = LLMService()