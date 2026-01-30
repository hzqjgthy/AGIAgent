from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Table, Enum as SQLEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import enum

# 用户角色枚举
class UserRole(str, enum.Enum):
    ADMIN = 'admin'
    STAFF = 'staff'
    CUSTOMER = 'customer'

# 会话状态枚举
class SessionStatus(str, enum.Enum):
    ACTIVE = 'active'
    WAITING = 'waiting'
    CLOSED = 'closed'
    TRANSFERRED = 'transferred'

# 消息类型枚举
class MessageType(str, enum.Enum):
    TEXT = 'text'
    IMAGE = 'image'
    FILE = 'file'
    SYSTEM = 'system'

# 知识库类型枚举
class KBType(str, enum.Enum):
    GENERAL = 'general'
    PRODUCT = 'product'
    POLICY = 'policy'
    FAQ = 'faq'
    TECHNICAL = 'technical'

# RAG类型枚举
class RAGType(str, enum.Enum):
    VECTOR = 'vector'
    GRAPH = 'graph'
    HYBRID = 'hybrid'

# 用户模型
class User(Base):
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100))
    role = Column(SQLEnum(UserRole), default=UserRole.CUSTOMER, nullable=False)
    is_active = Column(Boolean, default=True)
    phone = Column(String(20))
    avatar_url = Column(String(500))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_login = Column(DateTime(timezone=True))
    
    # 关系
    sessions_as_customer = relationship('ChatSession', foreign_keys='ChatSession.customer_id', back_populates='customer')
    sessions_as_agent = relationship('ChatSession', foreign_keys='ChatSession.agent_id', back_populates='agent')
    messages = relationship('Message', back_populates='sender')
    tickets = relationship('Ticket', back_populates='creator')
    ratings = relationship('Rating', back_populates='user')

# 聊天会话模型
class ChatSession(Base):
    __tablename__ = 'chat_sessions'
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), unique=True, index=True, nullable=False)
    customer_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    agent_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    status = Column(SQLEnum(SessionStatus), default=SessionStatus.WAITING, nullable=False)
    title = Column(String(200))
    summary = Column(Text)
    priority = Column(Integer, default=5)  # 1-10, 10最高
    tags = Column(String(500))  # JSON格式存储标签
    rag_type = Column(SQLEnum(RAGType), default=RAGType.HYBRID)
    satisfaction_score = Column(Integer, nullable=True)  # 1-5星
    resolution_time = Column(Integer, nullable=True)  # 秒
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    closed_at = Column(DateTime(timezone=True), nullable=True)
    
    # 关系
    customer = relationship('User', foreign_keys=[customer_id], back_populates='sessions_as_customer')
    agent = relationship('User', foreign_keys=[agent_id], back_populates='sessions_as_agent')
    messages = relationship('Message', back_populates='session', cascade='all, delete-orphan')
    ticket = relationship('Ticket', back_populates='session', uselist=False)

# 消息模型
class Message(Base):
    __tablename__ = 'messages'
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey('chat_sessions.id'), nullable=False)
    sender_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    message_type = Column(SQLEnum(MessageType), default=MessageType.TEXT, nullable=False)
    content = Column(Text, nullable=False)
    metadata = Column(Text)  # JSON格式存储额外信息
    is_rag_response = Column(Boolean, default=False)
    rag_confidence = Column(Integer, nullable=True)  # 0-100
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关系
    session = relationship('ChatSession', back_populates='messages')
    sender = relationship('User', back_populates='messages')

# 工单模型
class Ticket(Base):
    __tablename__ = 'tickets'
    
    id = Column(Integer, primary_key=True, index=True)
    ticket_number = Column(String(50), unique=True, index=True, nullable=False)
    session_id = Column(Integer, ForeignKey('chat_sessions.id'), nullable=True)
    creator_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    subject = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    status = Column(String(50), default='open')  # open, in_progress, resolved, closed
    priority = Column(String(20), default='medium')  # low, medium, high, urgent
    category = Column(String(100))
    assigned_to = Column(Integer, ForeignKey('users.id'), nullable=True)
    resolution = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    
    # 关系
    session = relationship('ChatSession', back_populates='ticket')
    creator = relationship('User', foreign_keys=[creator_id], back_populates='tickets')
    assignee = relationship('User', foreign_keys=[assigned_to])

# 知识库文档模型
class KBDocument(Base):
    __tablename__ = 'kb_documents'
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    doc_type = Column(SQLEnum(KBType), default=KBType.GENERAL, nullable=False)
    source = Column(String(100))  # 来源：文档、网页、手动录入等
    file_path = Column(String(500))
    metadata = Column(Text)  # JSON格式
    version = Column(Integer, default=1)
    is_active = Column(Boolean, default=True)
    view_count = Column(Integer, default=0)
    created_by = Column(Integer, ForeignKey('users.id'))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 关系
    chunks = relationship('KBChunk', back_populates='document', cascade='all, delete-orphan')

# 知识库分块模型
class KBChunk(Base):
    __tablename__ = 'kb_chunks'
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey('kb_documents.id'), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    embedding_id = Column(String(100))  # Qdrant中的向量ID
    metadata = Column(Text)  # JSON格式
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关系
    document = relationship('KBDocument', back_populates='chunks')

# 评分模型
class Rating(Base):
    __tablename__ = 'ratings'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    session_id = Column(Integer, ForeignKey('chat_sessions.id'), nullable=False)
    score = Column(Integer, nullable=False)  # 1-5星
    feedback = Column(Text)
    category = Column(String(50))  # service, knowledge, speed等
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关系
    user = relationship('User', back_populates='ratings')

# 系统配置模型
class SystemConfig(Base):
    __tablename__ = 'system_configs'
    
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, nullable=False)
    value = Column(Text)
    description = Column(String(500))
    config_type = Column(String(50))  # string, int, float, bool, json
    is_public = Column(Boolean, default=False)  # 是否可被前端访问
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())