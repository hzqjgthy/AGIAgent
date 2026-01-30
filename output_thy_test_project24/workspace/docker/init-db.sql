-- 智能客服系统数据库初始化脚本

-- 创建数据库（如果不存在）
CREATE DATABASE IF NOT EXISTS customer_service;

-- 连接到数据库
\c customer_service;

-- 创建扩展
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- 创建默认知识库
INSERT INTO knowledge_bases (name, description, created_at, updated_at)
VALUES ('默认知识库', '系统默认的知识库，包含常见问题和产品文档', NOW(), NOW())
ON CONFLICT DO NOTHING;

-- 创建测试用户（密码：password123）
INSERT INTO users (username, email, hashed_password, full_name, is_active, created_at, updated_at)
VALUES ('admin', 'admin@example.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5NU7xIXU2bq4K', '系统管理员', true, NOW(), NOW())
ON CONFLICT DO NOTHING;

-- 创建测试对话
INSERT INTO conversations (user_id, title, status, created_at, updated_at)
VALUES (1, '测试对话', 'active', NOW(), NOW())
ON CONFLICT DO NOTHING;

-- 输出初始化完成信息
SELECT 'Database initialized successfully!' AS status;