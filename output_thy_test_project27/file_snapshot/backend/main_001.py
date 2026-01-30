"""
智能客服系统主应用
FastAPI应用入口
"""

from fastapi import FastAPI, UploadFile, File, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import uvicorn
from typing import List, Dict, Any
from pydantic import BaseModel
import logging

from config import settings
from core import RAGEngine, GraphRAGEngine


# 请求模型
class KnowledgeRequest(BaseModel):
    """添加知识请求模型"""
    text: str
    metadata: Dict[str, Any] = None


class ChatRequest(BaseModel):
    """聊天请求模型"""
    query: str
    use_graph: bool = True

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# 全局变量
rag_engine = None
graph_rag_engine = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    global rag_engine, graph_rag_engine
    
    # 启动时初始化
    logger.info("正在初始化RAG引擎...")
    rag_engine = RAGEngine(persist_directory=settings.CHROMA_PERSIST_DIR)
    
    logger.info("正在初始化GraphRAG引擎...")
    graph_rag_engine = GraphRAGEngine(persist_directory=settings.GRAPH_PERSIST_DIR)
    
    logger.info("系统初始化完成！")
    
    yield
    
    # 关闭时清理
    logger.info("系统正在关闭...")


# 创建FastAPI应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 健康检查
@app.get("/health")
async def health_check():
    """健康检查接口"""
    return {
        "status": "healthy",
        "app_name": settings.APP_NAME,
        "version": settings.APP_VERSION
    }


