import React, { useState } from 'react';
import { Upload, FileText, Trash2, Search, Loader2 } from 'lucide-react';
import { useUploadDocument, useGetDocuments, useDeleteDocument } from '../services/knowledgeService';
import { useSearchKnowledge } from '../services/searchService';

const KnowledgePage: React.FC = () => {
  const [file, setFile] = useState<File | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [useGraph, setUseGraph] = useState(true);

  const { data: documents, isLoading } = useGetDocuments();
  const uploadDocument = useUploadDocument();
  const deleteDocument = useDeleteDocument();
  const searchKnowledge = useSearchKnowledge();

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
    }
  };

  const handleUpload = async () => {
    if (!file) return;

    try {
      await uploadDocument.mutateAsync(file);
      setFile(null);
      // Reset file input
      const fileInput = document.getElementById('file-upload') as HTMLInputElement;
      if (fileInput) fileInput.value = '';
    } catch (error) {
      console.error('上传失败:', error);
    }
  };

  const handleSearch = async () => {
    if (!searchQuery.trim()) return;
    searchKnowledge.mutate({ query: searchQuery, use_graph: useGraph, k: 5 });
  };

  const handleDelete = async (id: number) => {
    if (window.confirm('确定要删除这个文档吗？')) {
      try {
        await deleteDocument.mutateAsync(id);
      } catch (error) {
        console.error('删除失败:', error);
      }
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      <div className="max-w-7xl mx-auto">
        <div className="mb-6">
          <h1 className="text-3xl font-bold text-gray-800">知识库管理</h1>
          <p className="text-gray-600 mt-2">上传文档、管理知识库和搜索相关内容</p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* 左侧：上传和文档列表 */}
          <div className="lg:col-span-2 space-y-6">
            {/* 上传区域 */}
            <div className="bg-white rounded-lg shadow-sm p-6">
              <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
                <Upload size={24} />
                上传文档
              </h2>
              <div className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center">
                <input
                  id="file-upload"
                  type="file"
                  onChange={handleFileChange}
                  accept=".txt,.pdf,.docx"
                  className="hidden"
                />
                <label
                  htmlFor="file-upload"
                  className="cursor-pointer flex flex-col items-center"
                >
                  <FileText size={48} className="text-gray-400 mb-3" />
                  <p className="text-gray-600 mb-2">
                    {file ? file.name : '点击选择文件或拖拽文件到此处'}
                  </p>
                  <p className="text-sm text-gray-400">
                    支持 TXT, PDF, DOCX 格式，最大10MB
                  </p>
                </label>
              </div>
              {file && (
                <button
                  onClick={handleUpload}
                  disabled={uploadDocument.isPending}
                  className="mt-4 w-full py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-300 flex items-center justify-center gap-2"
                >
                  {uploadDocument.isPending ? (
                    <>
                      <Loader2 size={20} className="animate-spin" />
                      上传中...
                    </>
                  ) : (
                    '开始上传'
                  )}
                </button>
              )}
            </div>

            {/* 文档列表 */}
            <div className="bg-white rounded-lg shadow-sm p-6">
              <h2 className="text-xl font-semibold mb-4">文档列表</h2>
              {isLoading ? (
                <div className="flex items-center justify-center py-8">
                  <Loader2 size={32} className="animate-spin text-blue-600" />
                </div>
              ) : documents && documents.length > 0 ? (
                <div className="space-y-3">
                  {documents.map((doc) => (
                    <div
                      key={doc.id}
                      className="flex items-center justify-between p-4 border border-gray-200 rounded-lg hover:shadow-sm transition-shadow"
                    >
                      <div className="flex items-center gap-3 flex-1">
                        <FileText size={20} className="text-blue-600" />
                        <div>
                          <div className="font-medium text-gray-800">{doc.filename}</div>
                          <div className="text-sm text-gray-500 flex gap-3">
                            <span>{(doc.file_size / 1024).toFixed(1)} KB</span>
                            <span>{doc.chunk_count} 个分块</span>
                            <span
                              className={`px-2 py-0.5 rounded text-xs ${
                                doc.status === 'completed'
                                  ? 'bg-green-100 text-green-700'
                                  : doc.status === 'processing'
                                  ? 'bg-yellow-100 text-yellow-700'
                                  : 'bg-red-100 text-red-700'
                              }`}
                            >
                              {doc.status === 'completed'
                                ? '已完成'
                                : doc.status === 'processing'
                                ? '处理中'
                                : '失败'}
                            </span>
                          </div>
                        </div>
                      </div>
                      <button
                        onClick={() => handleDelete(doc.id)}
                        disabled={deleteDocument.isPending}
                        className="p-2 text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                      >
                        <Trash2 size={18} />
                      </button>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-center py-8 text-gray-400">
                  暂无文档，请上传文件
                </div>
              )}
            </div>
          </div>

          {/* 右侧：搜索 */}
          <div className="space-y-6">
            {/* 搜索框 */}
            <div className="bg-white rounded-lg shadow-sm p-6">
              <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
                <Search size={24} />
                知识搜索
              </h2>
              <div className="space-y-3">
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  onKeyPress={(e) => e.key === 'Enter' && handleSearch()}
                  placeholder="输入搜索关键词..."
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
                <div className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    id="use-graph"
                    checked={useGraph}
                    onChange={(e) => setUseGraph(e.target.checked)}
                    className="rounded"
                  />
                  <label htmlFor="use-graph" className="text-sm text-gray-600">
                    使用知识图谱增强
                  </label>
                </div>
                <button
                  onClick={handleSearch}
                  disabled={searchKnowledge.isPending}
                  className="w-full py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-300"
                >
                  {searchKnowledge.isPending ? '搜索中...' : '搜索'}
                </button>
              </div>

              {/* 搜索结果 */}
              {searchKnowledge.data && (
                <div className="mt-4 space-y-3">
                  <h3 className="font-semibold text-gray-700">
                    搜索结果 ({searchKnowledge.data.results.length})
                  </h3>
                  <div className="space-y-2 max-h-96 overflow-y-auto">
                    {searchKnowledge.data.results.map((result, index) => (
                      <div
                        key={index}
                        className="p-3 bg-gray-50 rounded-lg text-sm"
                      >
                        <div className="font-medium text-gray-800 mb-1">
                          {result.content.substring(0, 100)}...
                        </div>
                        <div className="text-xs text-gray-500">
                          相关度: {(result.score * 100).toFixed(1)}%
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default KnowledgePage;