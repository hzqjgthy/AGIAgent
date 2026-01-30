from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from langchain.document_loaders import TextLoader, PyPDFLoader
from typing import List, Dict, Any, Optional
from app.core.config import settings
import chromadb
from chromadb.config import Settings as ChromaSettings
import os
from loguru import logger

class RAGService:
    '''RAG检索增强生成服务'''
    
    def __init__(self):
        # 初始化嵌入模型
        self.embeddings = OpenAIEmbeddings(
            openai_api_key=settings.OPENAI_API_KEY,
            model=settings.OPENAI_EMBEDDING_MODEL
        )
        
        # 初始化LLM
        self.llm = ChatOpenAI(
            openai_api_key=settings.OPENAI_API_KEY,
            model=settings.OPENAI_MODEL,
            temperature=0.7
        )
        
        # 初始化ChromaDB
        self.chroma_client = chromadb.PersistentClient(
            path=settings.CHROMA_PERSIST_DIR,
            settings=ChromaSettings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # 初始化文本分割器
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            length_function=len,
            separators=['\n\n', '\n', '。', '！', '？', '；', ' ', '']
        )
        
        # 自定义提示模板
        self.prompt_template = PromptTemplate(
            template='''你是一个专业的智能客服助手。请基于以下知识库内容来回答用户的问题。

知识库内容：
{context}

用户问题：{question}

请提供准确、友好、专业的回答。如果知识库中没有相关信息，请诚实告知，不要编造答案。

回答：''',
            input_variables=['context', 'question']
        )
        
        self.vector_store = None
        self.qa_chain = None
    
    def initialize_vector_store(self, collection_name: str = 'customer_service'):
        '''初始化向量存储'''
        try:
            self.vector_store = Chroma(
                client=self.chroma_client,
                collection_name=collection_name,
                embedding_function=self.embeddings
            )
            
            # 初始化QA链
            self.qa_chain = RetrievalQA.from_chain_type(
                llm=self.llm,
                chain_type='stuff',
                retriever=self.vector_store.as_retriever(
                    search_kwargs={'k': settings.TOP_K_RESULTS}
                ),
                return_source_documents=True,
                chain_type_kwargs={'prompt': self.prompt_template}
            )
            
            logger.info(f'向量存储初始化成功: {collection_name}')
            return True
        except Exception as e:
            logger.error(f'向量存储初始化失败: {str(e)}')
            return False
    
    def load_documents(self, file_path: str) -> List[Any]:
        '''加载文档'''
        try:
            file_ext = os.path.splitext(file_path)[1].lower()
            
            if file_ext == '.pdf':
                loader = PyPDFLoader(file_path)
            elif file_ext in ['.txt', '.md']:
                loader = TextLoader(file_path, encoding='utf-8')
            else:
                raise ValueError(f'不支持的文件类型: {file_ext}')
            
            documents = loader.load()
            logger.info(f'成功加载文档: {file_path}, 页数/块数: {len(documents)}')
            return documents
        except Exception as e:
            logger.error(f'加载文档失败: {file_path}, 错误: {str(e)}')
            return []
    
    def split_documents(self, documents: List[Any]) -> List[Any]:
        '''分割文档'''
        try:
            splits = self.text_splitter.split_documents(documents)
            logger.info(f'文档分割完成，共 {len(splits)} 个块')
            return splits
        except Exception as e:
            logger.error(f'文档分割失败: {str(e)}')
            return []
    
    def index_documents(self, documents: List[Any], metadatas: Optional[List[Dict]] = None) -> bool:
        '''索引文档到向量数据库'''
        try:
            if not self.vector_store:
                self.initialize_vector_store()
            
            # 添加文档到向量存储
            self.vector_store.add_documents(
                documents=documents,
                metadatas=metadatas if metadatas else None
            )
            
            logger.info(f'成功索引 {len(documents)} 个文档块')
            return True
        except Exception as e:
            logger.error(f'文档索引失败: {str(e)}')
            return False
    
    def process_and_index_file(self, file_path: str, metadata: Optional[Dict] = None) -> bool:
        '''处理并索引单个文件'''
        try:
            # 加载文档
            documents = self.load_documents(file_path)
            if not documents:
                return False
            
            # 分割文档
            splits = self.split_documents(documents)
            if not splits:
                return False
            
            # 添加元数据
            metadatas = [metadata or {} for _ in splits]
            
            # 索引文档
            return self.index_documents(splits, metadatas)
        except Exception as e:
            logger.error(f'处理文件失败: {file_path}, 错误: {str(e)}')
            return False
    
    def similarity_search(self, query: str, k: int = None) -> List[Dict]:
        '''相似性搜索'''
        try:
            if not self.vector_store:
                self.initialize_vector_store()
            
            k = k or settings.TOP_K_RESULTS
            results = self.vector_store.similarity_search_with_score(query, k=k)
            
            formatted_results = []
            for doc, score in results:
                formatted_results.append({
                    'content': doc.page_content,
                    'metadata': doc.metadata,
                    'score': float(score)
                })
            
            logger.info(f'检索到 {len(formatted_results)} 个相关文档')
            return formatted_results
        except Exception as e:
            logger.error(f'相似性搜索失败: {str(e)}')
            return []
    
    def generate_answer(self, question: str, chat_history: Optional[List[Dict]] = None) -> Dict[str, Any]:
        '''生成答案'''
        try:
            if not self.qa_chain:
                self.initialize_vector_store()
            
            # 调用QA链
            result = self.qa_chain({'query': question})
            
            # 提取源文档信息
            source_documents = []
            if 'source_documents' in result:
                for doc in result['source_documents']:
                    source_documents.append({
                        'content': doc.page_content,
                        'metadata': doc.metadata
                    })
            
            return {
                'answer': result['result'],
                'source_documents': source_documents,
                'question': question
            }
        except Exception as e:
            logger.error(f'生成答案失败: {str(e)}')
            return {
                'answer': '抱歉，我遇到了一些问题，请稍后再试。',
                'source_documents': [],
                'error': str(e)
            }
    
    def delete_collection(self, collection_name: str = 'customer_service') -> bool:
        '''删除集合'''
        try:
            self.chroma_client.delete_collection(collection_name)
            logger.info(f'成功删除集合: {collection_name}')
            return True
        except Exception as e:
            logger.error(f'删除集合失败: {str(e)}')
            return False
    
    def get_collection_info(self, collection_name: str = 'customer_service') -> Dict:
        '''获取集合信息'''
        try:
            collection = self.chroma_client.get_collection(collection_name)
            return {
                'name': collection.name,
                'count': collection.count(),
                'metadata': collection.metadata
            }
        except Exception as e:
            logger.error(f'获取集合信息失败: {str(e)}')
            return {}

