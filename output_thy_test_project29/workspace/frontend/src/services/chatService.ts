const API_BASE = 'http://localhost:8000/api/v1';

export interface ChatStreamCallbacks {
  onChunk: (chunk: string) => void;
  onComplete: (data: any) => void;
  onError?: (error: string) => void;
}

export const chatService = {
  async chatStream(
    query: string,
    conversationId: number | null,
    callbacks: ChatStreamCallbacks
  ): Promise<void> {
    const response = await fetch(`${API_BASE}/chat/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        query,
        conversation_id: conversationId,
        use_rag: true,
        use_graph: true,
      }),
    });

    if (!response.ok) {
      throw new Error('Failed to connect to chat service');
    }

    const reader = response.body?.getReader();
    const decoder = new TextDecoder();

    if (!reader) {
      throw new Error('Response body is null');
    }

    try {
      while (true) {
        const { done, value } = await reader.read();
        
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6);
            
            if (data.trim()) {
              try {
                const parsed = JSON.parse(data);
                
                if (parsed.content) {
                  callbacks.onChunk(parsed.content);
                }
                
                if (parsed.done) {
                  callbacks.onComplete(parsed);
                }
                
                if (parsed.error) {
                  callbacks.onError?.(parsed.error);
                }
              } catch (e) {
                // Skip invalid JSON
              }
            }
          }
        }
      }
    } finally {
      reader.releaseLock();
    }
  },

  async getConversations() {
    const response = await fetch(`${API_BASE}/chat/conversations`);
    return response.json();
  },

  async getMessages(conversationId: number) {
    const response = await fetch(`${API_BASE}/chat/conversations/${conversationId}/messages`);
    return response.json();
  },

  async getAnalytics() {
    const response = await fetch(`${API_BASE}/chat/analytics`);
    return response.json();
  },

  async submitFeedback(messageId: number, rating: number, comment?: string) {
    const response = await fetch(`${API_BASE}/chat/feedback/${messageId}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ rating, comment }),
    });
    return response.json();
  },
};