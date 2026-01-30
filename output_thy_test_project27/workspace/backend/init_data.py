"""
数据初始化脚本
用于加载示例知识库数据到系统
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from core.rag_engine import RAGEngine
from core.graph_rag_engine import GraphRAGEngine
from knowledge_base.sample_data import get_sample_knowledge
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def initialize_knowledge_base():
    """初始化知识库"""
    logger.info("开始初始化知识库...")
    
    # 初始化引擎
    rag_engine = RAGEngine(persist_directory="./data/chroma")
    graph_rag_engine = GraphRAGEngine(persist_directory="./data/graph")
    
    # 获取示例数据
    sample_docs = get_sample_knowledge()
    
    logger.info(f"准备加载 {len(sample_docs)} 个文档...")
    
    # 加载每个文档
    for idx, doc in enumerate(sample_docs, 1):
        try:
            # 添加到向量数据库
            texts = [doc["text"]]
            metadatas = [doc["metadata"]]
            success = rag_engine.add_documents(texts, metadatas)
            
            if success:
                # 添加到知识图谱
                entities = doc.get("entities", [])
                relations = doc.get("relations", [])
                
                graph_rag_engine.add_knowledge(
                    doc["text"],
                    entities,
                    doc["metadata"]
                )
                
                # 构建实体关系
                if relations:
                    graph_rag_engine.build_entity_relations(
                        doc["text"],
                        relations
                    )
                
                logger.info(f"✓ 文档 {idx}/{len(sample_docs)} 加载成功: {doc['metadata'].get('topic', 'Unknown')}")
            else:
                logger.warning(f"✗ 文档 {idx}/{len(sample_docs)} 加载失败")
                
        except Exception as e:
            logger.error(f"✗ 文档 {idx} 加载出错: {str(e)}")
    
    # 显示统计信息
    logger.info("\n" + "="*50)
    logger.info("知识库初始化完成！")
    logger.info("="*50)
    
    rag_count = rag_engine.get_collection_count()
    graph_stats = graph_rag_engine.get_graph_statistics()
    
    logger.info(f"RAG文档数量: {rag_count}")
    logger.info(f"知识图谱节点数: {graph_stats['total_nodes']}")
    logger.info(f"知识图谱边数: {graph_stats['total_edges']}")
    logger.info(f"实体数量: {graph_stats['entity_nodes']}")
    logger.info(f"文档节点数: {graph_stats['document_nodes']}")
    logger.info("="*50)
    
    # 保存知识图谱
    graph_rag_engine.save_graph()
    logger.info("知识图谱已保存")
    
    return True


if __name__ == "__main__":
    try:
        initialize_knowledge_base()
        logger.info("\n✓ 初始化成功！系统已准备就绪。")
    except Exception as e:
        logger.error(f"\n✗ 初始化失败: {str(e)}")
        sys.exit(1)