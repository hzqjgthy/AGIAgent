"""
实体和关系抽取服务
从文本中提取实体和关系，用于构建知识图谱
"""
from typing import List, Dict, Tuple, Optional
import re
import logging
from collections import defaultdict
from .graph_store import get_graph_store
from ..core.config import settings

logger = logging.getLogger(__name__)


class EntityExtractor:
    """实体提取器"""
    
    def __init__(self):
        """初始化实体提取器"""
        self.graph_store = get_graph_store()
        
        # 定义实体类型和对应的模式
        self.entity_patterns = {
            'PRODUCT': [
                r'产品?\s+([A-Z][A-Za-z0-9\s\-]+)',
                r'([A-Z]{2,}(?:\s+[A-Z]{2,})*)',  # 全大写的可能是产品名
            ],
            'ORGANIZATION': [
                r'([A-Z][a-z]+\s+(?:公司|企业|集团|科技|有限公司))',
            ],
            'CONCEPT': [
                r'([A-Z][a-z]+\s+(?:技术|系统|方案|方法))',
            ]
        }
        
        # 定义关系类型
        self.relation_keywords = {
            'CONTAINS': ['包含', '含有', '具有', '包括'],
            'DEPENDS_ON': ['依赖', '需要', '基于', '依靠'],
            'RELATED_TO': ['相关', '关联', '涉及'],
            'SOLVES': ['解决', '处理', '处理'],
            'PRODUCES': ['生成', '产生', '输出'],
            'IMPROVES': ['改进', '优化', '提升'],
        }
    
    def extract_entities(
        self,
        text: str,
        max_entities: int = 50
    ) -> List[Dict]:
        """
        从文本中提取实体
        Args:
            text: 输入文本
            max_entities: 最大实体数量
        Returns:
            实体列表
        """
        entities = []
        
        # 简单的实体提取逻辑
        # 在实际项目中，可以使用NER模型（如spaCy、HanLP等）
        
        # 提取中文词组（2-6个字）
        chinese_words = re.findall(r'[\u4e00-\u9fff]{2,6}', text)
        
        # 统计词频
        word_freq = defaultdict(int)
        for word in chinese_words:
            word_freq[word] += 1
        
        # 过滤高频词（可能是实体）
        threshold = max(2, len(chinese_words) // 100)
        for word, freq in word_freq.items():
            if freq >= threshold and len(word) >= 2:
                entities.append({
                    'name': word,
                    'type': self._guess_entity_type(word),
                    'confidence': min(1.0, freq / 10.0)
                })
                
                if len(entities) >= max_entities:
                    break
        
        # 按置信度排序
        entities.sort(key=lambda x: x['confidence'], reverse=True)
        
        logger.info(f'从文本中提取了 {len(entities)} 个实体')
        return entities
    
    def _guess_entity_type(self, entity_name: str) -> str:
        """
        根据实体名称猜测类型
        Args:
            entity_name: 实体名称
        Returns:
            实体类型
        """
        # 简单的规则判断
        tech_keywords = ['系统', '技术', '算法', '模型', '方法']
        product_keywords = ['产品', '服务', '平台', '工具']
        
        for keyword in tech_keywords:
            if keyword in entity_name:
                return 'TECHNOLOGY'
        
        for keyword in product_keywords:
            if keyword in entity_name:
                return 'PRODUCT'
        
        return 'CONCEPT'
    
    def extract_relations(
        self,
        text: str,
        entities: List[Dict]
    ) -> List[Dict]:
        """
        从文本中提取实体间的关系
        Args:
            text: 输入文本
            entities: 实体列表
        Returns:
            关系列表
        """
        relations = []
        entity_names = [e['name'] for e in entities]
        
        # 按句子分割
        sentences = re.split(r'[。！？\n]', text)
        
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 5:
                continue
            
            # 查找句子中出现的实体
            found_entities = [
                name for name in entity_names
                if name in sentence
            ]
            
            # 如果句子中有多个实体，尝试提取关系
            if len(found_entities) >= 2:
                for i in range(len(found_entities)):
                    for j in range(i + 1, len(found_entities)):
                        source = found_entities[i]
                        target = found_entities[j]
                        
                        # 判断关系类型
                        relation_type = self._detect_relation_type(sentence)
                        
                        if relation_type:
                            relations.append({
                                'source': source,
                                'target': target,
                                'type': relation_type,
                                'context': sentence,
                                'confidence': 0.7
                            })
        
        logger.info(f'从文本中提取了 {len(relations)} 个关系')
        return relations
    
    def _detect_relation_type(self, sentence: str) -> Optional[str]:
        """
        检测句子中的关系类型
        Args:
            sentence: 句子文本
        Returns:
            关系类型
        """
        for relation_type, keywords in self.relation_keywords.items():
            for keyword in keywords:
                if keyword in sentence:
                    return relation_type
        return None
    
    def process_text_and_update_graph(
        self,
        text: str,
        document_id: Optional[int] = None
    ) -> Dict:
        """
        处理文本并更新图数据库
        Args:
            text: 输入文本
            document_id: 文档ID
        Returns:
            处理结果统计
        """
        # 提取实体
        entities = self.extract_entities(text)
        
        # 提取关系
        relations = self.extract_relations(text, entities)
        
        # 更新图数据库
        created_entities = 0
        created_relations = 0
        
        for entity in entities:
            entity_id = self.graph_store.create_entity(
                name=entity['name'],
                entity_type=entity['type'],
                properties={
                    'description': '',
                    'confidence': entity['confidence'],
                    'document_id': document_id
                }
            )
            if entity_id:
                created_entities += 1
        
        for relation in relations:
            success = self.graph_store.create_relation(
                source_name=relation['source'],
                target_name=relation['target'],
                relation_type=relation['type'],
                properties={
                    'description': relation['context'],
                    'confidence': relation['confidence'],
                    'document_id': document_id
                }
            )
            if success:
                created_relations += 1
        
        result = {
            'entities_extracted': len(entities),
            'relations_extracted': len(relations),
            'entities_created': created_entities,
            'relations_created': created_relations
        }
        
        logger.info(f'图更新完成: {result}')
        return result
    
    def batch_process_texts(
        self,
        texts: List[str],
        document_ids: Optional[List[int]] = None
    ) -> List[Dict]:
        """
        批量处理文本
        Args:
            texts: 文本列表
            document_ids: 文档ID列表
        Returns:
            处理结果列表
        """
        results = []
        
        for i, text in enumerate(texts):
            doc_id = document_ids[i] if document_ids else None
            try:
                result = self.process_text_and_update_graph(text, doc_id)
                results.append(result)
            except Exception as e:
                logger.error(f'处理文本失败: {e}')
                results.append({'error': str(e)})
        
        return results


# 全局单例
_entity_extractor: Optional[EntityExtractor] = None


def get_entity_extractor() -> EntityExtractor:
    """获取实体提取器单例"""
    global _entity_extractor
    if _entity_extractor is None:
        _entity_extractor = EntityExtractor()
    return _entity_extractor