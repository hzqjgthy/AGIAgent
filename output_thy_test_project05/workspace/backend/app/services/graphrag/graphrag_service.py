from neo4j import GraphDatabase
from typing import List, Dict, Any, Optional
from langchain_openai import ChatOpenAI
from app.core.config import settings
import json
from loguru import logger

class GraphRAGService:
    def __init__(self):
        self.driver = None
        try:
            self.driver = GraphDatabase.driver(settings.NEO4J_URI, auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD))
        except:
            logger.warning('Neo4j未连接')
        self.llm = ChatOpenAI(openai_api_key=settings.OPENAI_API_KEY, model=settings.OPENAI_MODEL)
        logger.info('GraphRAG初始化完成')
    
    def close(self):
        if self.driver: self.driver.close()
    
    def execute_query(self, query: str, params: Dict = None) -> List[Dict]:
        if not self.driver: return []
        try:
            with self.driver.session() as session:
                return [r.data() for r in session.run(query, params or {})]
        except Exception as e:
            logger.error(f'查询失败: {e}')
            return []
    
    def create_entity(self, name: str, etype: str, desc: str = '') -> Optional[int]:
        if not self.driver: return None
        try:
            q = 'MERGE (e:Entity {name: $name}) ON CREATE SET e.type=$type, e.description=$desc RETURN id(e) as id'
            with self.driver.session() as s:
                r = s.run(q, name=name, type=etype, desc=desc).single()
                return r['id'] if r else None
        except:
            return None
    
    def create_relation(self, src: str, tgt: str, rtype: str) -> bool:
        if not self.driver: return False
        try:
            q = 'MATCH (s:Entity {name:$src}),(t:Entity {name:$tgt}) MERGE (s)-[r:RELATES_TO {type:$type}]->(t)'
            with self.driver.session() as s:
                s.run(q, src=src, tgt=tgt, type=rtype)
                return True
        except:
            return False
    
    def extract_entities(self, text: str) -> List[Dict]:
        try:
            p = f'提取实体JSON: {{"entities":[{{"name","type","description"}}]}}\n{text[:500]}'
            c = self.llm.invoke(p).content.strip()
            for m in ['```json','```']: c = c.split(m)[-1] if m in c else c
            return json.loads(c).get('entities', [])
        except:
            return []
    
    def build_graph(self, text: str) -> Dict:
        ents = self.extract_entities(text)
        for e in ents: self.create_entity(e['name'], e['type'], e.get('description',''))
        return {'entities': len(ents)}
    
    def search_graph(self, query: str) -> Dict[str, Any]:
        ents = self.extract_entities(query)
        if not ents:
            return {'answer': '无法识别实体', 'used': False}
        related = []
        for e in ents[:3]:
            results = self.execute_query('MATCH (e:Entity {name:$n})-[r]-(m) RETURN m.name,r.type LIMIT 10', {'n': e['name']})
            related.extend(results)
        ctx = '\n'.join([f"{r['m.name']} - {r.get('r.type','')}" for r in related[:10]])
        ans = self.llm.invoke(f'基于图谱信息回答:\n{ctx}\n问题:{query}').content
        return {'answer': ans, 'entities': [e['name'] for e in ents], 'used': True}
    
    def get_stats(self) -> Dict:
        try:
            r = self.execute_query('MATCH (n) RETURN count(n) as e')[0]
            return r
        except:
            return {'e': 0}

graphrag_service = GraphRAGService()
