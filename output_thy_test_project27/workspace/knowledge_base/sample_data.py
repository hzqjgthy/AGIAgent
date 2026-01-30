"""
示例知识库数据
用于初始化和测试系统
"""

SAMPLE_KNOWLEDGE = [
    {
        "text": """
RAG（Retrieval-Augmented Generation）是一种结合了检索和生成的AI技术。
它通过从知识库中检索相关信息，然后使用大语言模型生成准确的回答。
RAG的主要优势包括：可以访问实时信息、减少幻觉、提供可追溯的来源。
应用场景包括：智能客服、文档问答、知识检索等。
        """,
        "metadata": {
            "category": "技术介绍",
            "topic": "RAG",
            "source": "技术文档"
        },
        "entities": [
            {"name": "RAG", "type": "技术", "description": "检索增强生成技术"},
            {"name": "AI技术", "type": "领域", "description": "人工智能技术"},
            {"name": "大语言模型", "type": "技术", "description": "Large Language Model"}
        ],
        "relations": [
            ("RAG", "属于", "AI技术"),
            ("RAG", "使用", "大语言模型")
        ]
    },
    {
        "text": """
GraphRAG是RAG的增强版本，它结合了知识图谱技术。
通过构建实体和关系的图谱，GraphRAG能够更好地理解复杂的问题。
知识图谱可以帮助系统理解实体之间的关系，提供更精准的检索结果。
GraphRAG特别适合处理多跳推理和复杂关系查询的场景。
        """,
        "metadata": {
            "category": "技术介绍",
            "topic": "GraphRAG",
            "source": "技术文档"
        },
        "entities": [
            {"name": "GraphRAG", "type": "技术", "description": "图增强的检索生成"},
            {"name": "知识图谱", "type": "技术", "description": "Knowledge Graph"},
            {"name": "实体", "type": "概念", "description": "知识图谱的基本单元"},
            {"name": "关系", "type": "概念", "description": "实体之间的连接"}
        ],
        "relations": [
            ("GraphRAG", "基于", "知识图谱"),
            ("GraphRAG", "增强", "RAG"),
            ("知识图谱", "包含", "实体"),
            ("知识图谱", "包含", "关系")
        ]
    },
    {
        "text": """
智能客服系统可以提供24/7不间断的客户服务。
它可以自动回答常见问题，减少人工客服的工作量。
通过机器学习，系统可以不断优化回答质量。
关键功能包括：自动问答、多轮对话、情感分析、工单创建等。
        """,
        "metadata": {
            "category": "产品介绍",
            "topic": "智能客服",
            "source": "产品文档"
        },
        "entities": [
            {"name": "智能客服", "type": "产品", "description": "Intelligent Customer Service"},
            {"name": "机器学习", "type": "技术", "description": "Machine Learning"},
            {"name": "自动问答", "type": "功能", "description": "自动回答问题"},
            {"name": "多轮对话", "type": "功能", "description": "Multi-turn Dialogue"},
            {"name": "情感分析", "type": "功能", "description": "Sentiment Analysis"}
        ],
        "relations": [
            ("智能客服", "使用", "机器学习"),
            ("智能客服", "提供", "自动问答"),
            ("智能客服", "支持", "多轮对话"),
            ("智能客服", "具备", "情感分析")
        ]
    },
    {
        "text": """
我们的智能客服产品定价方案：
- 基础版：免费，支持1000次/月查询，基础RAG功能
- 专业版：¥999/月，支持10000次/月查询，完整RAG+GraphRAG
- 企业版：联系销售，无限查询，私有化部署，定制开发
所有版本都提供技术支持和系统维护服务。
        """,
        "metadata": {
            "category": "产品定价",
            "topic": "价格方案",
            "source": "商业文档"
        },
        "entities": [
            {"name": "基础版", "type": "产品版本", "description": "免费版本"},
            {"name": "专业版", "type": "产品版本", "description": "付费专业版本"},
            {"name": "企业版", "type": "产品版本", "description": "企业定制版本"},
            {"name": "RAG", "type": "功能", "description": "检索增强生成"},
            {"name": "GraphRAG", "type": "功能", "description": "图增强检索"}
        ],
        "relations": [
            ("基础版", "包含", "RAG"),
            ("专业版", "包含", "RAG"),
            ("专业版", "包含", "GraphRAG"),
            ("企业版", "包含", "GraphRAG")
        ]
    },
    {
        "text": """
系统技术架构：
前端：使用React构建，提供现代化的用户界面
后端：FastAPI框架，提供高性能的API服务
向量数据库：ChromaDB，存储文档向量
知识图谱：NetworkX，构建实体关系图谱
部署：Docker容器化，支持一键部署
技术栈：Python 3.12、TypeScript、Tailwind CSS
        """,
        "metadata": {
            "category": "技术架构",
            "topic": "系统设计",
            "source": "技术文档"
        },
        "entities": [
            {"name": "React", "type": "技术", "description": "前端框架"},
            {"name": "FastAPI", "type": "技术", "description": "Python Web框架"},
            {"name": "ChromaDB", "type": "数据库", "description": "向量数据库"},
            {"name": "NetworkX", "type": "库", "description": "图计算库"},
            {"name": "Docker", "type": "技术", "description": "容器化技术"}
        ],
        "relations": [
            ("前端", "使用", "React"),
            ("后端", "使用", "FastAPI"),
            ("系统", "存储", "ChromaDB"),
            ("系统", "构建", "NetworkX"),
            ("系统", "部署", "Docker")
        ]
    },
    {
        "text": """
常见问题FAQ：
Q1: 如何开始使用智能客服系统？
A1: 访问我们的网站，注册账号即可免费试用基础版。

Q2: 支持哪些文档格式？
A2: 目前支持PDF、TXT、MD、DOCX格式，后续会支持更多格式。

Q3: 数据安全如何保障？
A3: 我们采用企业级加密，所有数据都存储在安全的云环境中，企业版支持私有化部署。

Q4: 如何集成到现有系统？
A4: 我们提供RESTful API和SDK，可以轻松集成到任何系统中。

Q5: 支持多语言吗？
A5: 目前主要支持中文和英文，其他语言正在开发中。
        """,
        "metadata": {
            "category": "FAQ",
            "topic": "常见问题",
            "source": "帮助文档"
        },
        "entities": [
            {"name": "注册账号", "type": "操作", "description": "用户注册"},
            {"name": "PDF", "type": "文件格式", "description": "文档格式"},
            {"name": "数据安全", "type": "概念", "description": "数据保护"},
            {"name": "API", "type": "技术", "description": "应用程序接口"},
            {"name": "多语言", "type": "功能", "description": "支持多种语言"}
        ],
        "relations": [
            ("用户", "可以", "注册账号"),
            ("系统", "支持", "PDF"),
            ("系统", "保障", "数据安全"),
            ("系统", "提供", "API"),
            ("系统", "支持", "多语言")
        ]
    }
]


def get_sample_knowledge():
    """获取示例知识库数据"""
    return SAMPLE_KNOWLEDGE


def get_sample_categories():
    """获取知识分类"""
    return list(set([doc["metadata"]["category"] for doc in SAMPLE_KNOWLEDGE]))


def get_sample_topics():
    """获取主题列表"""
    return list(set([doc["metadata"]["topic"] for doc in SAMPLE_KNOWLEDGE]))