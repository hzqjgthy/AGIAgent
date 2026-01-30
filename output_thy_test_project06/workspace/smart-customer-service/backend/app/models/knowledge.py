from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.database import Base
import enum

class EntityType(str, enum.Enum):
    """实体类型枚举"""
    PERSON = 'person'
    ORGANIZATION = 'organization'
    LOCATION = 'location'
    PRODUCT = 'product'
    CONCEPT = 'concept'
    EVENT = 'event'
    TECHNOLOGY = 'technology'
    OTHER = 'other'

class RelationType(str, enum.Enum):
    """关系类型枚举"""
    IS_A = 'is_a'
    PART_OF = 'part_of'
    RELATED_TO = 'related_to'
    CAUSES = 'causes'
    CAUSED_BY = 'caused_by'
    CONTAINS = 'contains'
    LOCATION_OF = 'location_of'
    WORKS_FOR = 'works_for'
    MANUFACTURES = 'manufactures'
    SIMILAR_TO = 'similar_to'
    DEFINED_AS = 'defined_as'

class KnowledgeEntity(Base):
    """知识图谱实体模型"""
    __tablename__ = 'knowledge_entities'
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    entity_type = Column(String(50), nullable=False)
    description = Column(Text)
    
    # Neo4j节点引用
    neo4j_id = Column(String(100), unique=True)
    
    # 实体属性（JSON格式）
    properties = Column(Text)
    
    # 来源文档
    source_document_id = Column(Integer, ForeignKey('documents.id'))
    
    # 统计信息
    mention_count = Column(Integer, default=1)
    confidence_score = Column(Float, default=1.0)
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 关系
    source_relations = relationship('KnowledgeRelation', foreign_keys='KnowledgeRelation.source_entity_id', back_populates='source_entity')
    target_relations = relationship('KnowledgeRelation', foreign_keys='KnowledgeRelation.target_entity_id', back_populates='target_entity')
    
    def __repr__(self):
        return f'<KnowledgeEntity {self.name}>'

class KnowledgeRelation(Base):
    """知识图谱关系模型"""
    __tablename__ = 'knowledge_relations'
    
    id = Column(Integer, primary_key=True, index=True)
    source_entity_id = Column(Integer, ForeignKey('knowledge_entities.id'), nullable=False)
    target_entity_id = Column(Integer, ForeignKey('knowledge_entities.id'), nullable=False)
    relation_type = Column(String(50), nullable=False)
    
    # 关系描述和属性
    description = Column(Text)
    properties = Column(Text)  # JSON格式的额外属性
    
    # Neo4j关系引用
    neo4j_id = Column(String(100), unique=True)
    
    # 来源文档
    source_document_id = Column(Integer, ForeignKey('documents.id'))
    
    # 统计信息
    mention_count = Column(Integer, default=1)
    confidence_score = Column(Float, default=1.0)
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 关系
    source_entity = relationship('KnowledgeEntity', foreign_keys=[source_entity_id], back_populates='source_relations')
    target_entity = relationship('KnowledgeEntity', foreign_keys=[target_entity_id], back_populates='target_relations')
    
    def __repr__(self):
        return f'<KnowledgeRelation {self.source_entity.name} -{self.relation_type}-> {self.target_entity.name}>'