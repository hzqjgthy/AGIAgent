import { useMutation } from '@tanstack/react-query';
import apiClient from './api';

export const useSearchKnowledge = () => {
  return useMutation({
    mutationFn: ({ query, use_graph = true, k = 5 }: { query: string; use_graph?: boolean; k?: number }) =>
      apiClient.post('/knowledge/search', { query, use_graph, k }),
  });
};

export const useGraphSearch = () => {
  return useMutation({
    mutationFn: ({ entity, depth = 2 }: { entity: string; depth?: number }) =>
      apiClient.get('/knowledge/graph/search', { params: { entity, depth } }),
  });
};