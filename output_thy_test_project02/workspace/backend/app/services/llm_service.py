"""
LLM服务
整合RAG和GraphRAG，提供统一的智能问答接口
"""
from typing import List, Dict, Any, Optional
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.memory import ConversationBufferMemory
from loguru import logger

from app.core.config import settings
from app.services.rag_service import rag_service
from app.services.graphrag_service import graphrag_service


class LLMService:
    """LLM服务类，整合RAG和GraphRAG"""
    
    def __init__(self):
        """初始化LLM服务"""
        self.llm = ChatOpenAI(
            openai_api_key=settings.OPENAI_API_KEY,
            openai_api_base=settings.OPENAI_API_BASE,
            model=settings.OPENAI_MODEL,
            temperature=0.7,
            max_tokens=2000
        )
        
        # 创建对话模板
        self.chat_prompt = ChatPromptTemplate.from_messages([
            ("system", """你是一个专业的智能客服助手，具有以下特点：
1. 友好、专业、耐心
2. 能够基于知识库准确回答问题
3. 当不确定答案时，会诚实告知
4. 可以处理复杂的多轮对话
5. 关注用户体验和满意度

请用中文回答问题。"""),
            MessagesPlaceholder(variable_name="history"),
            ("human", "{input}")
        ])
        
        logger.info("LLM服务初始化完成")
    
    async def chat(
        self,
        message: str,
        conversation_id: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
        use_rag: bool = True,
        use_graphrag: bool = True,
        rag_only: bool = False,
        graphrag_only: bool = False
    ) -> Dict[str, Any]:
        """
        智能对话接口
        
        Args:
            message: 用户消息
            conversation_id: 会话ID
            history: 对话历史
            use_rag: 是否使用RAG
            use_graphrag: 是否使用GraphRAG
            rag_only: 仅使用RAG
            graphrag_only: 仅使用GraphRAG
            
        Returns:
            回复结果和元数据
        """
        try:
            # 准备对话历史
            if not history:
                history = []
            
            # 决定使用哪种检索方式
            responses = []
            
            if rag_only or (use_rag and not graphrag_only):
                # 使用RAG
                logger.info("使用RAG进行回答")
                rag_response = await rag_service.generate_answer(
                    question=message,
                    conversation_history=history
                )
                responses.append({
                    "type": "rag",
                    "response": rag_response,
                    "weight": 0.5
                })
            
            if graphrag_only or (use_graphrag and not rag_only):
                # 使用GraphRAG
                logger.info("使用GraphRAG进行回答")
                graph_response = await graphrag_service.generate_answer_with_graph(
                    question=message,
                    conversation_history=history
                )
                responses.append({
                    "type": "graphrag",
                    "response": graph_response,
                    "weight": 0.5
                })
            
            # 如果同时使用RAG和GraphRAG，需要合并结果
            if len(responses) == 2:
                return await self._merge_responses(message, history, responses)
            elif len(responses) == 1:
                return self._format_single_response(responses[0])
            else:
                # 不使用任何检索，直接使用LLM
                return await self._direct_chat(message, history)
                
        except Exception as e:
            logger.error(f"对话处理失败: {str(e)}")
            return {
                "answer": "抱歉，处理您的请求时出现错误，请稍后重试。",
                "sources": [],
                "confidence": 0.0,
                "method": "error"
            }
    
    async def _merge_responses(
        self,
        message: str,
        history: List[Dict[str, str]],
        responses: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """合并RAG和GraphRAG的响应"""
        try:
            rag_resp = responses[0]["response"]
            graph_resp = responses[1]["response"]
            
            # 计算加权置信度
            rag_confidence = rag_resp.get("confidence", 0.5)
            graph_confidence = graph_resp.get("confidence", 0.5)
            
            # 选择置信度更高的答案
            if rag_confidence > graph_confidence:
                primary_answer = rag_resp["answer"]
                primary_sources = rag_resp["sources"]
                method = "rag"
                final_confidence = rag_confidence
            else:
                primary_answer = graph_resp["answer"]
                primary_sources = graph_resp["sources"]
                method = "graphrag"
                final_confidence = graph_confidence
            
            # 如果两者置信度都较高，可以结合两者的来源
            all_sources = []
            if rag_confidence > 0.6:
                all_sources.extend(rag_resp.get("sources", []))
            if graph_confidence > 0.6:
                all_sources.extend(graph_resp.get("sources", []))
            
            # 去重来源
            seen = set()
            unique_sources = []
            for source in all_sources:
                source_key = f"{source.get('doc_id', '')}-{source.get('title', source.get('name', ''))}"
                if source_key not in seen:
                    seen.add(source_key)
                    unique_sources.append(source)
            
            return {
                "answer": primary_answer,
                "sources": unique_sources[:10],  # 限制来源数量
                "confidence": final_confidence,
                "method": method,
                "rag_confidence": rag_confidence,
                "graph_confidence": graph_confidence,
                "graph_context": graph_resp.get("graph_context")
            }
            
        except Exception as e:
            logger.error(f"合并响应失败: {str(e)}")
            # 返回第一个可用的响应
            return self._format_single_response(responses[0])
    
    def _format_single_response(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """格式化单个响应"""
        resp = response["response"]
        resp["method"] = response["type"]
        return resp
    
    async def _direct_chat(
        self,
        message: str,
        history: List[Dict[str, str]]
    ) -> Dict[str, Any]:
        """直接使用LLM对话，不使用RAG"""
        try:
            # 构建提示
            prompt = self.chat_prompt.format_messages(
                history=[],
                input=message
            )
            
            # 调用LLM
            response = self.llm.predict_messages(prompt)
            answer = response.content
            
            return {
                "answer": answer,
                "sources": [],
                "confidence": 0.5,
                "method": "direct"
            }
            
        except Exception as e:
            logger.error(f"直接对话失败: {str(e)}")
            return {
                "answer": "抱歉，我暂时无法回答这个问题。",
                "sources": [],
                "confidence": 0.0,
                "method": "error"
            }
    
    async def stream_chat(
        self,
        message: str,
        history: Optional[List[Dict[str, str]]] = None,
        use_rag: bool = True
    ):
        """
        流式对话接口
        
        Args:
            message: 用户消息
            history: 对话历史
            use_rag: 是否使用RAG
            
        Yields:
            流式响应的片段
        """
        try:
            # 先获取RAG检索的上下文
            context = ""
            sources = []
            
            if use_rag:
                search_results = await rag_service.search(message, top_k=3)
                if search_results:
                    context = "\n\n".join([
                        f"【来源：{r['title']}】\n{r['content']}"
                        for r in search_results
                    ])
                    sources = [
                        {"doc_id": r['doc_id'], "title": r['title']}
                        for r in search_results
                    ]
            
            # 构建完整提示
            full_prompt = f"""基于以下知识库内容回答用户问题。

知识库内容：
{context if context else "无相关内容"}

用户问题：{message}

请给出专业、友好的回答。"""
            
            # 流式生成响应
            # 注意：这里需要实现真正的流式，当前是模拟
            response = await self.chat(message, history=history, use_rag=use_rag)
            
            # 模拟流式输出
            answer = response["answer"]
            chunk_size = len(answer) // 10 + 1
            
            for i in range(0, len(answer), chunk_size):
                yield answer[i:i+chunk_size]
            
            # 最后发送元数据
            yield {
                "type": "metadata",
                "sources": sources,
                "confidence": response.get("confidence", 0.5)
            }
            
        except Exception as e:
            logger.error(f"流式对话失败: {str(e)}")
            yield "抱歉，处理您的请求时出现错误。"
    
    async def analyze_intent(self, message: str) -> Dict[str, Any]:
        """
        意图识别
        
        Args:
            message: 用户消息
            
        Returns:
            意图分析结果
        """
        try:
            prompt = f"""分析以下用户消息的意图，返回JSON格式。
用户消息：{message}

意图类型包括：
- question: 提问
- complaint: 投诉
- request: 请求
- greeting: 问候
- goodbye: 告别
- unknown: 未知

只返回JSON，不要其他内容。"""

            response = self.llm.predict(prompt)
            
            # 简单解析（实际应该用更健壮的方法）
            try:
                import json
                result = json.loads(response)
                return result
            except:
                # 解析失败，返回默认值
                return {
                    "intent": "unknown",
                    "confidence": 0.5
                }
                
        except Exception as e:
            logger.error(f"意图识别失败: {str(e)}")
            return {
                "intent": "unknown",
                "confidence": 0.0
            }
    
    async def analyze_sentiment(self, message: str) -> Dict[str, Any]:
        """
        情感分析
        
        Args:
            message: 用户消息
            
        Returns:
            情感分析结果
        """
        try:
            prompt = f"""分析以下消息的情感，返回JSON格式。
消息：{message}

情感类型：
- positive: 积极
- neutral: 中性
- negative: 消极

返回格式：{{"sentiment": "类型", "score": 0-1的分数}}
只返回JSON，不要其他内容。"""

            response = self.llm.predict(prompt)
            
            try:
                import json
                result = json.loads(response)
                return result
            except:
                return {
                    "sentiment": "neutral",
                    "score": 0.5
                }
                
        except Exception as e:
            logger.error(f"情感分析失败: {str(e)}")
            return {
                "sentiment": "neutral",
                "score": 0.5
            }
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        try:
            # 测试LLM是否可用
            test_response = self.llm.predict("你好")
            
            return {
                "status": "healthy",
                "model": settings.OPENAI_MODEL,
                "test_response_length": len(test_response)
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }


# 创建全局LLM服务实例
llm_service = LLMService()