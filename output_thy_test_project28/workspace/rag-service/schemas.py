from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional


class RAGQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=20)
    filters: Optional[Dict[str, Any]] = None


class RAGQueryResponse(BaseModel):
    query: str
    results: List[Dict[str, Any]]
    total_results: int
    search_time: float


class DocumentProcessRequest(BaseModel):
    document_id: int
    content: str
    title: str
    metadata: Optional[Dict[str, Any]] = None


class EmbeddingRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=10000)
    use_cache: bool = True


class EmbeddingResponse(BaseModel):
    text: str
    embedding: List[float]
    dimension: int
    model_name: str


class BatchEmbeddingRequest(BaseModel):
    texts: List[str] = Field(..., min_items=1, max_items=100)
    use_cache: bool = True


class BatchEmbeddingResponse(BaseModel):
    embeddings: List[List[float]]
    dimension: int
    model_name: str
    count: int


class DocumentStats(BaseModel):
    total_documents: int
    total_chunks: int
    collection_name: str