# 创建全局RAG服务实例
rag_service = RAGService()
def process_and_index_file(self, file_path: str, metadata: dict = None) -> bool:
        '''处理并索引文件'''
        try:
            import os
            ext = os.path.splitext(file_path)[1].lower()
            
            content = ''
            if ext == '.pdf':
                content = self._extract_pdf(file_path)
            elif ext == '.docx':
                content = self._extract_docx(file_path)
            elif ext == '.txt':
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
            elif ext == '.md':
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
            else:
                self.logger.warning(f'不支持的文件类型: {ext}')
                return False
            
            if not content or len(content.strip()) < 10:
                self.logger.error(f'文件内容为空或过短: {file_path}')
                return False
            
            if metadata:
                metadata['source_file'] = file_path
                metadata['file_type'] = ext
            else:
                metadata = {'source_file': file_path, 'file_type': ext}
            
            self.index_document(content, metadata)
            self.logger.info(f'成功索引文件: {file_path}, 内容长度: {len(content)}')
            return True
            
        except Exception as e:
            self.logger.error(f'处理文件失败 {file_path}: {e}')
            return False
    
    def _extract_pdf(self, file_path: str) -> str:
        '''从PDF提取文本'''
        try:
            import fitz
            doc = fitz.open(file_path)
            text = ''
            for page in doc:
                text += page.get_text()
            doc.close()
            return text
        except ImportError:
            self.logger.warning('PyMuPDF未安装，尝试使用PyPDF2')
            try:
                import PyPDF2
                with open(file_path, 'rb') as f:
                    reader = PyPDF2.PdfReader(f)
                    text = ''
                    for page in reader.pages:
                        text += page.extract_text()
                return text
            except Exception as e:
                self.logger.error(f'PDF提取失败: {e}')
                return ''
        except Exception as e:
            self.logger.error(f'PDF提取失败: {e}')
            return ''
    
    def _extract_docx(self, file_path: str) -> str:
        '''从DOCX提取文本'''
        try:
            from docx import Document
            doc = Document(file_path)
            text = '\n'.join([para.text for para in doc.paragraphs])
            return text
        except ImportError:
            self.logger.warning('python-docx未安装')
            return ''
        except Exception as e:
            self.logger.error(f'DOCX提取失败: {e}')
            return ''