import { useMutation, useQuery } from '@tanstack/react-query';
import apiClient from './api';

export interface Document {
  id: number;
  filename: string;
  file_type: string;
  file_size: number;
  status: string;
  chunk_count: number;
  created_at: string;
}

export const useGetDocuments = () => {
  return useQuery({
    queryKey: ['documents'],
    queryFn: () => apiClient.get('/knowledge/documents'),
  });
};

export const useUploadDocument = () => {
  return useMutation({
    mutationFn: async (file: File) => {
      const formData = new FormData();
      formData.append('file', file);
      
      // 使用原生fetch因为axios处理FormData可能有问题
      const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';
      const response = await fetch(`${API_BASE_URL}/knowledge/upload`, {
        method: 'POST',
        body: formData,
      });
      
      if (!response.ok) {
        throw new Error('上传失败');
      }
      
      return response.json();
    },
  });
};

export const useDeleteDocument = () => {
  return useMutation({
    mutationFn: (documentId: number) =>
      apiClient.delete(`/knowledge/documents/${documentId}`),
  });
};

export const useGetGraphStats = () => {
  return useQuery({
    queryKey: ['graph-stats'],
    queryFn: () => apiClient.get('/knowledge/graph/stats'),
  });
};

export const useSearchGraph = () => {
  return useMutation({
    mutationFn: ({ entity, depth = 2 }: { entity: string; depth?: number }) =>
      apiClient.get('/knowledge/graph/search', { params: { entity, depth } }),
  });
};

export const useGetSubgraph = () => {
  return useMutation({
    mutationFn: ({ entity, radius = 2 }: { entity: string; radius?: number }) =>
      apiClient.get('/knowledge/graph/subgraph', { params: { entity, radius } }),
  });
};