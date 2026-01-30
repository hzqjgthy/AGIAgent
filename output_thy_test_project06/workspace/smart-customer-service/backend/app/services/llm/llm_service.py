import requests
import json
from typing import List, Dict, Any, Optional, AsyncGenerator
from app.core.config import settings
from loguru import logger
import time

class LLMService:
    """大语言模型服务"""
    
    def __init__(self):
        self.base_url = settings.OLLAMA_BASE_URL
        self.model = settings.OLLAMA_MODEL
        self.timeout = 300  # 5分钟超时
        self.stream_timeout = 600  # 10分钟流式超时
    
    def _make_request(
        self,
        prompt: str,
        stream: bool = False,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        top_p: float = 0.9,
        top_k: int = 40
    ) -> Dict[str, Any]:
        """
        发送请求到Ollama API
        
        Args:
            prompt: 输入提示词
            stream: 是否流式输出
            temperature: 温度参数
            max_tokens: 最大token数
            top_p: top-p采样参数
            top_k: top-k采样参数
            
        Returns:
            响应结果
        """
        try:
            url = f'{self.base_url}/api/generate'
            
            payload = {
                'model': self.model,
                'prompt': prompt,
                'stream': stream,
                'options': {
                    'temperature': temperature,
                    'num_predict': max_tokens,
                    'top_p': top_p,
                    'top_k': top_k
                }
            }
            
            logger.info(f'Sending request to Ollama: {url}')
            logger.debug(f'Prompt length: {len(prompt)} chars')
            
            response = requests.post(
                url,
                json=payload,
                timeout=self.timeout,
                headers={'Content-Type': 'application/json'}
            )
            
            response.raise_for_status()
            
            return response.json()
        except requests.exceptions.Timeout:
            logger.error(f'❌ LLM request timeout after {self.timeout}s')
            return {
                'error': '请求超时，请稍后重试',
                'response': ''
            }
        except requests.exceptions.RequestException as e:
            logger.error(f'❌ LLM request failed: {str(e)}')
            return {
                'error': f'请求失败: {str(e)}',
                'response': ''
            }
        except Exception as e:
            logger.error(f'❌ Unexpected error in LLM request: {str(e)}')
            return {
                'error': f'未知错误: {str(e)}',
                'response': ''
            }
    
    def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> Dict[str, Any]:
        """
        生成文本（非流式）
        
        Args:
            prompt: 输入提示词
            temperature: 温度参数
            max_tokens: 最大token数
            
        Returns:
            生成结果
        """
        try:
            start_time = time.time()
            
            result = self._make_request(
                prompt=prompt,
                stream=False,
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            elapsed_time = time.time() - start_time
            
            if 'error' in result:
                logger.error(f'LLM generation error: {result["error"]}')
                return {
                    'text': '',
                    'error': result['error'],
                    'model': self.model,
                    'elapsed_time': elapsed_time
                }
            
            response_text = result.get('response', '')
            
            logger.info(f'✅ LLM generated {len(response_text)} chars in {elapsed_time:.2f}s')
            
            return {
                'text': response_text,
                'model': self.model,
                'elapsed_time': elapsed_time,
                'prompt_tokens': len(prompt.split()),
                'completion_tokens': len(response_text.split())
            }
        except Exception as e:
            logger.error(f'❌ Failed to generate text: {str(e)}')
            return {
                'text': '',
                'error': str(e),
                'model': self.model
            }
    
    async def generate_stream(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> AsyncGenerator[str, None]:
        """
        流式生成文本
        
        Args:
            prompt: 输入提示词
            temperature: 温度参数
            max_tokens: 最大token数
            
        Yields:
            生成的文本片段
        """
        try:
            url = f'{self.base_url}/api/generate'
            
            payload = {
                'model': self.model,
                'prompt': prompt,
                'stream': True,
                'options': {
                    'temperature': temperature,
                    'num_predict': max_tokens
                }
            }
            
            logger.info(f'Starting stream generation to Ollama')
            
            async def stream_generator():
                try:
                    response = requests.post(
                        url,
                        json=payload,
                        stream=True,
                        timeout=self.stream_timeout,
                        headers={'Content-Type': 'application/json'}
                    )
                    
                    response.raise_for_status()
                    
                    for line in response.iter_lines():
                        if line:
                            try:
                                data = json.loads(line)
                                if 'response' in data:
                                    yield data['response']
                                
                                if data.get('done', False):
                                    logger.info('✅ Stream generation completed')
                                    break
                            except json.JSONDecodeError:
                                continue
                except Exception as e:
                    logger.error(f'❌ Stream generation error: {str(e)}')
                    yield f'\n[错误: {str(e)}]'
            
            async for chunk in stream_generator():
                yield chunk
        except Exception as e:
            logger.error(f'❌ Failed to setup stream generation: {str(e)}')
            yield f'\n[错误: {str(e)}]'
    
    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> Dict[str, Any]:
        """
        对话生成
        
        Args:
            messages: 消息历史列表
            temperature: 温度参数
            max_tokens: 最大token数
            
        Returns:
            生成结果
        """
        try:
            # 将消息历史转换为提示词
            prompt = self._format_chat_messages(messages)
            
            result = self.generate(
                prompt=prompt,
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            return result
        except Exception as e:
            logger.error(f'❌ Failed to generate chat: {str(e)}')
            return {
                'text': '',
                'error': str(e)
            }
    
    def _format_chat_messages(self, messages: List[Dict[str, str]]) -> str:
        """
        格式化消息历史为提示词
        
        Args:
            messages: 消息列表
            
        Returns:
            格式化的提示词
        """
        formatted = []
        
        for msg in messages:
            role = msg.get('role', 'user')
            content = msg.get('content', '')
            
            if role == 'system':
                formatted.append(f'System: {content}')
            elif role == 'user':
                formatted.append(f'User: {content}')
            elif role == 'assistant':
                formatted.append(f'Assistant: {content}')
        
        return '\n\n'.join(formatted)
    
    def check_health(self) -> bool:
        """
        检查Ollama服务健康状态
        
        Returns:
            服务是否可用
        """
        try:
            url = f'{self.base_url}/api/tags'
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            # 检查模型是否可用
            data = response.json()
            models = [m.get('name', '') for m in data.get('models', [])]
            
            model_available = any(self.model in m for m in models)
            
            if model_available:
                logger.info(f'✅ Ollama service healthy, model {self.model} available')
            else:
                logger.warning(f'⚠️ Ollama service running but model {self.model} not found')
                logger.info(f'Available models: {models}')
            
            return model_available
        except Exception as e:
            logger.error(f'❌ Ollama service unhealthy: {str(e)}')
            return False
    
    def pull_model(self, model_name: Optional[str] = None) -> Dict[str, Any]:
        """
        拉取模型
        
        Args:
            model_name: 模型名称，默认使用配置的模型
            
        Returns:
            拉取结果
        """
        try:
            model = model_name or self.model
            url = f'{self.base_url}/api/pull'
            
            logger.info(f'Pulling model: {model}')
            
            payload = {
                'name': model,
                'stream': False
            }
            
            response = requests.post(
                url,
                json=payload,
                timeout=600  # 10分钟超时
            )
            
            response.raise_for_status()
            
            logger.info(f'✅ Model {model} pulled successfully')
            
            return {
                'success': True,
                'model': model,
                'message': f'模型 {model} 拉取成功'
            }
        except requests.exceptions.Timeout:
            logger.error(f'❌ Model pull timeout')
            return {
                'success': False,
                'error': '模型拉取超时，请检查网络连接'
            }
        except Exception as e:
            logger.error(f'❌ Failed to pull model: {str(e)}')
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        获取模型信息
        
        Returns:
            模型信息
        """
        try:
            url = f'{self.base_url}/api/tags'
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            models = data.get('models', [])
            
            # 查找当前模型
            current_model_info = None
            for model in models:
                if self.model in model.get('name', ''):
                    current_model_info = model
                    break
            
            return {
                'current_model': self.model,
                'model_info': current_model_info,
                'all_models': [m.get('name', '') for m in models],
                'total_models': len(models)
            }
        except Exception as e:
            logger.error(f'❌ Failed to get model info: {str(e)}')
            return {
                'error': str(e)
            }

# 创建全局单例
_llm_service = None

def get_llm_service() -> LLMService:
    """获取LLM服务单例"""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service