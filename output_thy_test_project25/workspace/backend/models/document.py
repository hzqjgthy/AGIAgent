from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean
from sqlalchemy.sql import func
from database import Base

class Document(Base):
    '''文档模型'''
    __tablename__ = 'documents'
    
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False, comment='文件名')
    file_path = Column(String(500), nullable=False, comment='文件路径')
    file_type = Column(String(50), nullable=False, comment='文件类型')
    file_size = Column(Integer, comment='文件大小(字节)')
    content = Column(Text, comment='文档内容')
    chunk_count = Column(Integer, default=0, comment='分块数量')
    is_processed = Column(Boolean, default=False, comment='是否已处理')
    status = Column(String(50), default='pending', comment='处理状态')
    error_message = Column(Text, comment='错误信息')
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment='创建时间')
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), comment='更新时间')
    
    def __repr__(self):
        return f'<Document {self.filename}>'