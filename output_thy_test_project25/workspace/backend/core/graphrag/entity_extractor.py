from typing import List, Dict, Any, Optional
from loguru import logger
import re
import json
from config import settings

class EntityExtractor:
    '''实体提取器 - 从文本中提取实体和关系'''
    
    def __init__(self):
        '''初始化实体提取器'''
        # 预定义实体类型模式
        self.patterns = {
            '产品': r'(产品|服务|系统|平台|软件)[\s]*[:：]?[\s]*([A-Za-z0-9\u4e00-\u9fa5]+)',
            '公司': r'(公司|企业|机构)[\s]*[:：]?[\s]*([A-Za-z0-9\u4e00-\u9fa5]+)',
            '技术': r'(技术|框架|库|工具)[\s]*[:：]?[\s]*([A-Za-z0-9\u4e00-\u9fa5]+)',
            '人员': r'(开发者|工程师|用户|客户)[\s]*[:：]?[\s]*([A-Za-z0-9\u4e00-\u9fa5]+)',
            '时间': r'(\d{4}年\d{1,2}月|\d{1,2}月\d{1,2}日|去年|今年|明年)',
            '数量': r'(\d+个|\d+项|\d+次|\d+台)',
        }
        
        logger.info('实体提取器初始化完成')
    
    async def extract_entities(
        self, 
        text: str,
        document_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        '''从文本中提取实体
        
        Args:
            text: 输入文本
            document_id: 文档ID
            
        Returns:
            实体列表
        '''
        entities = []
        
        # 使用规则提取
        for entity_type, pattern in self.patterns.items():
            matches = re.finditer(pattern, text)
            for match in matches:
                entity_name = match.group(2) if match.lastindex >= 2 else match.group(1)
                entities.append({
                    'name': entity_name,
                    'type': entity_type,
                    'confidence': 0.8,
                    'document_id': document_id
                })
        
        # 提取数字和关键词
        keywords = self._extract_keywords(text)
        for keyword in keywords:
            if not any(e['name'] == keyword for e in entities):
                entities.append({
                    'name': keyword,
                    'type': '关键词',
                    'confidence': 0.6,
                    'document_id': document_id
                })
        
        logger.info(f'从文本中提取了 {len(entities)} 个实体')
        return entities
    
    def _extract_keywords(self, text: str) -> List[str]:
        '''提取关键词
        
        Args:
            text: 输入文本
            
        Returns:
            关键词列表
        '''
        # 简单的关键词提取：提取高频词
        words = re.findall(r'[\u4e00-\u9fa5]{2,4}', text)
        word_freq = {}
        
        for word in words:
            if len(word) >= 2:
                word_freq[word] = word_freq.get(word, 0) + 1
        
        # 返回前10个高频词
        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        return [word for word, freq in sorted_words[:10]]
    
    async def extract_relations(
        self,
        text: str,
        entities: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        '''提取实体间的关系
        
        Args:
            text: 输入文本
            entities: 实体列表
            
        Returns:
            关系列表
        '''
        relations = []
        
        # 关系模式
        relation_patterns = [
            (r'(.+?)是(.+?)的(.+)', '包含'),
            (r'(.+?)使用(.+)', '使用'),
            (r'(.+?)支持(.+)', '支持'),
            (r'(.+?)属于(.+)', '属于'),
            (r'(.+?)需要(.+)', '需要'),
        ]
        
        entity_names = [e['name'] for e in entities]
        
        for pattern, relation_type in relation_patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                groups = match.groups()
                if len(groups) >= 2:
                    from_entity = groups[0].strip()
                    to_entity = groups[1].strip()
                    
                    # 验证实体是否在提取的实体列表中
                    if from_entity in entity_names and to_entity in entity_names:
                        relations.append({
                            'from': from_entity,
                            'to': to_entity,
                            'type': relation_type,
                            'confidence': 0.7
                        })
        
        logger.info(f'提取了 {len(relations)} 个关系')
        return relations
    
    async def build_knowledge_graph(
        self,
        text: str,
        document_id: Optional[str] = None
    ) -> Dict[str, Any]:
        '''构建知识图谱
        
        Args:
            text: 输入文本
            document_id: 文档ID
            
        Returns:
            知识图谱数据
        '''
        # 提取实体
        entities = await self.extract_entities(text, document_id)
        
        # 提取关系
        relations = await self.extract_relations(text, entities)
        
        return {
            'entities': entities,
            'relations': relations,
            'document_id': document_id
        }

# 创建全局实例
entity_extractor = EntityExtractor()