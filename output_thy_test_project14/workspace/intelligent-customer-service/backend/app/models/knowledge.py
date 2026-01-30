"""
知识图谱模型
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.db.database import Base


class GraphEntity(Base):
    """图实体表"""
    __tablename__ = 'graph_entities'
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    entity_type = Column(String(100), index=True)  # PERSON, ORGANIZATION, PRODUCT, etc.
    description = Column(Text)
    
    # Neo4j中的ID
    neo4j_id = Column(Integer)
    
    # 统计信息
    occurrence_count = Column(Integer, default=1)
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f'<GraphEntity {self.name}>'


class GraphRelation(Base):
    """图关系表"""
    __tablename__ = 'graph_relations'
    
    id = Column(Integer, primary_key=True, index=True)
    source_entity_id = Column(Integer, ForeignKey('graph_entities.id'))
    target_entity_id = Column(Integer, ForeignKey('graph_entities.id'))
    relation_type = Column(String(100))  # KNOWS, WORKS_FOR, PART_OF, etc.
    
    # Neo4j中的关系ID
    neo4j_id = Column(Integer)
    
    # 关系属性
    properties = Column(Text)  # JSON格式
    weight = Column(Float, default=1.0)
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关系
    source_entity = relationship('GraphEntity', foreign_keys=[source_entity_id])
    target_entity = relationship('GraphEntity', foreign_keys=[target_entity_id])
    
    def __repr__(self):
        return f'<GraphRelation {self.source_entity_id}->{self.target_entity_id}>'