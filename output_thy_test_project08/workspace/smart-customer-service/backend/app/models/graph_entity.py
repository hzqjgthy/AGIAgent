"""
图数据库实体模型
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from ..core.database import Base


class GraphEntity(Base):
    """图实体表 - 用于同步Neo4j中的实体"""
    __tablename__ = "graph_entities"
    
    id = Column(Integer, primary_key=True, index=True, comment='实体ID')
    neo4j_id = Column(String(100), unique=True, index=True, nullable=False, comment='Neo4j节点ID')
    entity_type = Column(String(50), nullable=False, index=True, comment='实体类型')
    name = Column(String(200), nullable=False, comment='实体名称')
    description = Column(Text, nullable=True, comment='实体描述')
    
    # 属性
    properties = Column(Text, nullable=True, comment='属性JSON')
    
    # 来源
    source_chunk_id = Column(Integer, ForeignKey("knowledge_chunks.id"), nullable=True, comment='来源知识块ID')
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment='创建时间')
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment='更新时间')
    
    # 关系
    relations_as_source = relationship("GraphRelation", foreign_keys="GraphRelation.source_entity_id", back_populates="source_entity")
    relations_as_target = relationship("GraphRelation", foreign_keys="GraphRelation.target_entity_id", back_populates="target_entity")
    
    def __repr__(self):
        return f'<GraphEntity {self.name}>'


class GraphRelation(Base):
    """图关系表 - 用于同步Neo4j中的关系"""
    __tablename__ = "graph_relations"
    
    id = Column(Integer, primary_key=True, index=True, comment='关系ID')
    neo4j_id = Column(String(100), unique=True, index=True, nullable=False, comment='Neo4j关系ID')
    relation_type = Column(String(50), nullable=False, index=True, comment='关系类型')
    
    # 外键
    source_entity_id = Column(Integer, ForeignKey("graph_entities.id"), nullable=False, index=True, comment='源实体ID')
    target_entity_id = Column(Integer, ForeignKey("graph_entities.id"), nullable=False, index=True, comment='目标实体ID')
    
    # 属性
    properties = Column(Text, nullable=True, comment='属性JSON')
    weight = Column(Integer, default=1, comment='权重')
    
    # 来源
    source_chunk_id = Column(Integer, ForeignKey("knowledge_chunks.id"), nullable=True, comment='来源知识块ID')
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment='创建时间')
    
    # 关系
    source_entity = relationship("GraphEntity", foreign_keys=[source_entity_id], back_populates="relations_as_source")
    target_entity = relationship("GraphEntity", foreign_keys=[target_entity_id], back_populates="relations_as_target")
    
    def __repr__(self):
        return f'<GraphRelation {self.source_entity.name} -> {self.target_entity.name}>'