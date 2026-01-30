from typing import List, Dict, Any, Optional
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.memory import ConversationBufferMemory
from langchain.chains import ConversationChain
from langchain.schema import HumanMessage, AIMessage, SystemMessage
from loguru import logger
from ...core.config import settings

class LLMService:
    '''
    LLM服务类
    负责与语言模型交互，生成对话回复
    '''
    
    def __init__(self):
        self.llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            temperature=settings.OPENAI_TEMPERATURE,
            api_key=settings.OPENAI_API_KEY,
            max_tokens=2000
        )
        
        # 系统提示模板
        self.system_prompt = '''你是一个专业的智能客服助手。你的职责是：

1. 准确理解用户的问题和需求
2. 基于提供的知识库信息给出准确答案
3. 如果知识库中没有相关信息，诚实告知用户
4. 保持友好、专业的沟通风格
5. 使用简洁清晰的语言回答问题
6. 对于复杂问题，可以分步骤解释

请始终基于提供的上下文信息回答，不要编造内容。'''
        
        # 对话历史提示模板
        self.conversation_template = ChatPromptTemplate.from_messages([
            ('system', self.system_prompt),
            MessagesPlaceholder(variable_name='history'),
            ('human', '{input}')
        ])
        
        # RAG提示模板
        self.rag_template = ChatPromptTemplate.from_messages([
            ('system', self.system_prompt + '\n\n以下是从知识库检索到的相关信息：\n{context}'),
            MessagesPlaceholder(variable_name='history'),
            ('human', '{input}')
        ])
        
        # 对话记忆存储
        self.conversation_memories: Dict[str, ConversationBufferMemory] = {}
        
        logger.info('LLM服务初始化完成')
    
    def get_memory(self, conversation_id: str) -> ConversationBufferMemory:
        '''
        获取或创建对话记忆
        
        Args:
            conversation_id: 对话ID
            
        Returns:
            对话记忆对象
        '''
        if conversation_id not in self.conversation_memories:
            self.conversation_memories[conversation_id] = ConversationBufferMemory(
                return_messages=True,
                memory_key='history'
            )
        return self.conversation_memories[conversation_id]
    
    def generate_response(self,
                         query: str,
                         conversation_id: str,
                         context: str = '',
                         history: List[Dict[str, str]] = None) -> Dict[str, Any]:
        '''
        生成回复
        
        Args:
            query: 用户查询
            conversation_id: 对话ID
            context: 检索到的上下文
            history: 对话历史
            
        Returns:
            包含回复和元数据的字典
        '''
        try:
            # 准备消息历史
            messages = []
            messages.append(SystemMessage(content=self.system_prompt))
            
            # 添加上下文（如果有）
            if context:
                context_msg = f'以下是从知识库检索到的相关信息：\n{context}'
                messages.append(SystemMessage(content=context_msg))
            
            # 添加历史消息
            if history:
                for msg in history[-10:]:  # 只保留最近10轮对话
                    if msg['role'] == 'user':
                        messages.append(HumanMessage(content=msg['content']))
                    elif msg['role'] == 'assistant':
                        messages.append(AIMessage(content=msg['content']))
            
            # 添加当前查询
            messages.append(HumanMessage(content=query))
            
            # 生成回复
            response = self.llm.invoke(messages)
            
            # 计算token使用量（简化计算）
            input_tokens = sum(len(m.content) for m in messages) // 4
            output_tokens = len(response.content) // 4
            
            result = {
                'response': response.content,
                'model_used': settings.OPENAI_MODEL,
                'tokens_used': input_tokens + output_tokens,
                'input_tokens': input_tokens,
                'output_tokens': output_tokens,
                'conversation_id': conversation_id
            }
            
            logger.info(f'生成回复成功，对话ID: {conversation_id}, token使用: {result["tokens_used"]}')
            return result
            
        except Exception as e:
            logger.error(f'生成回复失败: {str(e)}')
            return {
                'response': '抱歉，我遇到了一些问题，请稍后再试。',
                'error': str(e)
            }
    
    def generate_response_with_rag(self,
                                  query: str,
                                  conversation_id: str,
                                  rag_context: Dict[str, Any]) -> Dict[str, Any]:
        '''
        使用RAG上下文生成回复
        
        Args:
            query: 用户查询
            conversation_id: 对话ID
            rag_context: RAG检索上下文
            
        Returns:
            包含回复和元数据的字典
        '''
        try:
            # 格式化上下文
            context = self._format_rag_context(rag_context)
            
            # 检查是否有相关上下文
            if not context:
                no_context_response = '''抱歉，我在知识库中没有找到与您问题相关的信息。

您可以：
1. 尝试用不同的方式描述您的问题
2. 联系人工客服获取帮助
3. 访问我们的帮助中心查看更多信息'''
                
                return {
                    'response': no_context_response,
                    'has_context': False,
                    'sources': []
                }
            
            # 生成回复
            result = self.generate_response(
                query=query,
                conversation_id=conversation_id,
                context=context,
                history=rag_context.get('history', [])
            )
            
            # 添加来源信息
            result['has_context'] = True
            result['sources'] = rag_context.get('sources', [])
            result['confidence_score'] = rag_context.get('confidence_score', 0.0)
            
            return result
            
        except Exception as e:
            logger.error(f'RAG生成回复失败: {str(e)}')
            return {
                'response': '抱歉，处理您的请求时出现了错误。',
                'error': str(e)
            }
    
    def _format_rag_context(self, rag_context: Dict[str, Any]) -> str:
        '''
        格式化RAG上下文
        
        Args:
            rag_context: RAG检索上下文
            
        Returns:
            格式化的上下文字符串
        '''
        context_parts = []
        
        # 向量检索结果
        vector_results = rag_context.get('vector_results', [])
        if vector_results:
            context_parts.append('=== 从文档中找到的相关信息 ===')
            for i, doc in enumerate(vector_results[:5], 1):
                content = doc.get('page_content', '')
                metadata = doc.get('metadata', {})
                source = metadata.get('source', '未知来源')
                context_parts.append(f'\n[i] 来源: {source}\n内容: {content[:500]}')
        
        # 图谱检索结果
        graph_results = rag_context.get('graph_results', [])
        if graph_results:
            context_parts.append('\n=== 从知识图谱中找到的相关信息 ===')
            for i, graph in enumerate(graph_results[:3], 1):
                entity = graph.get('entity', {})
                neighbors = graph.get('neighbors', [])
                context_parts.append(
                    f'\n[i] 实体: {entity.get("name", "未知")} ({entity.get("type", "N/A")})'
                )
                if neighbors:
                    neighbor_names = [n.get('name', '') for n in neighbors[:5]]
                    context_parts.append(f'    相关: {", ".join(neighbor_names)}')
        
        return '\n'.join(context_parts)
    
    def stream_response(self,
                       query: str,
                       conversation_id: str,
                       context: str = ''):
        '''
        流式生成回复
        
        Args:
            query: 用户查询
            conversation_id: 对话ID
            context: 检索到的上下文
            
        Yields:
            回复文本片段
        '''
        try:
            # 准备消息
            messages = [
                SystemMessage(content=self.system_prompt),
                HumanMessage(content=query)
            ]
            
            if context:
                messages.insert(1, SystemMessage(content=f'上下文信息：\n{context}'))
            
            # 流式生成
            for chunk in self.llm.stream(messages):
                if hasattr(chunk, 'content'):
                    yield chunk.content
                elif isinstance(chunk, str):
                    yield chunk
                    
        except Exception as e:
            logger.error(f'流式生成失败: {str(e)}')
            yield '抱歉，生成回复时出现错误。'
    
    def clear_conversation(self, conversation_id: str) -> bool:
        '''
        清除对话记忆
        
        Args:
            conversation_id: 对话ID
            
        Returns:
            是否成功
        '''
        try:
            if conversation_id in self.conversation_memories:
                del self.conversation_memories[conversation_id]
                logger.info(f'清除对话记忆成功，对话ID: {conversation_id}')
                return True
            return False
        except Exception as e:
            logger.error(f'清除对话记忆失败: {str(e)}')
            return False
    
    def summarize_conversation(self, conversation_id: str, history: List[Dict[str, str]]) -> str:
        '''
        总结对话内容
        
        Args:
            conversation_id: 对话ID
            history: 对话历史
            
        Returns:
            对话总结
        '''
        try:
            summary_prompt = ChatPromptTemplate.from_messages([
                ('system', '请总结以下对话的主要内容，包括用户的问题和助手提供的解决方案。'),
                ('human', '{conversation}')
            ])
            
            # 格式化对话历史
            conversation_text = '\n'.join([
                f'{msg["role"]}: {msg["content"]}' 
                for msg in history[-20:]
            ])
            
            # 生成总结
            messages = summary_prompt.format_messages(conversation=conversation_text)
            response = self.llm.invoke(messages)
            
            logger.info(f'对话总结完成，对话ID: {conversation_id}')
            return response.content
            
        except Exception as e:
            logger.error(f'对话总结失败: {str(e)}')
            return '无法生成对话总结'
    
    def extract_intent(self, query: str) -> Dict[str, Any]:
        '''
        提取用户意图
        
        Args:
            query: 用户查询
            
        Returns:
            意图信息
        '''
        try:
            intent_prompt = ChatPromptTemplate.from_messages([
                ('system', '''分析用户查询的意图。返回JSON格式：
{
  "intent": "主要意图",
  "entities": ["实体1", "实体2"],
  "urgency": "high/medium/low",
  "category": "问题类别"
}'''),
                ('human', '{query}')
            ])
            
            messages = intent_prompt.format_messages(query=query)
            response = self.llm.invoke(messages)
            
            import json
            try:
                intent_info = json.loads(response.content)
            except:
                intent_info = {
                    'intent': 'general_inquiry',
                    'entities': [],
                    'urgency': 'low',
                    'category': 'general'
                }
            
            logger.info(f'意图提取完成: {intent_info["intent"]}')
            return intent_info
            
        except Exception as e:
            logger.error(f'意图提取失败: {str(e)}')
            return {
                'intent': 'unknown',
                'entities': [],
                'urgency': 'low',
                'category': 'general'
            }
    
    def suggest_questions(self, query: str, context: str = '') -> List[str]:
        '''
        建议相关问题
        
        Args:
            query: 用户查询
            context: 上下文信息
            
        Returns:
            建议问题列表
        '''
        try:
            suggest_prompt = ChatPromptTemplate.from_messages([
                ('system', '''基于用户查询和上下文，生成3-5个相关的后续问题建议。
问题应该简洁、有用，帮助用户深入了解相关主题。
以JSON数组格式返回：["问题1", "问题2", "问题3"]'''),
                ('human', '查询: {query}\n上下文: {context}')
            ])
            
            messages = suggest_prompt.format_messages(query=query, context=context)
            response = self.llm.invoke(messages)
            
            import json
            try:
                suggestions = json.loads(response.content)
                if isinstance(suggestions, list) and len(suggestions) <= 5:
                    return suggestions
            except:
                pass
            
            # 默认建议
            return [
                '这个问题还有其他相关信息吗？',
                '您需要更详细的解释吗？',
                '这个问题解决了您的需求吗？'
            ]
            
        except Exception as e:
            logger.error(f'生成建议问题失败: {str(e)}')
            return []
    
    def evaluate_response_quality(self, response: str, query: str) -> Dict[str, Any]:
        '''
        评估回复质量
        
        Args:
            response: 回复内容
            query: 用户查询
            
        Returns:
            质量评估结果
        '''
        try:
            eval_prompt = ChatPromptTemplate.from_messages([
                ('system', '''评估回复的质量，从以下维度打分（1-5分）：
- 相关性：回复是否解决了用户问题
- 准确性：信息是否准确
- 完整性：是否提供了足够信息
- 清晰度：表达是否清晰易懂

返回JSON格式：
{
  "relevance": 分数,
  "accuracy": 分数,
  "completeness": 分数,
  "clarity": 分数,
  "overall": 总分,
  "feedback": "简短评语"
}'''),
                ('human', '查询: {query}\n回复: {response}')
            ])
            
            messages = eval_prompt.format_messages(query=query, response=response)
            result = self.llm.invoke(messages)
            
            import json
            try:
                evaluation = json.loads(result.content)
            except:
                evaluation = {
                    'relevance': 3,
                    'accuracy': 3,
                    'completeness': 3,
                    'clarity': 3,
                    'overall': 3.0,
                    'feedback': '无法评估'
                }
            
            logger.info(f'回复质量评估完成，总分: {evaluation["overall"]}')
            return evaluation
            
        except Exception as e:
            logger.error(f'回复质量评估失败: {str(e)}')
            return {
                'relevance': 3,
                'accuracy': 3,
                'completeness': 3,
                'clarity': 3,
                'overall': 3.0,
                'feedback': '评估失败'
            }