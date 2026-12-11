import { apiClient } from "./api";
import type {
  ChatMessage,
  ChatMessageExchangeResponse,
  ChatSession,
  ChatSessionDetail,
} from "../types/chat";

export const chatService = {
  async createSession(title?: string): Promise<ChatSession> {
    const { data } = await apiClient.post<ChatSession>("/chat/sessions", {
      title: title || null,
    });
    return data;
  },

  async listSessions(): Promise<ChatSession[]> {
    const { data } = await apiClient.get<ChatSession[]>("/chat/sessions");
    return data;
  },

  async getSession(sessionId: string): Promise<ChatSessionDetail> {
    const { data } = await apiClient.get<ChatSessionDetail>(`/chat/sessions/${sessionId}`);
    return data;
  },

  async sendMessage(
    sessionId: string,
    content: string
  ): Promise<ChatMessageExchangeResponse> {
    const { data } = await apiClient.post<ChatMessageExchangeResponse>(
      `/chat/sessions/${sessionId}/messages`,
      { content }
    );
    return data;
  },

  async getMessages(sessionId: string): Promise<ChatMessage[]> {
    const { data } = await apiClient.get<ChatMessage[]>(
      `/chat/sessions/${sessionId}/messages`
    );
    return data;
  },

  async deleteSession(sessionId: string): Promise<void> {
    await apiClient.delete(`/chat/sessions/${sessionId}`);
  },
};
