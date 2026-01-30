from typing import AsyncGenerator, Optional
from openai import AsyncOpenAI
from loguru import logger
from app.core.config import settings

class ChatService:
    """LLM聊天服务"""
    
    def __init__(self):
        self.client = None
        self._init_client()
    
    def _init_client(self):
        """初始化OpenAI客户端"""
        try:
            self.client = AsyncOpenAI(
                api_key=settings.OPENAI_API_KEY,
                base_url='https://open.bigmodel.cn/api/paas/v4/'  # 使用智谱AI的兼容接口
            )
            logger.info('LLM client initialized successfully')
        except Exception as e:
            logger.error(f'Failed to initialize LLM client: {e}')
    
    async def generate_response(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        model: Optional[str] = None
    ) -> str:
        """生成回复"""
        try:
            response = await self.client.chat.completions.create(
                model=model or settings.OPENAI_MODEL,
                messages=[
                    {
                        'role': 'system',
                        'content': '你是一个专业、友好、乐于助人的智能客服助手。请基于提供的上下文信息准确回答用户问题。'
                    },
                    {
                        'role': 'user',
                        'content': prompt
                    }
                ],
                temperature=temperature,
                max_tokens=max_tokens,
                stream=False
            )
            
            content = response.choices[0].message.content
            logger.info(f'Generated response: {len(content)} characters')
            return content
            
        except Exception as e:
            logger.error(f'Generation failed: {e}')
            return '抱歉，我遇到了一些问题。请稍后再试。'
    
    async def generate_response_stream(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        model: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        """流式生成回复"""
        try:
            stream = await self.client.chat.completions.create(
                model=model or settings.OPENAI_MODEL,
                messages=[
                    {
                        'role': 'system',
                        'content': '你是一个专业、友好、乐于助人的智能客服助手。'
                    },
                    {
                        'role': 'user',
                        'content': prompt
                    }
                ],
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True
            )
            
            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
                    
        except Exception as e:
            logger.error(f'Stream generation failed: {e}')
            yield '抱歉，我遇到了一些问题。'

# 创建全局实例
chat_service = ChatService()