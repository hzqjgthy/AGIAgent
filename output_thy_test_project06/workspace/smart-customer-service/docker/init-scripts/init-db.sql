-- 初始化智能客服系统数据库

-- 创建扩展
CREATE EXTENSION IF NOT EXISTS 'uuid-ossp';
CREATE EXTENSION IF NOT EXISTS 'pg_trgm'; -- 用于全文搜索

-- 创建默认管理员用户
-- 密码: admin123 (需要通过应用程序的加密方式生成)
INSERT INTO users (username, email, hashed_password, full_name, is_admin, is_active)
VALUES ('admin', 'admin@smart-cs.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5NU9xKxn9UqWS', '系统管理员', true, true)
ON CONFLICT (username) DO NOTHING;

-- 创建示例对话
INSERT INTO conversations (user_id, title, status, session_id)
SELECT id, '示例对话', 'active', gen_random_uuid()::text
FROM users WHERE username = 'admin'
LIMIT 1;

-- 创建示例文档记录
INSERT INTO documents (filename, original_filename, file_path, file_type, status, uploaded_by)
SELECT ('example.pdf', '示例文档.pdf', '/knowledge-base/example.pdf', 'pdf', 'ready', id)
FROM users WHERE username = 'admin'
LIMIT 1;

-- 创建索引以优化查询性能
CREATE INDEX IF NOT EXISTS idx_conversations_user_id ON conversations(user_id);
CREATE INDEX IF NOT EXISTS idx_conversations_status ON conversations(status);
CREATE INDEX IF NOT EXISTS idx_conversations_created_at ON conversations(created_at DESC);

CREATE INDEX IF NOT EXISTS idx_messages_conversation_id ON messages(conversation_id);
CREATE INDEX IF NOT EXISTS idx_messages_created_at ON messages(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_messages_role ON messages(role);

CREATE INDEX IF NOT EXISTS idx_documents_uploaded_by ON documents(uploaded_by);
CREATE INDEX IF NOT EXISTS idx_documents_status ON documents(status);
CREATE INDEX IF NOT EXISTS idx_documents_file_type ON documents(file_type);
CREATE INDEX IF NOT EXISTS idx_documents_created_at ON documents(created_at DESC);

CREATE INDEX IF NOT EXISTS idx_document_chunks_document_id ON document_chunks(document_id);
CREATE INDEX IF NOT EXISTS idx_document_chunks_vector_id ON document_chunks(vector_id);

CREATE INDEX IF NOT EXISTS idx_knowledge_entities_name ON knowledge_entities USING gin(name gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_knowledge_entities_type ON knowledge_entities(entity_type);
CREATE INDEX IF NOT EXISTS idx_knowledge_relations_source ON knowledge_relations(source_entity_id);
CREATE INDEX IF NOT EXISTS idx_knowledge_relations_target ON knowledge_relations(target_entity_id);
CREATE INDEX IF NOT EXISTS idx_knowledge_relations_type ON knowledge_relations(relation_type);

-- 创建全文搜索配置
CREATE TEXT SEARCH CONFIGURATION IF NOT EXISTS chinese (COPY = simple);

COMMENT ON TABLE users IS '用户表';
COMMENT ON TABLE conversations IS '对话表';
COMMENT ON TABLE messages IS '消息表';
COMMENT ON TABLE documents IS '文档表';
COMMENT ON TABLE document_chunks IS '文档分块表';
COMMENT ON TABLE knowledge_entities IS '知识图谱实体表';
COMMENT ON TABLE knowledge_relations IS '知识图谱关系表';