# 获取系统统计信息
@app.get("/api/v1/stats")
async def get_stats():
    """获取系统统计信息"""
    try:
        rag_count = rag_engine.get_collection_count() if rag_engine else 0
        graph_stats = graph_rag_engine.get_graph_statistics() if graph_rag_engine else {}
        
        return {
            "rag_documents": rag_count,
            "graph_nodes": graph_stats.get('total_nodes', 0),
            "graph_edges": graph_stats.get('total_edges', 0),
            "entity_count": graph_stats.get('entity_nodes', 0),
            "document_count": graph_stats.get('document_nodes', 0)
        }
    except Exception as e:
        logger.error(f"获取统计信息失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# 添加文档到知识库
@app.post("/api/v1/knowledge/add")
async def add_knowledge(text: str, metadata: Dict[str, Any] = None):
    """
    添加知识到知识库
    
    Args:
        text: 知识文本
        metadata: 元数据（可选）
    """
    try:
        # 添加到向量数据库
        success = rag_engine.add_documents([text], [metadata or {}])
        
        if success:
            # 简单的实体提取（实际应用中应该使用NER模型）
            entities = extract_entities(text)
            
            # 添加到知识图谱
            graph_rag_engine.add_knowledge(text, entities, metadata)
            
            return {"status": "success", "message": "知识添加成功"}
        else:
            raise HTTPException(status_code=500, detail="添加到向量数据库失败")
            
    except Exception as e:
        logger.error(f"添加知识失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# 批量添加文档
@app.post("/api/v1/knowledge/batch")
async def batch_add_knowledge(documents: List[Dict[str, Any]]):
    """
    批量添加文档到知识库
    
    Args:
        documents: 文档列表 [{"text": "...", "metadata": {...}}]
    """
    try:
        texts = [doc['text'] for doc in documents]
        metadatas = [doc.get('metadata', {}) for doc in documents]
        
        # 添加到向量数据库
        success = rag_engine.add_documents(texts, metadatas)
        
        if success:
            # 添加到知识图谱
            for doc in documents:
                entities = extract_entities(doc['text'])
                graph_rag_engine.add_knowledge(doc['text'], entities, doc.get('metadata', {}))
            
            return {"status": "success", "count": len(documents)}
        else:
            raise HTTPException(status_code=500, detail="批量添加失败")
            
    except Exception as e:
        logger.error(f"批量添加知识失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# 智能问答接口
@app.post("/api/v1/chat")
async def chat(query: str, use_graph: bool = True):
    """
    智能问答接口
    
    Args:
        query: 用户问题
        use_graph: 是否使用图增强检索
    """
    try:
        # RAG检索
        rag_results = rag_engine.similarity_search(query, k=3)
        
        # GraphRAG检索
        graph_results = []
        if use_graph:
            graph_results = graph_rag_engine.hybrid_search(query, top_k=3)
        
        # 合并检索结果
        context = build_context(rag_results, graph_results)
        
        # 生成回答（这里简化处理，实际应该使用LLM）
        response = generate_response(query, context)
        
        return {
            "query": query,
            "answer": response,
            "sources": get_sources(rag_results, graph_results)
        }
        
    except Exception as e:
        logger.error(f"问答失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# 上传文档
@app.post("/api/v1/documents/upload")
async def upload_document(file: UploadFile = File(...)):
    """
    上传文档到知识库
    
    Args:
        file: 上传的文件
    """
    try:
        # 检查文件类型
        if not file.filename.endswith(tuple(settings.ALLOWED_EXTENSIONS)):
            raise HTTPException(
                status_code=400, 
                detail=f"不支持的文件类型。支持的类型: {settings.ALLOWED_EXTENSIONS}"
            )
        
        # 读取文件内容
        content = await file.read()
        
        # 根据文件类型解析
        if file.filename.endswith('.txt'):
            text = content.decode('utf-8')
        elif file.filename.endswith('.md'):
            text = content.decode('utf-8')
        else:
            # 简化处理，其他类型暂不支持
            text = content.decode('utf-8', errors='ignore')
        
        # 添加到知识库
        metadata = {
            "filename": file.filename,
            "file_type": file.filename.split('.')[-1]
        }
        
        success = rag_engine.add_documents([text], [metadata])
        
        if success:
            entities = extract_entities(text)
            graph_rag_engine.add_knowledge(text, entities, metadata)
            
            return {
                "status": "success",
                "message": f"文件 {file.filename} 上传成功",
                "filename": file.filename
            }
        else:
            raise HTTPException(status_code=500, detail="文件处理失败")
            
    except Exception as e:
        logger.error(f"上传文件失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# 清空知识库
@app.delete("/api/v1/knowledge/clear")
async def clear_knowledge():
    """清空知识库"""
    try:
        rag_engine.delete_collection()
        return {"status": "success", "message": "知识库已清空"}
    except Exception as e:
        logger.error(f"清空知识库失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# 辅助函数
def extract_entities(text: str) -> List[Dict[str, str]]:
    """
    简单的实体提取（实际应用中应该使用NER模型）
    
    Args:
        text: 输入文本
        
    Returns:
        实体列表
    """
    # 这里使用简单的规则提取，实际应该使用专业的NER模型
    entities = []
    
    # 提取常见关键词（示例）
    keywords = ['产品', '服务', '功能', '价格', '技术', '支持', '问题', '解决方案']
    
    for keyword in keywords:
        if keyword in text:
            entities.append({
                'name': keyword,
                'type': 'keyword',
                'description': f'{keyword}相关内容'
            })
    
    return entities


def build_context(rag_results: List, graph_results: List) -> str:
    """构建上下文"""
    context_parts = []
    
    if rag_results:
        context_parts.append("【向量检索结果】")
        for i, doc in enumerate(rag_results[:2], 1):
            context_parts.append(f"{i}. {doc.page_content}")
    
    if graph_results:
        context_parts.append("\n【图增强检索结果】")
        for i, result in enumerate(graph_results[:2], 1):
            context_parts.append(f"{i}. {result.get('content', '')}")
    
    return "\n".join(context_parts)


def generate_response(query: str, context: str) -> str:
    """
    生成回答（简化版，实际应该使用LLM）
    
    Args:
        query: 用户问题
        context: 检索上下文
        
    Returns:
        生成的回答
    """
    # 这里使用规则生成，实际应该调用LLM API
    if not context.strip():
        return "抱歉，我在知识库中没有找到相关信息。您可以尝试换个问题或添加更多知识文档。"
    
    # 简单的匹配规则（实际应该使用LLM生成）
    response = f"根据知识库，关于您的问题【{query}】，我找到了以下相关信息：\n\n{context}\n\n希望这些信息对您有帮助！如果需要更详细的解答，请提供更多背景信息。"
    
    return response


def get_sources(rag_results: List, graph_results: List) -> List[Dict[str, Any]]:
    """获取来源信息"""
    sources = []
    
    for doc in rag_results[:2]:
        sources.append({
            'type': 'vector',
            'content': doc.page_content[:100] + "..."
        })
    
    for result in graph_results[:2]:
        sources.append({
            'type': 'graph',
            'content': result.get('content', '')[:100] + "..."
        })
    
    return sources


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG
    )